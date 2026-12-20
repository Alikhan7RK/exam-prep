from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .export import user_export
from .models import Profile
from .serializers import (
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    RegisterSerializer,
    SettingsSerializer,
    UserSerializer,
)
from .throttling import AuthRateThrottle


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'auth_register'


class LoginView(TokenObtainPairView):
    """Exchange username and password for an access and refresh token."""

    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'auth_login'


class RefreshView(TokenRefreshView):
    """Exchange a refresh token for a new access token."""

    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'auth_refresh'


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ExportView(generics.GenericAPIView):
    """Download everything stored about you: account, settings, decks, cards and progress."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary='Export all your data as JSON',
        description='Your account, settings, decks with their cards, stars and review '
        'progress, and your study history, as one JSON file.',
        responses={200: OpenApiResponse(description='The export, as an attachment.')},
    )
    def get(self, request):
        response = Response(user_export(request.user))
        stamp = timezone.localdate().isoformat()
        response['Content-Disposition'] = (
            f'attachment; filename="exam-prep-{request.user.username}-{stamp}.json"'
        )
        return response


class SettingsView(generics.RetrieveUpdateAPIView):
    """The current user's study settings, such as the daily review goal."""

    serializer_class = SettingsSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'patch', 'put', 'head', 'options']

    def get_object(self):
        return Profile.for_user(self.request.user)


class ChangePasswordView(generics.GenericAPIView):
    """Change the current user's password; the current password is required."""

    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'auth_password'

    @extend_schema(responses={204: OpenApiResponse(description='Password changed.')})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeleteAccountView(generics.GenericAPIView):
    """Delete the current user's account and everything in it; the password is required."""

    serializer_class = DeleteAccountSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'auth_password'

    @extend_schema(
        summary='Delete your account',
        description='Deletes the account with its settings, decks, cards, stars, progress '
        'and study history. This cannot be undone.',
        responses={204: OpenApiResponse(description='Account deleted.')},
    )
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
