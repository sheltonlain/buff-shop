import pytest

from orders.factories import OrderFactory
from orders.qr import pickup_qr_svg, pickup_url


@pytest.mark.django_db
def test_pickup_url_is_the_absolute_admin_pickup_link_with_the_passcode(rf, settings):
    settings.ALLOWED_HOSTS = ["192.168.1.20"]
    order = OrderFactory(passcode="K7P3QX9M")
    request = rf.get("/orders/1/", HTTP_HOST="192.168.1.20:8000")

    assert pickup_url(request, order) == "http://192.168.1.20:8000/admin/pickup/?code=K7P3QX9M"


@pytest.mark.django_db
def test_pickup_qr_is_an_inline_svg(rf):
    svg = pickup_qr_svg(rf.get("/"), OrderFactory())
    assert svg.startswith("<svg")
    assert "<path" in svg
