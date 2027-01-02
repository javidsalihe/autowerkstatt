"""Fill the database with demo data for local development.

Usage (from the backend folder):
    uv run python manage.py seed_demo

The command is safe to run more than once: existing rows are reused.
It refuses to run when DEBUG is False.
"""

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.appointments.models import Appointment, AppointmentRequest
from apps.notifications.models import Notification, NotificationDelivery
from apps.quotes.models import Quote, QuoteRequest
from apps.vehicles.models import Vehicle, VehicleMake, VehicleModel
from apps.workshops.models import (
    Closure,
    OpeningHours,
    Service,
    ServiceTranslation,
    Workshop,
    WorkshopMember,
)

PASSWORD = "Demo12345!"

# (duration in minutes, German name, Persian name)
SERVICES = [
    (45, "Ölwechsel", "تعویض روغن"),
    (60, "Bremsen prüfen", "بررسی ترمز"),
    (45, "Reifenwechsel", "تعویض تایر"),
    (120, "Inspektion", "بازرسی کامل"),
    (60, "Sonstiges", "سایر"),
]

CLOSURES = [
    (date(2027, 3, 26), "Karfreitag"),
    (date(2027, 3, 29), "Ostermontag"),
    (date(2027, 5, 1), "Tag der Arbeit"),
]

# (email, first name, last name, language, make, model, license plate, year)
CUSTOMERS = [
    ("ali@example.com", "Ali", "Ahmadi", "fa", "Toyota", "Corolla", "B-AB 123", 2018),
    (
        "sara@example.com",
        "Sara",
        "Rahimi",
        "fa",
        "Volkswagen",
        "Golf",
        "B-CD 456",
        2020,
    ),
    (
        "omar@example.com",
        "Omar",
        "Karimi",
        "fa",
        "Volkswagen",
        "Polo",
        "B-EF 789",
        2016,
    ),
    ("lena@example.com", "Lena", "Schmidt", "de", "BMW", "3er", "B-LS 321", 2019),
    ("karim@example.com", "Karim", "Nazari", "fa", "Toyota", "Yaris", "B-KN 654", 2021),
    ("nina@example.com", "Nina", "Weber", "de", "Volkswagen", "Golf", "B-NW 987", 2022),
]

QUEUE_EMAILS = [
    "ali@example.com",
    "sara@example.com",
    "omar@example.com",
    "lena@example.com",
    "karim@example.com",
]


def make_user(email, **fields):
    user = User.objects.filter(email=email).first()
    if user is None:
        user = User.objects.create_user(email=email, password=PASSWORD, **fields)
    return user


def make_service(workshop, minutes, name_de, name_fa):
    translation = (
        ServiceTranslation.objects.filter(
            service__workshop=workshop, language="de", name=name_de
        )
        .select_related("service")
        .first()
    )
    if translation is not None:
        return translation.service
    service = Service.objects.create(workshop=workshop, duration_minutes=minutes)
    ServiceTranslation.objects.create(service=service, language="de", name=name_de)
    ServiceTranslation.objects.create(service=service, language="fa", name=name_fa)
    return service


def setup_workshop():
    workshop, _ = Workshop.objects.get_or_create(
        slug="auto-mueller",
        defaults={
            "name": "Auto Müller",
            "phone": "+49 30 1234567",
            "email": "info@auto-mueller.example",
            "street": "Hauptstraße 5",
            "postal_code": "10115",
            "city": "Berlin",
        },
    )

    hans = make_user(
        "hans@werkstatt.de",
        first_name="Hans",
        last_name="Müller",
        role=Role.MECHANIC,
        language="de",
        phone="+49 175 1112233",
        notify_by_sms=True,
    )
    mechanic, _ = WorkshopMember.objects.get_or_create(workshop=workshop, user=hans)

    for weekday in range(5):
        for opens, closes in ((time(8), time(12)), (time(13), time(17))):
            OpeningHours.objects.get_or_create(
                workshop=workshop,
                weekday=weekday,
                opens_at=opens,
                defaults={"closes_at": closes},
            )
    OpeningHours.objects.get_or_create(
        workshop=workshop,
        weekday=5,
        opens_at=time(9),
        defaults={"closes_at": time(13)},
    )

    for day, reason in CLOSURES:
        Closure.objects.get_or_create(
            workshop=workshop, date=day, defaults={"reason": reason}
        )

    services = {
        name_de: make_service(workshop, minutes, name_de, name_fa)
        for minutes, name_de, name_fa in SERVICES
    }
    return workshop, mechanic, services


def setup_customers():
    vehicles = {}
    for email, first, last, language, make_name, model_name, plate, year in CUSTOMERS:
        owner = make_user(email, first_name=first, last_name=last, language=language)
        make, _ = VehicleMake.objects.get_or_create(name=make_name)
        model, _ = VehicleModel.objects.get_or_create(make=make, name=model_name)
        vehicle, _ = Vehicle.objects.get_or_create(
            owner=owner,
            license_plate=plate,
            defaults={"model": model, "year": year},
        )
        vehicles[email] = vehicle
    return vehicles


def next_workday(workshop):
    closed = set(
        Closure.objects.filter(workshop=workshop).values_list("date", flat=True)
    )
    day = timezone.localdate() + timedelta(days=1)
    while day.weekday() >= 5 or day in closed:
        day += timedelta(days=1)
    return day


def at(day, hour):
    return timezone.make_aware(datetime.combine(day, time(hour)))


def setup_activity(workshop, mechanic, services, vehicles):
    """Requests, appointments, quotes and notifications (created only once)."""
    if AppointmentRequest.objects.exists():
        return None

    day = next_workday(workshop)

    # One accepted appointment at 09:00.
    brakes = services["Bremsen prüfen"]
    start = at(day, 9)
    accepted = AppointmentRequest.objects.create(
        vehicle=vehicles["nina@example.com"],
        service=brakes,
        desired_start=start,
        status=AppointmentRequest.Status.ACCEPTED,
    )
    Appointment.objects.create(
        request=accepted,
        mechanic=mechanic,
        starts_at=start,
        ends_at=start + timedelta(minutes=brakes.duration_minutes),
    )

    # Five pending requests for the same slot at 11:00, oldest first.
    oil = services["Ölwechsel"]
    for email in QUEUE_EMAILS:
        AppointmentRequest.objects.create(
            vehicle=vehicles[email], service=oil, desired_start=at(day, 11)
        )

    # One quote with an answer, one still open.
    other = services["Sonstiges"]
    answered = QuoteRequest.objects.create(
        vehicle=vehicles["ali@example.com"],
        service=other,
        description="Die Bremsen machen beim Bremsen schleifende Geräusche.",
        status=QuoteRequest.Status.QUOTED,
    )
    Quote.objects.create(
        quote_request=answered,
        mechanic=mechanic,
        amount=Decimal("185.50"),
        estimated_duration_minutes=90,
        valid_until=timezone.localdate() + timedelta(days=14),
        message="Die vorderen Bremsbeläge müssen erneuert werden.",
    )
    QuoteRequest.objects.create(
        vehicle=vehicles["sara@example.com"],
        service=other,
        description="Die Klimaanlage kühlt nicht mehr.",
    )

    # Two notifications with deliveries in different states.
    accepted_note = Notification.objects.create(
        recipient=vehicles["nina@example.com"].owner,
        kind=Notification.Kind.REQUEST_ACCEPTED,
        appointment_request=accepted,
    )
    NotificationDelivery.objects.create(
        notification=accepted_note,
        channel=NotificationDelivery.Channel.EMAIL,
        status=NotificationDelivery.Status.SENT,
        attempts=1,
        sent_at=timezone.now(),
    )
    NotificationDelivery.objects.create(
        notification=accepted_note,
        channel=NotificationDelivery.Channel.SMS,
        status=NotificationDelivery.Status.FAILED,
        attempts=3,
        error="Invalid phone number",
    )
    quote_note = Notification.objects.create(
        recipient=vehicles["ali@example.com"].owner,
        kind=Notification.Kind.QUOTE_RECEIVED,
        quote_request=answered,
    )
    NotificationDelivery.objects.create(
        notification=quote_note, channel=NotificationDelivery.Channel.EMAIL
    )
    return day


class Command(BaseCommand):
    help = "Fill the database with demo data (development only)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Refusing to run because DEBUG is False.")

        workshop, mechanic, services = setup_workshop()
        vehicles = setup_customers()
        day = setup_activity(workshop, mechanic, services, vehicles)

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write(f"Password for all demo users: {PASSWORD}")
        self.stdout.write("Mechanic: hans@werkstatt.de")
        if day is None:
            self.stdout.write("Requests already exist, so none were added.")
        else:
            self.stdout.write(f"Five pending requests for 11:00 on {day:%d.%m.%Y}.")
