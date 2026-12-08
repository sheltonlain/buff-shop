import pytest
from django.urls import reverse

from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

Status = Order.Status
PICKUP_URL = reverse("dashboard:pickup")


@pytest.mark.django_db
def test_staff_verify_a_qr_code_then_confirm_pickup(client, staff):
    item = OrderItemFactory(
        order=OrderFactory(
            status=Status.READY,
            passcode="K7P3QX9M",
            customer__first_name="Alice",
            customer__last_name="Johnson",
        ),
        product_name="Calculus: Early Transcendentals",
        quantity=2,
    )
    order = item.order
    client.force_login(staff)

    # Opening the QR link (here with a messy code) shows the order, code pre-filled.
    content = client.get(PICKUP_URL, {"code": "k7p3-qx9m "}).content.decode()
    assert 'value="K7P3-QX9M"' in content
    for text in [
        order.number,
        "Alice Johnson",
        "Calculus: Early Transcendentals",
        "Ready for Pick Up",
    ]:
        assert text in content
    assert "Confirm pickup" in content

    # Confirming hands the order over.
    response = client.post(PICKUP_URL, {"code": "k7p3-qx9m"}, follow=True)
    order.refresh_from_db()
    assert order.status == Status.PICKED_UP
    assert "picked up" in response.content.decode()

    # A wrong code is clearly refused.
    content = client.get(PICKUP_URL, {"code": "ZZZZ-ZZZZ"}).content.decode()
    assert "No matching order" in content
    assert "Confirm pickup" not in content


@pytest.mark.django_db
@pytest.mark.parametrize(
    "current, reason",
    [
        (Status.PLACED, "not ready for pickup"),
        (Status.PREPARING, "not ready for pickup"),
        (Status.PICKED_UP, "already picked up"),
        (Status.CANCELLED, "was cancelled"),
    ],
)
def test_orders_that_are_not_ready_are_shown_but_cannot_be_picked_up(
    client, staff, current, reason
):
    order = OrderItemFactory(order=OrderFactory(status=current)).order
    client.force_login(staff)

    content = client.get(PICKUP_URL, {"code": order.passcode}).content.decode()
    assert order.number in content
    assert reason in content
    assert "Confirm pickup" not in content

    # Posting the code directly is refused too.
    response = client.post(PICKUP_URL, {"code": order.passcode}, follow=True)
    order.refresh_from_db()
    assert order.status == current
    assert reason in response.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("code", ["ZZZZ-ZZZZ", ""])
def test_posting_an_unknown_code_is_refused(client, staff, code):
    order = OrderFactory(status=Status.READY)
    client.force_login(staff)

    response = client.post(PICKUP_URL, {"code": code}, follow=True)

    assert "No matching order" in response.content.decode()
    order.refresh_from_db()
    assert order.status == Status.READY


@pytest.mark.django_db
def test_page_without_a_code_shows_an_empty_lookup_form(client, staff):
    client.force_login(staff)

    content = client.get(PICKUP_URL).content.decode()

    assert 'name="code"' in content
    assert "No matching order" not in content


@pytest.mark.django_db
def test_customers_cannot_confirm_their_own_pickup(client):
    order = OrderFactory(status=Status.READY)

    response = client.post(PICKUP_URL, {"code": order.passcode})
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))

    client.force_login(order.customer)
    assert client.get(PICKUP_URL, {"code": order.passcode}).status_code == 403
    assert client.post(PICKUP_URL, {"code": order.passcode}).status_code == 403

    order.refresh_from_db()
    assert order.status == Status.READY
