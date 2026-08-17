from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from django.views.defaults import bad_request as django_bad_request


def handler400(request, exception):
    if request.path.startswith("/api/"):
        return JsonResponse({"detail": str(exception) or "Bad Request"}, status=400)
    return django_bad_request(request, exception)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("djoser.urls")),
    path("api/auth/", include("djoser.urls.jwt")),
    path("api/", include("apps.credentials.urls")),
    path("api/", include("apps.transcriptions.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
