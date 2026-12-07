from io import StringIO

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command

from accounts.models import User
from dashboard.management.commands.seed import ADMIN_PASSWORD, CUSTOMER_PASSWORD


def run_seed():
    call_command("seed", stdout=StringIO())


@pytest.mark.django_db
def test_seed_creates_one_admin_and_two_customers():
    run_seed()
    assert User.objects.count() == 3
    assert list(User.objects.filter(is_staff=True).values_list("username", flat=True)) == ["admin"]
    assert authenticate(username="admin", password=ADMIN_PASSWORD)
    assert authenticate(username="alice", password=CUSTOMER_PASSWORD)
    assert authenticate(username="ben", password=CUSTOMER_PASSWORD)


@pytest.mark.django_db
def test_seed_can_be_rerun_and_resets_demo_accounts():
    run_seed()
    alice = User.objects.get(username="alice")
    alice.is_active = False
    alice.set_password("something-else")
    alice.save()

    run_seed()
    assert User.objects.count() == 3
    assert authenticate(username="alice", password=CUSTOMER_PASSWORD)
