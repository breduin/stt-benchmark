from pathlib import Path

from django.conf import settings
from rest_framework import serializers

from stt.catalog import get_engine
from stt.highlight import highlight_texts

from .models import AudioFile, Comparison, TranscriptionResult


class AudioFileSerializer(serializers.ModelSerializer):
    file = serializers.FileField()

    class Meta:
        model = AudioFile
        fields = ("id", "file", "original_name", "size", "created_at")
        read_only_fields = ("original_name", "size", "created_at")

    def validate_file(self, value):
        ext = Path(value.name).suffix.lower()
        if ext not in settings.AUDIO_ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("Недопустимый формат файла")
        if value.size > settings.AUDIO_MAX_BYTES:
            raise serializers.ValidationError("Файл больше 25 МБ")
        return value

    def create(self, validated_data):
        upload = validated_data["file"]
        return AudioFile.objects.create(
            user=self.context["request"].user,
            file=upload,
            original_name=upload.name,
            size=upload.size,
        )


class TranscriptionResultSerializer(serializers.ModelSerializer):
    tokens = serializers.SerializerMethodField()
    duration_ms = serializers.SerializerMethodField()

    class Meta:
        model = TranscriptionResult
        fields = (
            "id",
            "engine_id",
            "status",
            "text",
            "error",
            "score",
            "tokens",
            "started_at",
            "finished_at",
            "duration_ms",
        )

    def get_tokens(self, obj):
        mapping = self.context.get("highlight_map")
        if not mapping:
            return None
        return mapping.get(obj.id)

    def get_duration_ms(self, obj):
        if not obj.started_at or not obj.finished_at:
            return None
        return max(0, int((obj.finished_at - obj.started_at).total_seconds() * 1000))


class ComparisonSerializer(serializers.ModelSerializer):
    results = TranscriptionResultSerializer(many=True, read_only=True)
    audio = AudioFileSerializer(read_only=True)
    audio_id = serializers.PrimaryKeyRelatedField(
        queryset=AudioFile.objects.all(),
        source="audio",
        write_only=True,
    )
    engine_ids = serializers.ListField(
        child=serializers.CharField(),
        write_only=True,
        min_length=1,
    )

    class Meta:
        model = Comparison
        fields = (
            "id",
            "status",
            "audio",
            "audio_id",
            "engine_ids",
            "results",
            "created_at",
        )
        read_only_fields = ("id", "status", "audio", "results", "created_at")

    def validate_audio_id(self, audio: AudioFile) -> AudioFile:
        if audio.user_id != self.context["request"].user.id:
            raise serializers.ValidationError("Аудио не найдено")
        return audio

    def validate_engine_ids(self, engine_ids: list[str]) -> list[str]:
        unique = list(dict.fromkeys(engine_ids))
        for engine_id in unique:
            if not get_engine(engine_id):
                raise serializers.ValidationError(f"Неизвестный движок {engine_id}")
        return unique

    def create(self, validated_data):
        engine_ids = validated_data.pop("engine_ids")
        user = self.context["request"].user
        comparison = Comparison.objects.create(user=user, **validated_data)
        TranscriptionResult.objects.bulk_create(
            [
                TranscriptionResult(comparison=comparison, engine_id=engine_id)
                for engine_id in engine_ids
            ]
        )
        return comparison


class ScoreSerializer(serializers.Serializer):
    score = serializers.IntegerField(min_value=1, max_value=10)


def build_highlight_map(comparison: Comparison) -> dict[int, list[dict]]:
    succeeded = [item for item in comparison.results.all() if item.status == TranscriptionResult.Status.SUCCEEDED]
    if len(succeeded) < 2:
        return {}
    highlighted = highlight_texts([item.text for item in succeeded])
    return {item.id: tokens for item, tokens in zip(succeeded, highlighted, strict=True)}
