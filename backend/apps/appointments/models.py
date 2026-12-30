from django.db import models
from django.db.models import F
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class AppointmentRequest(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        REJECTED = "rejected", _("Rejected")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")
        EXPIRED = "expired", _("Expired")

    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        related_name="appointment_requests",
    )
    service = models.ForeignKey(
        "workshops.Service",
        on_delete=models.PROTECT,
        related_name="appointment_requests",
    )
    desired_start = models.DateTimeField(_("desired start"))
    note = models.TextField(_("note"), blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "desired_start"])]

    @property
    def customer(self):
        return self.vehicle.owner

    def __str__(self):
        return f"Request #{self.pk} – {self.desired_start:%d.%m.%Y %H:%M}"


class Appointment(TimeStampedModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        ON_THE_WAY = "on_the_way", _("On the way")
        IN_PROGRESS = "in_progress", _("In progress")
        COMPLETED = "completed", _("Completed")

    request = models.OneToOneField(
        AppointmentRequest,
        on_delete=models.PROTECT,
        related_name="appointment",
    )
    mechanic = models.ForeignKey(
        "workshops.WorkshopMember",
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SCHEDULED
    )
    on_the_way_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["mechanic", "starts_at"],
                name="uniq_appointment_mechanic_start",
            ),
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=F("starts_at")),
                name="appointment_ends_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.starts_at:%d.%m.%Y %H:%M} – {self.mechanic}"
