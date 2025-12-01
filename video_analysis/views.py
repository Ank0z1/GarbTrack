from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import VideoUploadForm
from .models import VideoJob
from .services import processor


@login_required
def upload_view(request):
    form = VideoUploadForm(request.user)
    latest_jobs = VideoJob.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(
        request,
        'video_analysis/upload.html',
        {
            'form': form,
            'latest_jobs': latest_jobs,
        },
    )


@login_required
def results_view(request):
    jobs = VideoJob.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'video_analysis/results.html', {'jobs': jobs})


@login_required
@require_POST
def upload_api(request):
    form = VideoUploadForm(request.user, data=request.POST, files=request.FILES)
    if form.is_valid():
        job = form.save()
        processor.run_async(job.id)
        return JsonResponse({'job_id': job.id, 'status': job.status})
    return JsonResponse({'errors': form.errors}, status=400)


@login_required
@require_GET
def job_status(request, pk: int):
    job = get_object_or_404(VideoJob, pk=pk, user=request.user)
    data = job.to_dict()
    data['created_label'] = timezone.localtime(job.created_at).strftime("%d.%m.%Y %H:%M")
    data['updated_label'] = timezone.localtime(job.updated_at).strftime("%H:%M:%S")
    return JsonResponse(data)
