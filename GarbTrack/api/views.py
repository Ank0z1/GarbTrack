from __future__ import annotations

from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import UserProfile
from video_analysis.forms import VideoUploadForm
from video_analysis.models import VideoJob
from video_analysis.services import processor


def get_user_from_request(request):
    api_key = request.headers.get("X-API-Key") or request.GET.get("api_key")
    if not api_key:
        return None
    try:
        profile = UserProfile.objects.select_related("user").get(api_key=api_key)
        return profile.user
    except UserProfile.DoesNotExist:
        return None


class ApiHomeView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "service": "GarbTrack Video API",
                "timezone": "Europe/Samara",
                "endpoints": {
                    "jobs": request.build_absolute_uri("jobs/"),
                },
                "auth": "Передайте X-API-Key из личного кабинета пользователя",
            }
        )


class JobsView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        user = get_user_from_request(request)
        if not user:
            return Response({"detail": "Недействительный API ключ"}, status=status.HTTP_401_UNAUTHORIZED)
        jobs = [job.to_dict() for job in VideoJob.objects.filter(user=user).order_by("-created_at")]
        return Response(jobs)

    def post(self, request):
        user = get_user_from_request(request)
        if not user:
            return Response({"detail": "Недействительный API ключ"}, status=status.HTTP_401_UNAUTHORIZED)
        form = VideoUploadForm(user, data=request.data, files=request.FILES)
        if form.is_valid():
            job = form.save()
            processor.run_async(job.id)
            return Response({"job_id": job.id, "status": job.status}, status=status.HTTP_201_CREATED)
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)


class JobDetailView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, pk: int):
        user = get_user_from_request(request)
        if not user:
            return Response({"detail": "Недействительный API ключ"}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            job = VideoJob.objects.get(pk=pk, user=user)
        except VideoJob.DoesNotExist:
            return Response({"detail": "Задача не найдена"}, status=status.HTTP_404_NOT_FOUND)
        payload = job.to_dict()
        payload["created_label"] = timezone.localtime(job.created_at).isoformat()
        return Response(payload)