from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import User


class AccessRequest(models.Model):
    """O'ziga xos vazifa: Just-in-time admin kirish (1 soat)."""

    class Status(models.TextChoices):
        PENDING = "pending", "pending"
        APPROVED = "approved", "approved"
        REJECTED = "rejected", "rejected"
        EXPIRED = "expired", "expired"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="access_requests")
    reason = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(default=timezone.now)
    approved_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_requests"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)

    class Meta:
        ordering = ["-requested_at"]

    def __str__(self):
        return f"JIT #{self.id} {self.user.email} [{self.status}]"

    @property
    def is_currently_active(self) -> bool:
        return (
            self.status == self.Status.APPROVED
            and self.expires_at is not None
            and self.expires_at > timezone.now()
        )

    def approve(self, admin_user):
        self.status = self.Status.APPROVED
        self.approved_by = admin_user
        self.approved_at = timezone.now()
        self.duration_minutes = settings.SECURITY["JIT_DURATION_MINUTES"]
        self.expires_at = self.approved_at + timedelta(minutes=self.duration_minutes)
        self.save(update_fields=["status", "approved_by", "approved_at", "expires_at", "duration_minutes"])
