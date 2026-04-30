from django.core.management.base import BaseCommand

from transactions.services import release_pending_referral_rewards


class Command(BaseCommand):
    help = 'Release pending referral rewards whose risk hold window has expired.'

    def handle(self, *args, **options):
        result = release_pending_referral_rewards()
        self.stdout.write(
            self.style.SUCCESS(
                f"Released {result['released']} pending referral rewards; cancelled {result['cancelled']}."
            )
        )
