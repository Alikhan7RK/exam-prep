from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from .health import HealthView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/schema/', SpectacularAPIView.as_view(permission_classes=[]), name='schema'),
    path(
        'api/docs/',
        SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[]),
        name='api-docs',
    ),
    path('api/health/', HealthView.as_view(), name='health'),
    path('api/auth/', include('accounts.urls')),
    path('api/', include('decks.urls')),
]
