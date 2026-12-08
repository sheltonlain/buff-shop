import pytest

from orders.factories import OrderFactory
from orders.models import Order

Status = Order.Status


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status, done_count",
    [(Status.PLACED, 1), (Status.PREPARING, 2), (Status.READY, 3), (Status.PICKED_UP, 4)],
)
def test_progress_steps_mark_every_step_up_to_the_current_one_done(status, done_count):
    steps = OrderFactory(status=status).progress_steps

    assert [s["label"] for s in steps] == ["Placed", "Preparing", "Ready for Pick Up", "Picked Up"]
    assert [s["done"] for s in steps] == [True] * done_count + [False] * (4 - done_count)
    assert [s["current"] for s in steps].index(True) == done_count - 1
    assert sum(s["current"] for s in steps) == 1


@pytest.mark.django_db
def test_cancelled_orders_have_no_progress_steps():
    assert OrderFactory(status=Status.CANCELLED).progress_steps == []


@pytest.mark.django_db
def test_order_page_shows_the_tracker_with_the_current_step(client, customer):
    order = OrderFactory(customer=customer, status=Status.PREPARING)
    client.force_login(customer)

    html = client.get(order.get_absolute_url()).content.decode()

    assert 'aria-label="Order progress"' in html
    assert 'aria-current="step">Preparing<' in html


@pytest.mark.django_db
def test_cancelled_order_page_shows_a_notice_instead_of_the_tracker(client, customer):
    order = OrderFactory(customer=customer, status=Status.CANCELLED)
    client.force_login(customer)

    html = client.get(order.get_absolute_url()).content.decode()

    assert 'aria-label="Order progress"' not in html
    assert "This order was cancelled" in html
