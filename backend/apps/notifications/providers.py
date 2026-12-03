"""SMS provider boundary. No real gateway is called until one is configured."""
from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class DeliveryResult:
    accepted: bool
    reference: str = ""
    error: str = ""


class SMSProviderNotConfigured(RuntimeError):
    pass


def get_sms_provider():
    provider_path = getattr(settings, "SMS_BACKEND", "")
    if not provider_path:
        raise SMSProviderNotConfigured("SMS_BACKEND is not configured.")
    from django.utils.module_loading import import_string
    provider_class = import_string(provider_path)
    return provider_class()
