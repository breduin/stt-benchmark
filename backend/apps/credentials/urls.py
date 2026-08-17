from django.urls import path

from .views import CredentialDetailView, CredentialListCreateView, EngineListView

urlpatterns = [
    path("engines/", EngineListView.as_view(), name="engines"),
    path("credentials/", CredentialListCreateView.as_view(), name="credentials"),
    path("credentials/<str:provider>/", CredentialDetailView.as_view(), name="credential-detail"),
]
