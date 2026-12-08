"""The admin reminder bar: counts of orders still Placed and of low-stock products."""

import pytest
from django.urls import reverse

from catalog.factories import ProductFactory
from catalog.models import LOW_STOCK_THRESHOLD
from dashboard.analytics import reminder_counts
from orders.factories import OrderFactory
from orders.models import Order


@pytest.mark.django_db
def test_reminder_counts_only_outstanding_work():
    # Every status once: only the Placed order still needs someone to start it.
    for status in Order.Status.values:
        OrderFactory(status=status)
    OrderFactory(status=Order.Status.PLACED)
    # Active products under the threshold are low; archived and well-stocked ones are not.
    ProductFactory(stock=0)
    ProductFactory(stock=LOW_STOCK_THRESHOLD - 1)
    ProductFactory(stock=LOW_STOCK_THRESHOLD)
    ProductFactory(stock=1, is_active=False)

    assert reminder_counts() == {"placed_orders": 2, "low_stock": 2}


REMINDERS = reverse("dashboard:reminders")
HTMX_POLL = {"HX-Request": "true", "HX-Current-URL": "http://testserver/admin/orders/"}


@pytest.mark.django_db
def test_reminder_bar_is_staff_only_and_shows_handled_work_cleared_on_the_next_poll(
    client, customer, staff
):
    order = OrderFactory(status=Order.Status.PLACED)
    product = ProductFactory(stock=2)

    # A poll from an expired session sends the whole page to login, not into the bar.
    response = client.get(REMINDERS, headers=HTMX_POLL)
    assert response.get("HX-Redirect") == f"{reverse('accounts:login')}?next=/admin/orders/"

    client.force_login(customer)
    assert client.get(REMINDERS, headers=HTMX_POLL).status_code == 403

    client.force_login(staff)
    response = client.get(REMINDERS, headers=HTMX_POLL)
    assert (response.context["placed_orders"], response.context["low_stock"]) == (1, 1)

    # Start preparing the order and restock the product: both reminders clear.
    client.post(reverse("dashboard:order_advance", args=[order.pk]))
    client.post(reverse("dashboard:product_stock", args=[product.pk]), {"stock": "20"})
    response = client.get(REMINDERS, headers=HTMX_POLL)
    assert (response.context["placed_orders"], response.context["low_stock"]) == (0, 0)
    assert "All caught up" in response.content.decode()


def dashboard_page_urls(order, product):
    return [
        reverse("dashboard:home"),
        reverse("dashboard:product_list"),
        reverse("dashboard:product_create"),
        reverse("dashboard:product_edit", args=[product.pk]),
        reverse("dashboard:category_list"),
        reverse("dashboard:category_create"),
        reverse("dashboard:category_edit", args=[product.category.pk]),
        reverse("dashboard:order_list"),
        reverse("dashboard:order_detail", args=[order.pk]),
        reverse("dashboard:pickup"),
        reverse("dashboard:user_list"),
    ]


@pytest.mark.django_db
def test_every_dashboard_page_shows_the_polling_reminder_bar(client, staff):
    order = OrderFactory(status=Order.Status.PLACED)
    OrderFactory(status=Order.Status.PLACED)
    product = ProductFactory(stock=1)
    client.force_login(staff)

    for url in dashboard_page_urls(order, product):
        content = client.get(url).content.decode()
        assert 'id="reminder-bar"' in content, url
        assert f'hx-get="{REMINDERS}"' in content, url
        assert 'hx-trigger="every 30s"' in content, url
        assert '<span data-testid="placed-count">2</span> new orders waiting' in content, url
        assert '<span data-testid="low-stock-count">1</span> product low on stock' in content, url
        assert f'href="{reverse("dashboard:order_list")}?status=placed"' in content, url
        assert f'href="{reverse("dashboard:home")}#low-stock"' in content, url


@pytest.mark.django_db
def test_nav_badges_show_counts_and_the_poll_refreshes_them_out_of_band(client, staff):
    client.force_login(staff)

    # Nothing outstanding: the badges are still rendered, hidden, so a poll can fill them.
    html = client.get(reverse("dashboard:home")).content.decode()
    assert 'id="nav-badge-placed"' in html
    assert 'id="nav-badge-low"' in html
    assert "hidden" in html.split('id="nav-badge-placed"', 1)[1].split(">", 1)[0]

    OrderFactory(status=Order.Status.PLACED)
    OrderFactory(status=Order.Status.PLACED)
    ProductFactory(stock=1)

    html = client.get(reverse("dashboard:category_list")).content.decode()
    assert '>2<span class="sr-only"> new orders</span>' in html
    assert '>1<span class="sr-only"> low on stock</span>' in html

    poll = client.get(REMINDERS, headers=HTMX_POLL).content.decode()
    assert poll.count('hx-swap-oob="true"') == 2
    assert '>2<span class="sr-only"> new orders</span>' in poll
