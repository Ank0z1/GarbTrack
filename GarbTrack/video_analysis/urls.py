# type: ignore[attr-defined]
from django.urls import path

from . import views

app_name = 'video_analysis'

urlpatterns = [
    path('', views.upload_view, name='upload'),
    path('upload/api/', views.upload_api, name='upload-api'),
    path('status/<int:pk>/', views.job_status, name='job-status'),
    path('results/', views.results_view, name='results'),
]
