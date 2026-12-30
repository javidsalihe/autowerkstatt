from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class QuoteRequest(TimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        QUOTED = "quoted", _("Quoted")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        EXPIRED = "expired", _("Expired")

    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        related_name="quote_requests",
    )
    service = models.ForeignKey(
        "workshops.Service",
        on_delete=models.PROTECT,
        related_name="quote_requests",
    )
    description = models.TextField(_("description"))
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN
    )

    class Meta:
        ordering = ["-created_at"]

    @property
    def customer(self):
        return self.vehicle.owner

    def __str__(self):
        return f"Quote request #{self.pk}"


class Quote(TimeStampedModel):
    quote_request = models.ForeignKey(
        QuoteRequest, on_delete=models.PROTECT, related_name="quotes"
    )
    mechanic = models.ForeignKey(
        "workshops.WorkshopMember",
        on_delete=models.PROTECT,
        related_name="quotes",
    )
    amount = models.DecimalField(
        _("amount"),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    estimated_duration_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["quote_request", "mechanic"],
                name="uniq_quote_per_mechanic",
            )
        ]

    def __str__(self):
        return f"{self.amount} EUR – request #{self.quote_request_id}"
