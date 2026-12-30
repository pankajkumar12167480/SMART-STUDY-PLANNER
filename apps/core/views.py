"""Custom HTTP error views and cloud health check endpoint."""
from django.db import connections
from django.http import JsonResponse
from django.shortcuts import render


def health_check_view(request):
    """Verify database connectivity for load balancers and uptime monitors."""
    try:
        connections["default"].ensure_connection()
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok", "database": "connected"})


def error_403_view(request, exception=None):
    """Render a clean 403 Forbidden page."""
    return render(request, "errors/403.html", status=403)


def error_404_view(request, exception=None):
    """Render a clean 404 Not Found page."""
    return render(request, "errors/404.html", status=404)


def error_500_view(request):
    """Render a clean 500 Server Error page."""
    return render(request, "errors/500.html", status=500)
