from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from stt.catalog import get_engines, get_provider, get_providers

from .models import ProviderCredential
from .serializers import CredentialSerializer


class EngineListView(APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        return Response({"providers": get_providers(), "engines": get_engines()})


class CredentialListCreateView(generics.ListCreateAPIView):
    serializer_class = CredentialSerializer

    def get_queryset(self):
        return ProviderCredential.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CredentialDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CredentialSerializer
    lookup_field = "provider"

    def get_queryset(self):
        return ProviderCredential.objects.filter(user=self.request.user)

    def update(self, request, *args, **kwargs):
        if not get_provider(kwargs.get("provider", "")) and not self.get_queryset().filter(
            provider=kwargs.get("provider")
        ).exists():
            return Response({"detail": "Не найден"}, status=status.HTTP_404_NOT_FOUND)
        return super().update(request, *args, **kwargs)
