from io import StringIO

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command

from accounts.models import User
from catalog.factories import ProductFactory
from catalog.models import LOW_STOCK_THRESHOLD, Category, Product
from dashboard.management.commands.seed import ADMIN_PASSWORD, CUSTOMER_PASSWORD
from orders.models import Order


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


@pytest.mark.django_db
def test_seed_gives_alice_a_cart_and_resets_it_on_rerun():
    run_seed()
    alice = User.objects.get(username="alice")
    expected = {"Buff Classic Hoodie": 1, "Buff Logo Tee": 2}
    assert {i.product.name: i.quantity for i in alice.cart_items.all()} == expected
    assert not User.objects.get(username="ben").cart_items.exists()

    alice.cart_items.all().delete()
    run_seed()
    assert {i.product.name: i.quantity for i in alice.cart_items.all()} == expected


@pytest.mark.django_db
def test_seed_creates_consistent_historical_orders_and_resets_them_on_rerun():
    run_seed()
    orders = Order.objects.prefetch_related("items__product")
    assert {o.customer.username for o in orders} == {"alice", "ben"}
    for order in orders:
        assert order.total == sum(item.line_total for item in order.items.all())
        for item in order.items.all():
            assert item.product_name == item.product.name
            assert item.unit_price == item.product.price
    count = orders.count()
    passcodes = set(Order.objects.values_list("passcode", flat=True))
    assert len(passcodes) == count

    run_seed()
    assert Order.objects.count() == count


@pytest.mark.django_db
def test_seed_gives_demo_customers_orders_in_every_status():
    run_seed()
    assert set(Order.objects.values_list("status", flat=True)) == set(Order.Status.values)
    for username in ["alice", "ben"]:
        statuses = Order.objects.filter(customer__username=username).values_list("status")
        assert len(set(statuses)) >= 2


@pytest.mark.django_db
def test_seed_includes_an_archived_product_hidden_from_the_catalog():
    run_seed()
    scarf = Product.objects.get(name="Buff Winter Scarf")
    assert not scarf.is_active
    assert not scarf.order_items.exists()


@pytest.mark.django_db
def test_seed_rerun_archives_products_outside_the_demo_catalog():
    run_seed()
    demo_active = set(Product.objects.filter(is_active=True).values_list("name", flat=True))
    # A demo product renamed in the dashboard, and one staff added by hand.
    psych = Product.objects.get(name="Introduction to Psychology")
    psych.name = "Introduction to Psych"
    psych.save()
    extra = ProductFactory(name="Hand-added Mug")

    run_seed()

    active = set(Product.objects.filter(is_active=True).values_list("name", flat=True))
    assert active == demo_active
    # Leftovers are archived, not deleted.
    psych.refresh_from_db()
    extra.refresh_from_db()
    assert not psych.is_active
    assert not extra.is_active
