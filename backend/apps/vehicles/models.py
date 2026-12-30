from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class VehicleMake(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class VehicleModel(models.Model):
    make = models.ForeignKey(
        VehicleMake, on_delete=models.PROTECT, related_name="models"
    )
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["make", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["make", "name"], name="uniq_vehicle_model_per_make"
            )
        ]

    def __str__(self):
        return f"{self.make} {self.name}"


class Vehicle(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="vehicles",
    )
    model = models.ForeignKey(
        VehicleModel, on_delete=models.PROTECT, related_name="vehicles"
    )
    license_plate = models.CharField(_("license plate"), max_length=15)
    year = models.PositiveSmallIntegerField(
        _("year"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1900), MaxValueValidator(2100)],
    )

    class Meta:
        ordering = ["owner", "license_plate"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "license_plate"],
                name="uniq_vehicle_plate_per_owner",
            )
        ]

    def __str__(self):
        return f"{self.model} ({self.license_plate})"
