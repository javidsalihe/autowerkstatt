from django.conf import settings
from django.db import models
from django.db.models import F
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Role
from apps.core.models import TimeStampedModel


class Workshop(TimeStampedModel):
    name = models.CharField(_("name"), max_length=150)
    slug = models.SlugField(unique=True)
    phone = models.CharField(_("phone"), max_length=32, blank=True)
    email = models.EmailField(_("email address"), blank=True)
    street = models.CharField(_("street"), max_length=150)
    postal_code = models.CharField(_("postal code"), max_length=10)
    city = models.CharField(_("city"), max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class WorkshopMember(TimeStampedModel):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.PROTECT, related_name="members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="workshop_memberships",
        limit_choices_to={"role": Role.MECHANIC},
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["workshop", "user"], name="uniq_workshop_member"
            )
        ]

    def __str__(self):
        return f"{self.user} @ {self.workshop}"


class Service(TimeStampedModel):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.PROTECT, related_name="services"
    )
    duration_minutes = models.PositiveSmallIntegerField(_("duration (minutes)"))
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["workshop", "id"]

    def __str__(self):
        return f"Service #{self.pk}"


class ServiceTranslation(models.Model):
    service = models.ForeignKey(
        Service, on_delete=models.CASCADE, related_name="translations"
    )
    language = models.CharField(max_length=2, choices=settings.LANGUAGES)
    name = models.CharField(_("name"), max_length=150)
    description = models.TextField(_("description"), blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["service", "language"], name="uniq_service_language"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.language})"


class Weekday(models.IntegerChoices):
    MONDAY = 0, _("Monday")
    TUESDAY = 1, _("Tuesday")
    WEDNESDAY = 2, _("Wednesday")
    THURSDAY = 3, _("Thursday")
    FRIDAY = 4, _("Friday")
    SATURDAY = 5, _("Saturday")
    SUNDAY = 6, _("Sunday")


class OpeningHours(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name="opening_hours"
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    opens_at = models.TimeField()
    closes_at = models.TimeField()

    class Meta:
        ordering = ["workshop", "weekday", "opens_at"]
        verbose_name_plural = "opening hours"
        constraints = [
            models.UniqueConstraint(
                fields=["workshop", "weekday", "opens_at"],
                name="uniq_opening_hours_start",
            ),
            models.CheckConstraint(
                condition=models.Q(opens_at__lt=F("closes_at")),
                name="opening_hours_opens_before_closes",
            ),
        ]
    def __str__(self):
            
            return (
                f"{self.workshop} – {self.get_weekday_display()} "
                f"{self.opens_at:%H:%M}–{self.closes_at:%H:%M}"
            )


class Closure(models.Model):
    workshop = models.ForeignKey(
        Workshop, on_delete=models.CASCADE, related_name="closures"
    )
    date = models.DateField()
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["workshop", "date"]
        constraints = [
            models.UniqueConstraint(
                fields=["workshop", "date"], name="uniq_workshop_closure_date"
            )
        ]
    def __str__(self):
        
        return (
            f"{self.workshop} – {self.get_weekday_display()} "
            f"{self.opens_at:%H:%M}–{self.closes_at:%H:%M}"
        )
