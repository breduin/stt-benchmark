from celery import chord
from django.db.models import Avg, Count
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.credentials.models import ProviderCredential
from stt.catalog import get_engine

from .models import AudioFile, Comparison, TranscriptionResult
from .serializers import (
    AudioFileSerializer,
    ComparisonSerializer,
    ScoreSerializer,
    build_highlight_map,
)
from .tasks import finalize_comparison, transcribe_engine


class AudioUploadView(generics.CreateAPIView):
    serializer_class = AudioFileSerializer
    parser_classes = (MultiPartParser, FormParser)


class ComparisonListCreateView(generics.ListCreateAPIView):
    serializer_class = ComparisonSerializer

    def get_queryset(self):
        return (
            Comparison.objects.filter(user=self.request.user)
            .select_related("audio")
            .prefetch_related("results")
            .order_by("-created_at")
        )

    def perform_create(self, serializer):
        engine_ids = serializer.validated_data["engine_ids"]
        user = self.request.user
        missing = []
        for engine_id in engine_ids:
            provider = get_engine(engine_id)["provider"]
            if not ProviderCredential.objects.filter(user=user, provider=provider).exists():
                missing.append(provider)
        if missing:
            unique = sorted(set(missing))
            raise ValidationError({"engine_ids": f"Нет ключа для: {', '.join(unique)}"})
        comparison = serializer.save()
        header = [transcribe_engine.s(result.id) for result in comparison.results.all()]
        chord(header)(finalize_comparison.si(comparison.id))
        comparison.status = Comparison.Status.RUNNING
        comparison.save(update_fields=["status", "updated_at"])


class ComparisonDetailView(generics.RetrieveAPIView):
    serializer_class = ComparisonSerializer

    def get_queryset(self):
        return (
            Comparison.objects.filter(user=self.request.user)
            .select_related("audio")
            .prefetch_related("results")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        comparison = self.get_object()
        comparison.refresh_status()
        if self.request.query_params.get("highlight") in {"1", "true", "yes"}:
            context["highlight_map"] = build_highlight_map(comparison)
        return context


class ScoreView(APIView):
    def post(self, request, pk: int, result_id: int):
        serializer = ScoreSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = TranscriptionResult.objects.filter(
            pk=result_id,
            comparison_id=pk,
            comparison__user=request.user,
        ).first()
        if not result:
            return Response({"detail": "Не найдено"}, status=status.HTTP_404_NOT_FOUND)
        if result.status != TranscriptionResult.Status.SUCCEEDED:
            return Response({"detail": "Оценить можно только готовую расшифровку"}, status=400)
        result.score = serializer.validated_data["score"]
        result.save(update_fields=["score"])
        return Response({"id": result.id, "score": result.score})


class MyRatingsView(APIView):
    def get(self, request):
        comparisons = (
            Comparison.objects.filter(user=request.user)
            .select_related("audio")
            .prefetch_related("results")
            .order_by("-created_at")
        )
        rows = []
        for comparison in comparisons:
            scores = {item.engine_id: item.score for item in comparison.results.all()}
            rows.append(
                {
                    "comparison_id": comparison.id,
                    "audio_id": comparison.audio_id,
                    "audio_name": comparison.audio.original_name,
                    "scores": scores,
                }
            )
        return Response({"rows": rows})


class PublicRatingsView(APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        aggregates = (
            TranscriptionResult.objects.filter(score__isnull=False)
            .values("engine_id")
            .annotate(avg_score=Avg("score"), ratings_count=Count("id"))
            .order_by("engine_id")
        )
        return Response({"items": list(aggregates)})
