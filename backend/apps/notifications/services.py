import logging

from django.utils import timezone

from apps.notifications.models import SMSMessage
from apps.notifications.providers import SMSProviderNotConfigured, get_sms_provider

logger = logging.getLogger(__name__)


def send_template_sms(*, phone_number, template, context, actor=None):
    message = SMSMessage.objects.create(
        phone_number=phone_number,
        template=template,
        created_by=actor,
        status=SMSMessage.Status.QUEUED,
    )
    try:
        provider = get_sms_provider()
    except SMSProviderNotConfigured:
        message.status = SMSMessage.Status.SKIPPED
        message.error_summary = "No SMS provider configured."
        message.save(update_fields=("status", "error_summary"))
        return message
    try:
        result = provider.send(phone_number=phone_number, template=template, context=context)
        message.status = SMSMessage.Status.SENT if result.accepted else SMSMessage.Status.FAILED
        message.provider_reference = result.reference[:160]
        message.error_summary = result.error[:240]
        if result.accepted:
            message.sent_at = timezone.now()
    except Exception:  # Provider errors must not roll back or expose a public booking request.
        logger.exception("SMS delivery failed for SMSMessage id=%s", message.pk)
        message.status = SMSMessage.Status.FAILED
        message.error_summary = "SMS provider error."
    message.save(update_fields=("status", "provider_reference", "error_summary", "sent_at"))
    return message


def notify_appointment_received(appointment):
    return send_template_sms(
        phone_number=appointment.phone_number,
        template="appointment_received",
        context={"tracking_code": appointment.tracking_code, "status": appointment.status},
    )


def notify_appointment_status(appointment, *, actor=None):
    return send_template_sms(
        phone_number=appointment.phone_number,
        template="appointment_status_changed",
        context={"tracking_code": appointment.tracking_code, "status": appointment.status},
        actor=actor,
    )
