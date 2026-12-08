import pytest

from catalog.factories import ProductFactory
from catalog.models import Product
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order
from orders.services import OrderStatusError, advance_order, cancel_order

Status = Order.Status


@pytest.mark.django_db
@pytest.mark.parametrize(
    "current, expected",
    [(Status.PLACED, Status.PREPARING), (Status.PREPARING, Status.READY)],
)
def test_advance_moves_an_order_exactly_one_step_forward(current, expected):
    order = OrderFactory(status=current)

    advance_order(order)

    order.refresh_from_db()
    assert order.status == expected


@pytest.mark.django_db
@pytest.mark.parametrize("current", [Status.READY, Status.PICKED_UP, Status.CANCELLED])
def test_advance_is_refused_from_ready_and_final_statuses(current):
    # Ready -> Picked Up happens only through pickup verification, never here.
    order = OrderFactory(status=current)

    with pytest.raises(OrderStatusError):
        advance_order(order)

    order.refresh_from_db()
    assert order.status == current


def order_with_lines(status, *quantities):
    """An order in `status` with one line per quantity; each product starts at 10 in stock."""
    order = OrderFactory(status=status)
    for quantity in quantities:
        OrderItemFactory(order=order, product=ProductFactory(stock=10), quantity=quantity)
    return order


def stocks(order):
    """Current stock of each line's product, in line order."""
    return [Product.objects.get(pk=item.product_id).stock for item in order.items.all()]


@pytest.mark.django_db
@pytest.mark.parametrize("current", [Status.PLACED, Status.PREPARING, Status.READY])
def test_cancel_returns_every_line_to_stock(current):
    order = order_with_lines(current, 2, 3)

    cancel_order(order)

    order.refresh_from_db()
    assert order.status == Status.CANCELLED
    assert stocks(order) == [12, 13]


@pytest.mark.django_db
@pytest.mark.parametrize("current", [Status.PICKED_UP, Status.CANCELLED])
def test_cancel_is_refused_for_final_orders_and_stock_is_untouched(current):
    # Cancelling twice must not restock twice.
    order = order_with_lines(current, 2, 3)

    with pytest.raises(OrderStatusError):
        cancel_order(order)

    order.refresh_from_db()
    assert order.status == current
    assert stocks(order) == [10, 10]
