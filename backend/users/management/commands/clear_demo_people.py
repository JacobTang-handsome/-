from django.core.management.base import BaseCommand

from users.demo_data import clear_demo_people


class Command(BaseCommand):
    help = "Delete all demo teachers and employers."

    def handle(self, *args, **options):
        count = clear_demo_people()
        self.stdout.write(self.style.SUCCESS(f"Deleted {count} demo users."))
