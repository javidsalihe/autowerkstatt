from datetime import timedelta

from django.db import transaction

from apps.workshops.models import WorkshopMember

from .models import Appointment, AppointmentRequest


def accept_next_request(mechanic, start):
    with transaction.atomic():
        locked = WorkshopMember.objects.select_for_update().get(pk=mechanic.pk)

        if Appointment.objects.filter(mechanic=locked, starts_at=start).exists():
            return None

        winner = (
            AppointmentRequest.objects.filter(
                status=AppointmentRequest.Status.PENDING,
                desired_start=start,
                service__workshop_id=locked.workshop_id,
            )
            .order_by("created_at")
            .first()
        )
        if winner is None:
            return None

        appointment = Appointment.objects.create(
            request=winner,
            mechanic=locked,
            starts_at=start,
            ends_at=start + timedelta(minutes=winner.service.duration_minutes),
        )
        winner.status = AppointmentRequest.Status.ACCEPTED
        winner.save()
        return appointment