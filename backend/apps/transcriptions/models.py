from django.conf import settings
from django.db import models


class AudioFile(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="audio_files",
    )
    file = models.FileField(upload_to="audio/%Y/%m/%d/")
    original_name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_name


class Comparison(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        RUNNING = "running"
        DONE = "done"
        PARTIAL = "partial"
        FAILED = "failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comparisons",
    )
    audio = models.ForeignKey(AudioFile, on_delete=models.CASCADE, related_name="comparisons")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def refresh_status(self) -> str:
        statuses = list(self.results.values_list("status", flat=True))
        if not statuses:
            self.status = self.Status.FAILED
        elif all(item == TranscriptionResult.Status.SUCCEEDED for item in statuses):
            self.status = self.Status.DONE
        elif all(item in TranscriptionResult.TERMINAL_FAIL for item in statuses):
            self.status = self.Status.FAILED
        elif any(item in TranscriptionResult.PENDING_STATUSES for item in statuses):
            self.status = self.Status.RUNNING
        else:
            self.status = self.Status.PARTIAL
        self.save(update_fields=["status", "updated_at"])
        return self.status


class TranscriptionResult(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        RUNNING = "running"
        SUCCEEDED = "succeeded"
        FAILED = "failed"
        TIMEOUT = "timeout"

    TERMINAL_FAIL = {Status.FAILED, Status.TIMEOUT}
    PENDING_STATUSES = {Status.PENDING, Status.RUNNING}

    comparison = models.ForeignKey(Comparison, on_delete=models.CASCADE, related_name="results")
    engine_id = models.CharField(max_length=128)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    text = models.TextField(blank=True, default="")
    error = models.TextField(blank=True, default="")
    raw_response = models.JSONField(default=dict, blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("comparison", "engine_id")
        ordering = ["id"]
