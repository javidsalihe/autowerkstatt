from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Kind(models.TextChoices):
        REQUEST_ACCEPTED = "request_accepted", _("Request accepted")
        REQUEST_REJECTED = "request_rejected", _("Request rejected")
        ARRIVAL_CHECK = "arrival_check", _("Arrival check")
        APPOINTMENT_RELEASED = "appointment_released", _("Appointment released")
        QUOTE_RECEIVED = "quote_received", _("Quote received")

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    kind = models.CharField(max_length=30, choices=Kind.choices)
    appointment_request = models.ForeignKey(
        "appointments.AppointmentRequest",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
    )
    quote_request = models.ForeignKey(
        "quotes.QuoteRequest",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        appointment_request__isnull=False,
                        quote_request__isnull=True,
                    )
                    | models.Q(
                        appointment_request__isnull=True,
                        quote_request__isnull=False,
                    )
                ),
                name="notification_exactly_one_target",
            )
        ]

    def __str__(self):
        return f"{self.kind} → {self.recipient}"


class NotificationDelivery(TimeStampedModel):
    class Channel(models.TextChoices):
        EMAIL = "email", _("Email")
        SMS = "sms", _("SMS")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SENT = "sent", _("Sent")
        FAILED = "failed", _("Failed")

    notification = models.ForeignKey(
        Notification, on_delete=models.CASCADE, related_name="deliveries"
    )
    channel = models.CharField(max_length=10, choices=Channel.choices)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["notification", "channel"],
                name="uniq_delivery_per_channel",
            )
        ]

    def __str__(self):
        return f"{self.channel}: {self.status}"
