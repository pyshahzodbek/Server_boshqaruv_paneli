from django.conf import settings
from django.db import models
from django.utils import timezone


class AuditLog(models.Model):
    """D1: kirish/chiqish/xato/rol o'zgarishi/ruxsat rad etilishi.

    D2: parol, token, maxfiy kalit HECH QACHON yozilmaydi.
    """

    class Result(models.TextChoices):
        SUCCESS = "success", "success"
        FAILURE = "failure", "failure"
        DENIED = "denied", "denied"

    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    email = models.CharField(max_length=255, blank=True)
    action = models.CharField(max_length=100, db_index=True)
    resource = models.CharField(max_length=255, blank=True)
    result = models.CharField(max_length=20, choices=Result.choices, default=Result.SUCCESS)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["action", "result"])]

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M:%S} {self.action} {self.result}"
