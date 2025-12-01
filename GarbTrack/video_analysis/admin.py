from django.contrib import admin

from .models import VideoJob


@admin.register(VideoJob)
class VideoJobAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'original_filename',
        'status',
        'progress',
        'model_name',
        'processed_file',
        'report_file',
        'created_at',
        'updated_at',
    )
    list_filter = ('status', 'model_name', 'created_at')
    search_fields = ('original_file', 'processed_file', 'user__username')
    ordering = ('-created_at',)
