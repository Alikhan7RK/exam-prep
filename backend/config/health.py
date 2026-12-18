"""GET /api/health/: is the app up and can it reach its database?"""
import logging

from django.db import DatabaseError, connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


def database_ok():
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except DatabaseError:
        logger.exception('Health check: the database is not reachable')
        return False
    return True


class HealthView(APIView):
    """For load balancers, uptime monitors and Docker health checks; no login needed."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(
        responses={
            200: inline_serializer(
                'Health',
                {
                    'status': serializers.ChoiceField(['ok', 'error']),
                    'database': serializers.ChoiceField(['ok', 'unavailable']),
                },
            ),
            503: None,
        },
        description='200 with `{"status": "ok", "database": "ok"}` when healthy; '
        '503 with `"status": "error"` when the database cannot be reached.',
    )
    def get(self, request):
        if database_ok():
            return Response({'status': 'ok', 'database': 'ok'})
        return Response(
            {'status': 'error', 'database': 'unavailable'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
