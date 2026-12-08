import pytest
from django.urls import reverse

from catalog.models import Product
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

Status = Order.Status


@pytest.mark.django_db
@pytest.mark.parametrize(
    "action, current",
    [
        ("order_advance", Status.READY),  # Picked Up only via pickup verification
        ("order_advance", Status.PICKED_UP),
        ("order_advance", Status.CANCELLED),
        ("order_cancel", Status.PICKED_UP),
        ("order_cancel", Status.CANCELLED),
    ],
)
def test_invalid_transitions_posted_directly_are_rejected(client, staff, action, current):
    item = OrderItemFactory(order=OrderFactory(status=current), product__stock=10, quantity=2)
    order = item.order
    client.force_login(staff)

    response = client.post(reverse(f"dashboard:{action}", args=[order.pk]), follow=True)

    assert response.status_code == 200
    order.refresh_from_db()
    assert order.status == current
    assert Product.objects.get(pk=item.product_id).stock == 10
    assert "can&#x27;t be" in response.content.decode()


@pytest.mark.django_db
def test_order_list_filters_by_each_status(client, staff):
    orders = {status: OrderFactory(status=status) for status in Status.values}
    client.force_login(staff)
    url = reverse("dashboard:order_list")

    def shown(query):
        return set(client.get(url, query).context["orders"])

    assert shown({}) == set(orders.values())
    assert shown({"status": "all"}) == set(orders.values())
    assert shown({"status": "nonsense"}) == set(orders.values())
    for status, order in orders.items():
        assert shown({"status": status}) == {order}


@pytest.mark.django_db
@pytest.mark.parametrize(
    "current, advance_label, can_cancel",
    [
        (Status.PLACED, "Mark as Preparing", True),
        (Status.PREPARING, "Mark as Ready for Pick Up", True),
        (Status.READY, None, True),
        (Status.PICKED_UP, None, False),
        (Status.CANCELLED, None, False),
    ],
)
def test_detail_page_offers_only_the_next_step_and_cancel_while_open(
    client, staff, current, advance_label, can_cancel
):
    order = OrderFactory(status=current)
    client.force_login(staff)

    content = client.get(reverse("dashboard:order_detail", args=[order.pk])).content.decode()

    advance_url = reverse("dashboard:order_advance", args=[order.pk])
    assert (advance_url in content) == bool(advance_label)
    if advance_label:
        assert advance_label in content
    assert (reverse("dashboard:order_cancel", args=[order.pk]) in content) == can_cancel
    assert "Mark as Picked Up" not in content


@pytest.mark.django_db
def test_detail_page_shows_customer_items_and_total(client, staff):
    item = OrderItemFactory(
        order__customer__first_name="Alice",
        order__customer__last_name="Johnson",
        order__total="39.98",
        product_name="Buff Logo Tee",
        unit_price="19.99",
        quantity=2,
    )
    client.force_login(staff)

    content = client.get(reverse("dashboard:order_detail", args=[item.order.pk])).content.decode()

    for text in ["Alice Johnson", "Buff Logo Tee", "$19.99", "$39.98", item.order.number]:
        assert text in content


@pytest.mark.django_db
def test_staff_can_walk_an_order_to_ready_then_cancel_it_restoring_stock(client, staff):
    item = OrderItemFactory(order=OrderFactory(status=Status.PLACED), product__stock=5, quantity=3)
    order = item.order
    client.force_login(staff)
    advance_url = reverse("dashboard:order_advance", args=[order.pk])

    response = client.post(advance_url)
    assert response.url == reverse("dashboard:order_detail", args=[order.pk])
    order.refresh_from_db()
    assert order.status == Status.PREPARING

    client.post(advance_url)
    order.refresh_from_db()
    assert order.status == Status.READY

    response = client.post(reverse("dashboard:order_cancel", args=[order.pk]), follow=True)
    order.refresh_from_db()
    assert order.status == Status.CANCELLED
    assert Product.objects.get(pk=item.product_id).stock == 8
    assert "back in stock" in response.content.decode()


@pytest.mark.django_db
def test_staff_order_detail_shows_the_progress_tracker(client, staff):
    client.force_login(staff)

    order = OrderFactory(status=Status.PREPARING)
    html = client.get(reverse("dashboard:order_detail", args=[order.pk])).content.decode()
    assert 'aria-label="Order progress"' in html
    assert 'aria-current="step">Preparing</li>' in html

    order = OrderFactory(status=Status.CANCELLED)
    html = client.get(reverse("dashboard:order_detail", args=[order.pk])).content.decode()
    assert 'aria-label="Order progress"' not in html
    assert "This order was cancelled." in html


@pytest.mark.django_db
def test_order_list_shows_item_counts_and_whole_row_links(client, staff):
    order = OrderItemFactory(quantity=2).order
    OrderItemFactory(order=order, quantity=1)
    empty = OrderFactory()
    client.force_login(staff)

    response = client.get(reverse("dashboard:order_list"))

    counts = {o.pk: o.item_count for o in response.context["orders"]}
    assert counts == {order.pk: 3, empty.pk: None}  # units across lines, not lines
    html = response.content.decode()
    assert "3 items" in html
    assert "0 items" in html
    assert f'href="{reverse("dashboard:order_detail", args=[order.pk])}" class="font-mono' in html


@pytest.mark.django_db
def test_order_status_filters_keep_the_scroll_position(client, staff):
    client.force_login(staff)

    html = client.get(reverse("dashboard:order_list")).content.decode()

    assert 'href="?status=placed" class="tab whitespace-nowrap " data-keep-scroll>' in html
    assert "dashboard-keep-scroll" in html  # the script that restores the position
