from __future__ import annotations

from django import forms

from .models import VideoJob


class VideoUploadForm(forms.ModelForm):
    class Meta:
        model = VideoJob
        fields = ("original_file",)

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["original_file"].help_text = "MP4 до 500 МБ, 1080p"

    def clean_original_file(self):
        file = self.cleaned_data["original_file"]
        if file.size > 500 * 1024 * 1024:
            raise forms.ValidationError("Максимальный размер файла 500 МБ.")
        if not file.name.lower().endswith(".mp4"):
            raise forms.ValidationError("Поддерживаются только MP4 файлы.")
        return file

    def save(self, commit: bool = True):
        job: VideoJob = super().save(commit=False)
        job.user = self.user
        job.status = VideoJob.STATUS_QUEUED
        if commit:
            job.save()
        return job


