from django.core.management.base import BaseCommand
from users.models import AdminAuditLog


REQUIRED_KEYS = {'admin_user', 'operation', 'before', 'after', 'reason'}


class Command(BaseCommand):
    help = 'Audit checker for admin operation metadata completeness.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=5000)
        parser.add_argument('--action-prefix', type=str, default='manual_')

    def handle(self, *args, **options):
        limit = int(options['limit'])
        prefix = str(options['action_prefix'] or '').strip()

        qs = AdminAuditLog.objects.all().order_by('-id')
        if prefix:
            qs = qs.filter(action_type__startswith=prefix)
        rows = list(qs[:limit])

        missing = []
        for row in rows:
            metadata = row.metadata or {}
            missing_keys = sorted(list(REQUIRED_KEYS - set(metadata.keys())))
            if missing_keys:
                missing.append((row.id, row.action_type, missing_keys))

        self.stdout.write(self.style.NOTICE(f'checked={len(rows)} missing={len(missing)}'))
        for row_id, action_type, keys in missing[:200]:
            self.stdout.write(f'id={row_id} action={action_type} missing={",".join(keys)}')

        if missing:
            raise SystemExit(2)
