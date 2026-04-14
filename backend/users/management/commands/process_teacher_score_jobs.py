import time

from django.core.management.base import BaseCommand

from users.ranking import process_pending_teacher_score_jobs


class Command(BaseCommand):
    help = 'Process queued teacher ranking score refresh jobs.'

    def add_arguments(self, parser):
        parser.add_argument('--loop', action='store_true', help='Keep processing jobs in a loop.')
        parser.add_argument('--interval', type=int, default=30, help='Seconds between loop runs.')
        parser.add_argument('--limit', type=int, default=50, help='Maximum jobs to process per batch.')

    def handle(self, *args, **options):
        loop = options['loop']
        interval = max(int(options['interval']), 5)
        limit = max(int(options['limit']), 1)

        if not loop:
            processed = process_pending_teacher_score_jobs(limit=limit)
            self.stdout.write(self.style.SUCCESS(f'Processed {processed} teacher score job(s).'))
            return

        self.stdout.write(self.style.SUCCESS(f'Teacher score processor started. Interval: {interval}s'))
        while True:
            processed = process_pending_teacher_score_jobs(limit=limit)
            if processed:
                self.stdout.write(self.style.SUCCESS(f'Processed {processed} teacher score job(s).'))
            time.sleep(interval)
