from django.contrib.contenttypes.models import ContentType

from .models import AdminAuditLog


def create_admin_audit_log(*, actor, obj, action_type, note='', metadata=None):
    return AdminAuditLog.objects.create(
        actor=actor if getattr(actor, 'is_authenticated', False) else None,
        content_type=ContentType.objects.get_for_model(obj.__class__),
        object_id=obj.pk,
        action_type=action_type,
        note=note or '',
        metadata=metadata or {},
    )
