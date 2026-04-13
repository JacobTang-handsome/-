from django.core.management.base import BaseCommand

from users.demo_data import seed_demo_people


class Command(BaseCommand):
    help = "Create demo teachers and employers for local testing."

    def handle(self, *args, **options):
        users = seed_demo_people()
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(users)} demo users."))
