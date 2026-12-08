import pytest

from orders.factories import OrderFactory
from orders.models import Order
from orders.services import PickupError, confirm_pickup, find_order_by_passcode

Status = Order.Status


@pytest.mark.django_db
@pytest.mark.parametrize("typed", ["K7P3QX9M", "k7p3-qx9m", "  K7P3 - QX9M\n", "k7P3qX9m"])
def test_find_order_by_passcode_ignores_case_dashes_and_whitespace(typed):
    order = OrderFactory(passcode="K7P3QX9M")
    OrderFactory()  # another order that must not match

    assert find_order_by_passcode(typed) == order


@pytest.mark.django_db
@pytest.mark.parametrize("typed", ["ZZZZ-ZZZZ", "", None, "K7P3QX9"])
def test_find_order_by_passcode_returns_none_for_unknown_codes(typed):
    OrderFactory(passcode="K7P3QX9M")

    assert find_order_by_passcode(typed) is None


@pytest.mark.django_db
def test_confirm_pickup_moves_a_ready_order_to_picked_up():
    order = OrderFactory(status=Status.READY)

    confirm_pickup(order)

    order.refresh_from_db()
    assert order.status == Status.PICKED_UP


@pytest.mark.django_db
@pytest.mark.parametrize(
    "current", [Status.PLACED, Status.PREPARING, Status.PICKED_UP, Status.CANCELLED]
)
def test_confirm_pickup_is_refused_unless_the_order_is_ready(current):
    order = OrderFactory(status=current)

    with pytest.raises(PickupError, match="not ready for pickup|already|cancelled"):
        confirm_pickup(order)

    order.refresh_from_db()
    assert order.status == current
