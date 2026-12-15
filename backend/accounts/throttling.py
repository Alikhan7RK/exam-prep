from django.conf import settings
from rest_framework.throttling import ScopedRateThrottle


class AuthRateThrottle(ScopedRateThrottle):
    """Per-IP rate limit for auth endpoints; the view sets ``throttle_scope``."""

    def allow_request(self, request, view):
        if not settings.AUTH_THROTTLE_ENABLED:
            return True
        return super().allow_request(request, view)
