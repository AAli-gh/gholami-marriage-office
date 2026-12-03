from apps.audit.models import AuditEvent


def record_staff_event(*, actor, action, obj, changes, request=None):
    remote_addr = request.META.get("REMOTE_ADDR") if request else None
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        object_type=obj._meta.label_lower,
        object_id=str(obj.pk),
        changes=changes,
        source_ip=remote_addr,
    )
