from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone

from .models import VideoJob

try:
    from ultralytics import YOLO  # type: ignore
except Exception:  # pragma: no cover
    YOLO = None

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None


class VideoProcessingService:
    """Simple threaded processor that emulates heavy YOLO inference."""

    def __init__(self) -> None:
        self.model_path = Path(settings.BASE_DIR) / "models" / "best_s_1.pt"
        self._model = None
        self._lock = threading.Lock()

    def _load_model(self):
        if self._model is None and YOLO is not None and self.model_path.exists():
            with self._lock:
                if self._model is None:
                    self._model = YOLO(str(self.model_path))
        return self._model

    def run_async(self, job_id: int) -> None:
        thread = threading.Thread(
            target=self._process_job,
            args=(job_id,),
            name=f"video-job-{job_id}",
            daemon=True,
        )
        thread.start()

    def _process_job(self, job_id: int) -> None:
        job = VideoJob.objects.get(pk=job_id)
        job.status = VideoJob.STATUS_PROCESSING
        job.processing_started_at = timezone.now()
        job.progress = 3
        file_mb = max(job.original_file.size / (1024 * 1024), 0.5)
        approx_seconds = file_mb * 2 + 20
        job.estimated_seconds = max(25, min(int(approx_seconds), 240))
        job.save(update_fields=["status", "processing_started_at", "progress", "estimated_seconds"])

        try:
            results = self._analyze(job)
            processed_video_path = results.pop("processed_video_path", None)
            self._finalize_job(job, results, processed_video_path)
        except Exception as exc:  # pragma: no cover - safety net
            job.status = VideoJob.STATUS_ERROR
            job.error_message = str(exc)
            job.progress = 0
            job.processing_finished_at = timezone.now()
            job.save(update_fields=["status", "error_message", "progress", "processing_finished_at"])

    def _analyze(self, job: VideoJob) -> Dict[str, Any]:
        model = self._load_model()
        if model and cv2:
            return self._run_real_inference(job, model)
        return self._simulate_inference(job)

    def _run_real_inference(self, job: VideoJob, model) -> Dict[str, Any]:  # pragma: no cover - heavy dependency
        if cv2 is None:
            return self._simulate_inference(job)

        cap = cv2.VideoCapture(job.original_file.path)
        if not cap or not cap.isOpened():
            return self._simulate_inference(job)

        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        temp_path = Path(settings.MEDIA_ROOT) / f"tmp_job_{job.pk}_processed.mp4"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        out = cv2.VideoWriter(str(temp_path), fourcc, fps, (width, height))

        class_names = getattr(model, "names", {}) or {}
        detections: List[Dict[str, Any]] = []
        frame_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            result = model.predict(frame, imgsz=1080, verbose=False)[0]
            boxes = getattr(result, "boxes", None)
            if boxes is not None:
                for b in boxes:
                    x1, y1, x2, y2 = b.xyxy[0].tolist()
                    x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])
                    conf = float(b.conf[0])
                    cls_id = int(b.cls[0])
                    label = class_names.get(cls_id, f"class_{cls_id}")
                    status = "filled" if conf >= 0.7 else "not_filled"
                    detections.append(
                        {
                            "container_id": f"{job.pk}_{frame_idx}_{cls_id}",
                            "status": status,
                            "confidence": conf,
                            "bbox": [x1, y1, x2, y2],
                            "label": label,
                        }
                    )
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (13, 255, 156), 2)
                    cv2.putText(
                        frame,
                        f"{label} {conf:.2f}",
                        (x1, max(y1 - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (13, 255, 156),
                        2,
                        cv2.LINE_AA,
                    )

            out.write(frame)
            frame_idx += 1
            progress = min(95, int((frame_idx / total_frames) * 100))
            if frame_idx % 3 == 0:
                VideoJob.objects.filter(pk=job.pk).update(
                    progress=progress,
                    updated_at=timezone.now(),
                )

        cap.release()
        out.release()

        with open(temp_path, "rb") as processed_video:
            saved_path = default_storage.save(
                f"processed/videos/job_{job.pk}_{Path(job.original_file.name).name}",
                ContentFile(processed_video.read()),
            )

        temp_path.unlink(missing_ok=True)

        return {
            "detections": detections[:200],
            "frames_processed": frame_idx,
            "engine": "YOLOv8s",
            "processed_video_path": saved_path,
        }

    def _simulate_inference(self, job: VideoJob) -> Dict[str, Any]:
        steps = 20
        sleep_per_step = max(job.estimated_seconds / steps, 1)
        total_duration = sleep_per_step * steps
        if abs(total_duration - job.estimated_seconds) > 1:
            job.estimated_seconds = int(total_duration)
            job.save(update_fields=["estimated_seconds"])
        detections: List[Dict[str, Any]] = []
        for step in range(1, steps + 1):
            time.sleep(sleep_per_step)
            progress = min(95, int(step / steps * 100))
            VideoJob.objects.filter(pk=job.pk).update(
                progress=progress,
                updated_at=timezone.now(),
            )
            detections.append(
                {
                    "container_id": f"cnt_{job.pk:04d}_{step}",
                    "status": "filled" if step % 3 == 0 else "not_filled",
                    "confidence": round(0.7 + 0.02 * step, 2),
                }
            )

        processed_video_path = self._render_processed_video(job)

        return {
            "detections": detections,
            "engine": "Simulated YOLOv8s",
            "frames_processed": steps,
            "processed_video_path": processed_video_path,
        }

    def _finalize_job(self, job: VideoJob, payload: Dict[str, Any], processed_video_path: str | None) -> None:
        payload["completed_at"] = timezone.now().isoformat()
        payload["model"] = job.model_name

        report_content = json.dumps(payload, indent=2, ensure_ascii=False)
        report_name = f"processed/reports/job_{job.pk}_report.json"
        report_file = ContentFile(report_content.encode("utf-8"))
        saved_report_path = default_storage.save(report_name, report_file)

        if not processed_video_path:
            processed_video_path = self._render_processed_video(job)

        job.result_payload = payload
        job.status = VideoJob.STATUS_DONE
        job.progress = 100
        job.processing_finished_at = timezone.now()
        job.processed_file.name = processed_video_path
        job.report_file.name = saved_report_path
        job.save(
            update_fields=[
                "result_payload",
                "status",
                "progress",
                "processing_finished_at",
                "processed_file",
                "report_file",
            ]
        )

    def _render_processed_video(self, job: VideoJob) -> str:
        output_name = f"processed/videos/job_{job.pk}_{Path(job.original_file.name).name}"
        job.original_file.open("rb")
        processed_file = ContentFile(job.original_file.read())
        job.original_file.close()
        return default_storage.save(output_name, processed_file)


processor = VideoProcessingService()
