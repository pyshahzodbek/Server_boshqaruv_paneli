from django.db import models
from django.utils import timezone


class ServerGroup(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Server(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "running"
        STOPPED = "stopped", "stopped"
        RESTARTING = "restarting", "restarting"

    name = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    group = models.ForeignKey(ServerGroup, on_delete=models.CASCADE, related_name="servers")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RUNNING)
    description = models.CharField(max_length=255, blank=True)
    last_restarted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.ip_address})"
