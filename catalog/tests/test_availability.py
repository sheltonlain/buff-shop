import pytest

from catalog.models import Product


@pytest.mark.parametrize(
    ("stock", "label", "can_buy"),
    [
        (0, "Out of stock", False),
        (1, "Only 1 left!", True),
        (4, "Only 4 left!", True),
        (5, "In stock", True),
        (50, "In stock", True),
    ],
)
def test_availability_badge_follows_stock_thresholds(stock, label, can_buy):
    availability = Product(stock=stock).availability
    assert availability.label == label
    assert availability.can_buy is can_buy
