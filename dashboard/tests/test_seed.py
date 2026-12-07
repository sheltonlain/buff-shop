from io import StringIO

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command

from accounts.models import User
from catalog.models import LOW_STOCK_THRESHOLD, Category, Product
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


@pytest.mark.django_db
def test_seed_creates_three_categories_with_low_and_out_of_stock_products():
    run_seed()
    assert set(Category.objects.values_list("name", flat=True)) == {
        "Textbooks",
        "Buff Apparel",
        "Devices",
    }
    products = Product.objects.filter(is_active=True)
    assert products.count() >= 6
    assert all(category.products.exists() for category in Category.objects.all())
    assert products.filter(stock__lt=LOW_STOCK_THRESHOLD).count() == 2
    assert products.filter(stock=0).count() == 1


@pytest.mark.django_db
def test_seed_rerun_resets_products_without_duplicating_them():
    run_seed()
    count = Product.objects.count()
    hoodie = Product.objects.get(name="Buff Classic Hoodie")
    hoodie.stock = 0
    hoodie.is_active = False
    hoodie.save()

    run_seed()
    assert Product.objects.count() == count
    assert Category.objects.count() == 3
    hoodie.refresh_from_db()
    assert hoodie.stock == 25
    assert hoodie.is_active
