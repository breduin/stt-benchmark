from django.urls import path

from .views import (
    AudioUploadView,
    ComparisonDetailView,
    ComparisonListCreateView,
    MyRatingsView,
    PublicRatingsView,
    ScoreView,
)

urlpatterns = [
    path("audio/", AudioUploadView.as_view(), name="audio-upload"),
    path("comparisons/", ComparisonListCreateView.as_view(), name="comparisons"),
    path("comparisons/<int:pk>/", ComparisonDetailView.as_view(), name="comparison-detail"),
    path("comparisons/<int:pk>/results/<int:result_id>/score/", ScoreView.as_view(), name="result-score"),
    path("ratings/me/", MyRatingsView.as_view(), name="ratings-me"),
    path("ratings/public/", PublicRatingsView.as_view(), name="ratings-public"),
]
