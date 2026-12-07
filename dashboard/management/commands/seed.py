"""Create Buff Shop demo data. Safe to rerun: it resets demo records to a known state."""

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.factories import StaffFactory, UserFactory

ADMIN_PASSWORD = "BuffAdmin!2026"
CUSTOMER_PASSWORD = "BuffShop!2026"

DEMO_USERS = [
    # username, first, last, is_staff, password
    ("admin", "Avery", "Admin", True, ADMIN_PASSWORD),
    ("alice", "Alice", "Johnson", False, CUSTOMER_PASSWORD),
    ("ben", "Ben", "Carter", False, CUSTOMER_PASSWORD),
]


class Command(BaseCommand):
    help = "Create (or reset) Buff Shop demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        for username, first, last, is_staff, password in DEMO_USERS:
            factory = StaffFactory if is_staff else UserFactory
            user = factory(username=username)
            user.first_name = first
            user.last_name = last
            user.email = f"{username}@buffshop.example"
            user.is_staff = is_staff
            user.is_superuser = is_staff  # lets the demo admin use /django-admin/
            user.is_active = True
            user.set_password(password)
            user.save()

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"  Admin:     admin / {ADMIN_PASSWORD}")
        self.stdout.write(f"  Customers: alice, ben / {CUSTOMER_PASSWORD}")
