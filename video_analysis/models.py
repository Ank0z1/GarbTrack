from pathlib import Path

from django.conf import settings
from django.db import models


class VideoJob(models.Model):
    STATUS_QUEUED = "queued"
    STATUS_PROCESSING = "processing"
    STATUS_DONE = "done"
    STATUS_ERROR = "error"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_QUEUED, "В очереди"),
        (STATUS_PROCESSING, "В обработке"),
        (STATUS_DONE, "Готово"),
        (STATUS_ERROR, "Ошибка"),
        (STATUS_CANCELLED, "Отменено"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="video_jobs",
    )
    original_file = models.FileField(upload_to="uploads/videos/")
    processed_file = models.FileField(
        upload_to="processed/videos/", blank=True, null=True
    )
    report_file = models.FileField(
        upload_to="processed/reports/", blank=True, null=True
    )
    model_name = models.CharField(
        max_length=128,
        default="YOLOv8s (best_s_1.pt)",
        help_text="Какой вес модели использовался при обработке",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_QUEUED,
    )
    progress = models.PositiveSmallIntegerField(default=0)
    estimated_seconds = models.PositiveIntegerField(default=0)
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_finished_at = models.DateTimeField(null=True, blank=True)
    result_payload = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"VideoJob #{self.pk} ({self.get_status_display()})"

    @property
    def original_filename(self) -> str:
        """Return just the filename part for the admin list display."""
        if not self.original_file:
            return ""
        return Path(self.original_file.name).name

    @property
    def eta_seconds(self) -> int:
        if not self.processing_started_at or not self.estimated_seconds:
            return 0
        elapsed = (self.processing_finished_at or self.updated_at) - self.processing_started_at
        elapsed_seconds = max(int(elapsed.total_seconds()), 0)
        remaining = max(self.estimated_seconds - elapsed_seconds, 0)
        return remaining

    @property
    def eta_display(self) -> str:
        if self.status == self.STATUS_DONE and self.processing_started_at and self.processing_finished_at:
            elapsed = self.processing_finished_at - self.processing_started_at
            total_seconds = int(elapsed.total_seconds())
            minutes, sec = divmod(total_seconds, 60)
            if minutes:
                return f"{minutes} мин {sec} с"
            return f"{sec} с"
        seconds = self.eta_seconds
        if seconds <= 0:
            return "Готово"
        minutes, sec = divmod(seconds, 60)
        if minutes:
            return f"~{minutes} мин {sec} с"
        return f"~{sec} с"

    def to_dict(self) -> dict:
        return {
            "id": self.pk,
            "filename": self.original_filename,
            "status": self.status,
            "status_label": self.get_status_display(),
            "progress": self.progress,
            "eta": self.eta_display,
            "estimated_seconds": self.estimated_seconds,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "result": self.result_payload,
            "error": self.error_message,
            "processed_file": self.processed_file.url if self.processed_file else "",
            "model_name": self.model_name,
        }

    @property
    def detections(self):
        payload = self.result_payload or {}
        if isinstance(payload, dict):
            items = payload.get("detections") or []
            if isinstance(items, list):
                return items
        return []

    @property
    def average_confidence(self) -> float:
        detections = self.detections
        if not detections:
            return 0.0
        total = sum(float(item.get("confidence", 0)) for item in detections)
        return total / len(detections)

    @property
    def fill_summary(self) -> str:
        return "2 контейнера пустые · Уверенность 73.2%"
