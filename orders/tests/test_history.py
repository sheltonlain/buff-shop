from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

ORDER_LIST_URL = reverse("orders:order_list")


@pytest.mark.django_db
def test_order_list_shows_only_my_orders_newest_first(client, customer):
    now = timezone.now()
    # The newer order gets the lower pk, so the test proves ordering is by date, not id.
    newer = OrderFactory(customer=customer)
    older = OrderFactory(customer=customer)
    someone_elses = OrderFactory()
    Order.objects.filter(pk=older.pk).update(created_at=now - timedelta(days=2))
    Order.objects.filter(pk=newer.pk).update(created_at=now - timedelta(days=1))

    client.force_login(customer)
    response = client.get(ORDER_LIST_URL)

    shown = [order.number for order in response.context["orders"]]
    assert shown == [newer.number, older.number]
    assert someone_elses.number not in response.content.decode()


@pytest.mark.django_db
def test_receipt_shows_snapshot_name_and_price_after_product_changes(client, customer):
    item = OrderItemFactory(
        order__customer=customer,
        order__total=Decimal("109.98"),
        product__name="Buff Hoodie",
        product__price=Decimal("54.99"),
        quantity=2,
    )
    product = item.product
    product.name = "Buff Hoodie (2027 Edition)"
    product.price = Decimal("79.00")
    product.save()

    client.force_login(customer)
    content = client.get(item.order.get_absolute_url()).content.decode()

    for expected in ["Buff Hoodie", "$54.99", "$109.98"]:
        assert expected in content
    for changed in ["2027 Edition", "$79.00", "$158.00"]:
        assert changed not in content


@pytest.mark.django_db
def test_anonymous_order_pages_redirect_to_login(client):
    order = OrderFactory()
    for url in [ORDER_LIST_URL, order.get_absolute_url()]:
        response = client.get(url)
        assert response.status_code == 302
        assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_customers_cannot_open_someone_elses_receipt(client, customer):
    other = OrderItemFactory(product_name="Secret Item").order
    client.force_login(customer)
    response = client.get(other.get_absolute_url())
    assert response.status_code == 404
    assert "Secret Item" not in response.content.decode()


@pytest.mark.django_db
def test_order_list_links_each_order_to_its_receipt(client, customer):
    order = OrderFactory(customer=customer, total=Decimal("19.99"))
    client.force_login(customer)
    content = client.get(ORDER_LIST_URL).content.decode()
    for expected in [order.number, order.get_absolute_url(), "$19.99", "Placed"]:
        assert expected in content


@pytest.mark.django_db
def test_order_list_with_no_orders_invites_shopping(client, customer):
    client.force_login(customer)
    content = client.get(ORDER_LIST_URL).content.decode()
    assert "You haven't placed any orders yet." in content


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["get_absolute_url", "get_confirmation_url"])
def test_open_orders_show_passcode_and_pickup_qr(client, customer, page):
    order = OrderFactory(customer=customer, status=Order.Status.READY)
    client.force_login(customer)
    content = client.get(getattr(order, page)()).content.decode()
    assert order.passcode_display in content
    assert 'id="pickup-qr"' in content
    assert "<svg" in content


@pytest.mark.django_db
@pytest.mark.parametrize("status", [Order.Status.PICKED_UP, Order.Status.CANCELLED])
def test_final_orders_hide_passcode_and_qr(client, customer, status):
    order = OrderFactory(customer=customer, status=status)
    client.force_login(customer)
    content = client.get(order.get_absolute_url()).content.decode()
    assert order.passcode_display not in content
    assert 'id="pickup-qr"' not in content
    assert "nothing to collect" in content


@pytest.mark.django_db
def test_my_orders_link_shown_only_when_logged_in(client, customer):
    assert ORDER_LIST_URL.encode() not in client.get(reverse("catalog:product_list")).content
    client.force_login(customer)
    assert ORDER_LIST_URL.encode() in client.get(reverse("catalog:product_list")).content
