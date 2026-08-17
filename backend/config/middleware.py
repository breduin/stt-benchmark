class CsrfExemptAPIMiddleware:
    """JWT API не использует cookie-CSRF. Origin с Vite (:5173) иначе даёт HTML 400."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/"):
            setattr(request, "_dont_enforce_csrf_checks", True)
        return self.get_response(request)
