import hashlib
import secrets
from datetime import timedelta

from django.apps import apps
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from .managers import UserManager


class Permission(models.Model):
    """RBAC permission (rol x amal x resurs) - bazada saqlanadi (C1)."""

    codename = models.CharField(max_length=100, unique=True)  # e.g. "server.restart"
    name = models.CharField(max_length=150)

    class Meta:
        ordering = ["codename"]

    def __str__(self):
        return self.codename


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.slug


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    role = models.ForeignKey(
        Role, on_delete=models.SET_NULL, null=True, blank=True, related_name="users"
    )
    group = models.ForeignKey(
        "servers.ServerGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
    )
    google_sub = models.CharField(max_length=255, unique=True, null=True, blank=True)
    email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    token_version = models.PositiveIntegerField(default=0)

    totp_secret = models.CharField(max_length=64, blank=True)
    totp_enabled = models.BooleanField(default=False)

    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email

    # ---- role helpers ----
    @property
    def base_role(self):
        return self.role.slug if self.role_id else None

    def has_active_jit(self) -> bool:
        """O'ziga xos vazifa: tasdiqlangan va muddati o'tmagan JIT admin huquqi."""
        AccessRequest = apps.get_model("access_requests", "AccessRequest")
        return AccessRequest.objects.filter(
            user=self, status=AccessRequest.Status.APPROVED, expires_at__gt=timezone.now()
        ).exists()

    @property
    def effective_role(self) -> str | None:
        if self.is_superuser:
            return "admin"
        if self.has_active_jit():
            return "admin"
        return self.base_role

    def has_perm_code(self, codename: str) -> bool:
        if not self.is_active:
            return False
        if self.is_superuser:
            return True
        if self.has_active_jit():
            # JIT = admin huquqi (1 soatlik)
            return True
        if not self.role_id:
            return False
        return self.role.permissions.filter(codename=codename).exists()

    # ---- lockout helpers (A8) ----
    @property
    def is_locked(self) -> bool:
        return bool(self.locked_until and self.locked_until > timezone.now())


class UserSession(models.Model):
    """Faol sessiyalarni kuzatish (B4 logout-all, faol sessiyalarni ko'rish)."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    session_key = models.CharField(max_length=64, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-last_seen"]


class BackupCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="backup_codes")
    code_hash = models.CharField(max_length=64)
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    @staticmethod
    def hash_code(code: str) -> str:
        return hashlib.sha256(code.encode()).hexdigest()


class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def is_valid(self) -> bool:
        return not self.used and self.expires_at > timezone.now()

    @classmethod
    def issue(cls, user):
        raw = secrets.token_urlsafe(32)
        ttl = settings.SECURITY["PASSWORD_RESET_TTL_MINUTES"]
        obj = cls.objects.create(
            user=user,
            token_hash=cls.hash_token(raw),
            expires_at=timezone.now() + timedelta(minutes=ttl),
        )
        return obj, raw


class EmailVerificationToken(models.Model):
    """Email manziliga egalikni tasdiqlash uchun bir martalik token."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_tokens")
    token_hash = models.CharField(max_length=64, db_index=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def is_valid(self) -> bool:
        return not self.used and self.expires_at > timezone.now()

    @classmethod
    def issue(cls, user):
        raw = secrets.token_urlsafe(32)
        ttl = settings.SECURITY["EMAIL_VERIFICATION_TTL_MINUTES"]
        obj = cls.objects.create(
            user=user,
            token_hash=cls.hash_token(raw),
            expires_at=timezone.now() + timedelta(minutes=ttl),
        )
        return obj, raw
