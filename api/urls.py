from django.urls import path

from .views import ApiHomeView, JobDetailView, JobsView

app_name = 'api'

urlpatterns = [
    path('', ApiHomeView.as_view(), name='api-home'),
    path('jobs/', JobsView.as_view(), name='jobs'),
    path('jobs/<int:pk>/', JobDetailView.as_view(), name='job-detail'),
]