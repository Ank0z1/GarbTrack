from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from video_analysis.models import VideoJob


@login_required
def reports_list(request):
    jobs = VideoJob.objects.filter(user=request.user).order_by('-created_at')[:10]
    total_filled = sum(
        1 for job in jobs for item in job.detections if item.get('status') == 'filled'
    )
    return render(
        request,
        "reports/list.html",
        {
            "jobs": jobs,
            "total_filled": total_filled,
        },
    )
