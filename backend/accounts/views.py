from rest_framework import generics, permissions
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Profile
from .serializers import RegisterSerializer, SettingsSerializer, UserSerializer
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


class SettingsView(generics.RetrieveUpdateAPIView):
    """The current user's study settings, such as the daily review goal."""

    serializer_class = SettingsSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'patch', 'put', 'head', 'options']

    def get_object(self):
        return Profile.for_user(self.request.user)
