"""End-to-end journey through the real URLs with Django's test client.

A new customer registers, searches, fills a cart, and checks out. Staff then prepare
the order and hand it over after verifying the customer's passcode.
"""

from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import User
from catalog.factories import CategoryFactory, ProductFactory
from orders.models import Order


@pytest.mark.django_db
def test_customer_orders_online_and_staff_hand_it_over(staff):
    devices = CategoryFactory(name="Devices")
    calculator = ProductFactory(
        name="Graphing Calculator", category=devices, price=Decimal("129.00"), stock=5
    )
    ProductFactory(name="Buff Logo Tee", price=Decimal("19.99"), stock=40)

    # --- Customer ------------------------------------------------------------
    shopper = Client()
    response = shopper.post(
        reverse("accounts:register"),
        {
            "username": "dana",
            "email": "dana@example.com",
            "first_name": "Dana",
            "last_name": "Scully",
            "password1": "Gr4phing-Calc!",
            "password2": "Gr4phing-Calc!",
        },
    )
    assert response.url == reverse("catalog:product_list")
    dana = User.objects.get(username="dana")

    # Search ignores case and finds only the calculator.
    results = shopper.get(reverse("catalog:product_list"), {"q": "GRAPHING"})
    assert list(results.context["products"]) == [calculator]

    # Add it twice (one line, quantity 2), then set the quantity to 3 through HTMX.
    add_url = reverse("cart:add", args=[calculator.pk])
    shopper.post(add_url)
    shopper.post(add_url)
    assert dana.cart_items.get().quantity == 2
    update = shopper.post(
        reverse("cart:update", args=[calculator.pk]), {"quantity": 3}, HTTP_HX_REQUEST="true"
    )
    assert "$387.00" in update.content.decode()

    # Check out: stock drops, the cart empties, and the confirmation shows the passcode.
    response = shopper.post(reverse("orders:checkout"), follow=True)
    order = Order.objects.get(customer=dana)
    assert order.status == Order.Status.PLACED
    assert order.total == Decimal("387.00")
    assert order.passcode_display in response.content.decode()
    assert not dana.cart_items.exists()
    calculator.refresh_from_db()
    assert calculator.stock == 2

    # The order is in the customer's history, with the passcode on its page.
    history = shopper.get(reverse("orders:order_list")).content.decode()
    assert order.number in history
    detail = shopper.get(order.get_absolute_url()).content.decode()
    assert order.passcode_display in detail
    assert "Graphing Calculator" in detail

    # --- Staff ---------------------------------------------------------------
    counter = Client()
    counter.force_login(staff)
    advance_url = reverse("dashboard:order_advance", args=[order.pk])
    counter.post(advance_url)
    counter.post(advance_url)
    order.refresh_from_db()
    assert order.status == Order.Status.READY

    # The customer reads the code aloud; staff type it in lowercase with the dash.
    typed = order.passcode_display.lower()
    lookup = counter.get(reverse("dashboard:pickup"), {"code": typed})
    assert lookup.context["order"] == order
    assert "Dana Scully" in lookup.content.decode()
    counter.post(reverse("dashboard:pickup"), {"code": typed})

    order.refresh_from_db()
    assert order.status == Order.Status.PICKED_UP
    calculator.refresh_from_db()
    assert calculator.stock == 2  # handing it over does not touch stock again
