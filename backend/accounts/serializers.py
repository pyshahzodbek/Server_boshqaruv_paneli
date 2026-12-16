from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="role.slug", read_only=True, allow_null=True)
    group = serializers.IntegerField(source="group_id", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True, allow_null=True)
    effective_role = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "role",
            "effective_role",
            "group",
            "group_name",
            "email_verified",
            "is_active",
            "totp_enabled",
            "created_at",
        )


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            # Email mavjudligini to'liq oshkor qilmaydigan, lekin foydalanuvchiga
            # tasdiqlash havolasini qayta yuborish imkonini eslatadigan xabar.
            raise serializers.ValidationError(
                "Bu email allaqachon ro'yxatdan o'tgan. Kirish yoki tasdiqlash havolasini qayta yuboring."
            )
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def create(self, validated_data):
        viewer = Role.objects.filter(slug="viewer").first()
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data.get("full_name", ""),
            role=viewer,
            email_verified=False,
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    totp_code = serializers.CharField(required=False, allow_blank=True)


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SlugRelatedField(many=True, read_only=True, slug_field="codename")

    class Meta:
        model = Role
        fields = ("id", "name", "slug", "description", "permissions")


class AdminUserUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, required=False)
    role = serializers.SlugField(required=False)
    group = serializers.IntegerField(required=False, allow_null=True)
    is_active = serializers.BooleanField(required=False)

    # T4 (mass assignment) himoyasi: faqat oq ro'yxatdagi maydonlar qabul qilinadi.


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Faqat full_name - boshqa maydonlar (role, is_active) e'tiborsiz qoldiriladi (T4)."""

    class Meta:
        model = User
        fields = ("full_name",)

