import time

from django.core.management.base import BaseCommand

from transactions.services import finalize_expired_orders


class Command(BaseCommand):
    help = 'Finalize expired failed-order cooling windows and refund both deposits when needed.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--loop',
            action='store_true',
            help='Keep running and process expired orders repeatedly.',
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=60,
            help='Seconds between loop runs when --loop is enabled.',
        )

    def handle(self, *args, **options):
        loop = options['loop']
        interval = max(options['interval'], 5)

        if not loop:
            finalize_expired_orders()
            self.stdout.write(self.style.SUCCESS('Processed expired order windows once.'))
            return

        self.stdout.write(self.style.SUCCESS(f'Order timeout processor started. Interval: {interval}s'))
        while True:
            finalize_expired_orders()
            time.sleep(interval)
