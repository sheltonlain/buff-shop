from decimal import Decimal

import pytest
from django.urls import reverse

from catalog.factories import ProductFactory
from catalog.models import LOW_STOCK_THRESHOLD
from dashboard.analytics import (
    low_stock_products,
    open_order_pipeline,
    top_sellers,
    total_orders,
    total_revenue,
)
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

Status = Order.Status


@pytest.mark.django_db
def test_total_revenue_sums_every_order_except_cancelled():
    OrderFactory(status=Status.PLACED, total=Decimal("10.00"))
    OrderFactory(status=Status.PREPARING, total=Decimal("20.50"))
    OrderFactory(status=Status.READY, total=Decimal("5.25"))
    OrderFactory(status=Status.PICKED_UP, total=Decimal("100.00"))
    OrderFactory(status=Status.CANCELLED, total=Decimal("999.99"))

    revenue = total_revenue()
    assert revenue == Decimal("135.75")
    assert str(revenue) == "135.75"  # exact cents, not SQLite's extra digits


def sell(product, quantity, status=Status.PLACED):
    OrderItemFactory(order=OrderFactory(status=status), product=product, quantity=quantity)


@pytest.mark.django_db
def test_top_sellers_ranks_top_five_by_quantity_from_non_cancelled_orders():
    hoodie = ProductFactory(name="Buff Hoodie")
    sell(hoodie, 3)
    sell(hoodie, 4, status=Status.PICKED_UP)  # 7 across two orders
    sell(ProductFactory(name="Calculator"), 6, status=Status.READY)
    sell(ProductFactory(name="Lab Kit"), 5)
    sell(ProductFactory(name="Mug"), 2)
    sell(ProductFactory(name="Notebook"), 4, status=Status.PREPARING)
    sell(ProductFactory(name="Pen"), 1)  # sixth place: dropped
    cancelled_only = ProductFactory(name="Textbook")
    sell(cancelled_only, 50, status=Status.CANCELLED)
    sell(hoodie, 50, status=Status.CANCELLED)  # must not count toward the hoodie

    rows = top_sellers()
    ranking = [(row["name"], row["quantity_sold"]) for row in rows]
    assert rows[0]["product"] == hoodie  # the live product rides along for its photo

    assert ranking == [
        ("Buff Hoodie", 7),
        ("Calculator", 6),
        ("Lab Kit", 5),
        ("Notebook", 4),
        ("Mug", 2),
    ]


@pytest.mark.django_db
def test_low_stock_lists_active_products_under_threshold_lowest_first():
    ProductFactory(name="Plenty", stock=LOW_STOCK_THRESHOLD)  # at the threshold: not low
    ProductFactory(name="Almost", stock=LOW_STOCK_THRESHOLD - 1)
    ProductFactory(name="Sold out", stock=0)
    ProductFactory(name="Two left", stock=2)
    ProductFactory(name="Archived", stock=1, is_active=False)

    names = [product.name for product in low_stock_products()]

    assert names == ["Sold out", "Two left", "Almost"]


@pytest.mark.django_db
def test_analytics_are_zero_and_empty_with_no_orders():
    assert total_revenue() == Decimal("0.00")
    assert total_orders() == 0
    assert top_sellers() == []


@pytest.mark.django_db
def test_total_orders_counts_every_status_including_cancelled():
    for status in Status.values:
        OrderFactory(status=status)

    assert total_orders() == len(Status.values)


@pytest.mark.django_db
def test_top_sellers_handles_fewer_than_five_products():
    sell(ProductFactory(name="Mug"), 1)
    sell(ProductFactory(name="Hoodie"), 3)

    assert [row["name"] for row in top_sellers()] == ["Hoodie", "Mug"]


@pytest.mark.django_db
def test_top_sellers_use_snapshot_name_and_count_a_renamed_product_once():
    product = ProductFactory(name="Old Name")
    sell(product, 2)
    product.name = "New Name"
    product.save()
    sell(product, 1)
    product.name = "Renamed Again Without Sales"
    product.is_active = False
    product.save()

    assert [(row["name"], row["quantity_sold"]) for row in top_sellers()] == [("New Name", 3)]


@pytest.mark.django_db
def test_dashboard_home_shows_analytics(client, staff):
    OrderItemFactory(
        order=OrderFactory(total=Decimal("1234.50")),
        product__name="Buff Hoodie",
        quantity=3,
    )
    OrderFactory(status=Status.CANCELLED, total=Decimal("99.00"))
    low = ProductFactory(name="Graphing Calculator", stock=2)
    ProductFactory(name="Archived Mug", stock=0, is_active=False)
    client.force_login(staff)

    response = client.get(reverse("dashboard:home"))

    html = response.content.decode()
    assert response.status_code == 200
    assert "$1,234.50" in html
    assert response.context["order_count"] == 2
    assert "Buff Hoodie" in html
    assert "Graphing Calculator" in html
    assert "Only 2 left!" in html
    assert reverse("dashboard:product_edit", args=[low.pk]) in html
    assert "Archived Mug" not in html


@pytest.mark.django_db
def test_open_order_pipeline_counts_each_open_step_in_workflow_order():
    for status in Status.values:
        OrderFactory(status=status)
    OrderFactory(status=Status.PLACED)

    pipeline = [(row["status"], row["label"], row["count"]) for row in open_order_pipeline()]

    assert pipeline == [
        ("placed", "Placed", 2),
        ("preparing", "Preparing", 1),
        ("ready", "Ready for Pick Up", 1),
    ]


@pytest.mark.django_db
def test_open_order_pipeline_shows_zeros_with_no_open_orders():
    OrderFactory(status=Status.PICKED_UP)
    OrderFactory(status=Status.CANCELLED)

    assert [row["count"] for row in open_order_pipeline()] == [0, 0, 0]
