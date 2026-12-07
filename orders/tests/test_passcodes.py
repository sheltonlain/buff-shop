import pytest

from orders import passcodes
from orders.factories import OrderFactory
from orders.models import Order


@pytest.mark.django_db
def test_passcodes_are_8_safe_characters_unique_and_shown_with_a_dash(monkeypatch):
    codes = [passcodes.generate_passcode() for _ in range(200)]
    for code in codes:
        assert len(code) == 8
        assert not set(code) & set("0O1IL")
        assert set(code) <= set("ABCDEFGHJKMNPQRSTUVWXYZ23456789")
    assert len(set(codes)) > 190  # random, not a fixed or sequential value

    taken = OrderFactory(passcode="AAAABBBB")
    assert taken.passcode_display == "AAAA-BBBB"

    # Force a collision: the first draw matches an existing order, so a new one is drawn.
    draws = iter(["AAAABBBB", "CCCCDDDD"])
    monkeypatch.setattr(passcodes, "generate_passcode", lambda: next(draws))
    assert passcodes.new_unique_passcode() == "CCCCDDDD"
    assert not Order.objects.filter(passcode="CCCCDDDD").exists()
