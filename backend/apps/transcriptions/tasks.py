from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.utils import timezone

from stt.adapters import get_adapter
from stt.adapters.base import Credentials
from stt.catalog import get_engine
from stt.exceptions import ProviderError, ProviderTimeout

from .models import AudioFile, Comparison, TranscriptionResult


@shared_task(
    bind=True,
    ignore_result=True,
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
)
def transcribe_engine(self, result_id: int) -> None:
    result = TranscriptionResult.objects.select_related("comparison__audio", "comparison__user").get(pk=result_id)
    result.status = TranscriptionResult.Status.RUNNING
    result.started_at = timezone.now()
    result.save(update_fields=["status", "started_at"])
    comparison = result.comparison
    if comparison.status == Comparison.Status.PENDING:
        comparison.status = Comparison.Status.RUNNING
        comparison.save(update_fields=["status", "updated_at"])

    engine = get_engine(result.engine_id)
    provider = engine["provider"] if engine else ""
    cred = comparison.user.provider_credentials.filter(provider=provider).first()
    try:
        if not cred:
            raise ProviderError("Нет API-ключа для провайдера")
        adapter = get_adapter(result.engine_id)
        transcript = adapter.transcribe(
            comparison.audio.file.path,
            Credentials(api_key=cred.get_api_key(), extra=cred.get_extra()),
        )
        result.text = transcript.text or ""
        result.raw_response = transcript.raw
        result.status = TranscriptionResult.Status.SUCCEEDED
        result.error = ""
    except ProviderTimeout as exc:
        result.status = TranscriptionResult.Status.TIMEOUT
        result.error = str(exc)
    except SoftTimeLimitExceeded:
        result.status = TranscriptionResult.Status.TIMEOUT
        result.error = "Превышен лимит времени задачи"
    except ProviderError as exc:
        result.status = TranscriptionResult.Status.FAILED
        result.error = str(exc)
    except Exception as exc:
        result.status = TranscriptionResult.Status.FAILED
        result.error = str(exc)
    finally:
        result.finished_at = timezone.now()
        result.save()
        result.comparison.refresh_status()


def delete_audio_bytes(audio: AudioFile) -> None:
    busy = audio.comparisons.filter(
        status__in=[Comparison.Status.PENDING, Comparison.Status.RUNNING]
    ).exists()
    if busy or not audio.file:
        return
    audio.file.delete(save=False)
    audio.file = ""
    audio.save(update_fields=["file"])


@shared_task(ignore_result=True)
def finalize_comparison(comparison_id: int) -> None:
    comparison = Comparison.objects.select_related("audio").get(pk=comparison_id)
    comparison.refresh_status()
    delete_audio_bytes(comparison.audio)
