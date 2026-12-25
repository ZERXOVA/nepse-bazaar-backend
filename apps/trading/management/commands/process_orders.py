from django.core.management.base import BaseCommand

from apps.trading.engine import process_pending


class Command(BaseCommand):
    help = "Recheck all pending orders."

    def handle(self, *args, **options):
        process_pending()
        self.stdout.write("Pending orders processed.")
