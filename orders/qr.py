"""Pickup QR codes: the link they encode and the image itself."""

from urllib.parse import urlencode

import qrcode
from django.urls import reverse
from django.utils.safestring import mark_safe
from qrcode.image.svg import SvgPathImage


def pickup_url(request, order):
    """The absolute URL of the staff pickup-verification page, pre-filled with the code.

    Built from the request's host, so a code shown on a phone over the LAN points back
    at the same server the staff tablet can reach.
    """
    path = f"{reverse('dashboard:pickup')}?{urlencode({'code': order.passcode})}"
    return request.build_absolute_uri(path)


def pickup_qr_svg(request, order):
    """An inline SVG QR code of the order's pickup URL, safe to drop into a template."""
    image = qrcode.make(
        pickup_url(request, order), image_factory=SvgPathImage, box_size=10, border=4
    )
    return mark_safe(image.to_string(encoding="unicode"))
