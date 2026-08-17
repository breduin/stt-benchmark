from django.contrib import admin

from .models import AudioFile, Comparison, TranscriptionResult


@admin.register(AudioFile)
class AudioFileAdmin(admin.ModelAdmin):
    list_display = ("original_name", "user", "size", "created_at")


@admin.register(Comparison)
class ComparisonAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_at")


@admin.register(TranscriptionResult)
class TranscriptionResultAdmin(admin.ModelAdmin):
    list_display = ("id", "comparison", "engine_id", "status", "score")
