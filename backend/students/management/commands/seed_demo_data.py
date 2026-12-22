from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Compatibility alias for the accounts seed_demo command."

    def handle(self, *args, **options):
        call_command("seed_demo", verbosity=options.get("verbosity", 1))
