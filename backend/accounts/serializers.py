from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext as _
from rest_framework import serializers

from .models import Profile, validate_timezone

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    timezone = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=64,
        help_text="The browser's IANA time zone; an unknown one is ignored (UTC is used).",
    )

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'timezone']
        extra_kwargs = {'email': {'required': False}}

    def validate_timezone(self, value):
        # A browser with an odd time zone should not stop anyone from signing up.
        try:
            validate_timezone(value)
        except DjangoValidationError:
            return ''
        return value

    def validate(self, attrs):
        try:
            validate_password(attrs['password'], User(username=attrs.get('username')))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)}) from exc
        return attrs

    def create(self, validated_data):
        timezone = validated_data.pop('timezone', '')
        user = User.objects.create_user(**validated_data)
        Profile.objects.create(user=user, timezone=timezone)
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class SettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ['daily_goal', 'timezone', 'language', 'algorithm']


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    new_password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate_current_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError(_('Your current password is not correct.'))
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        if attrs['new_password'] == attrs['current_password']:
            raise serializers.ValidationError(
                {'new_password': [_('The new password must be different from the current one.')]}
            )
        try:
            validate_password(attrs['new_password'], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)}) from exc
        return attrs

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(
        write_only=True, style={'input_type': 'password'}, help_text='Your current password.'
    )

    def validate_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError(_('Your password is not correct.'))
        return value
