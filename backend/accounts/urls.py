from django.urls import path

from .views import (
    ChangePasswordView,
    DeleteAccountView,
    ExportView,
    LoginView,
    MeView,
    RefreshView,
    RegisterView,
    SettingsView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('refresh/', RefreshView.as_view(), name='token-refresh'),
    path('me/', MeView.as_view(), name='me'),
    path('settings/', SettingsView.as_view(), name='settings'),
    path('password/', ChangePasswordView.as_view(), name='change-password'),
    path('export/', ExportView.as_view(), name='export'),
    path('delete/', DeleteAccountView.as_view(), name='delete-account'),
]
