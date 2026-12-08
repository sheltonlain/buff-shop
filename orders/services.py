"""Checkout and order-status business rules, kept out of views so they can be unit tested."""

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from cart.services import cart_items, cart_subtotal
from catalog.models import Product

from .models import FINAL_STATUSES, Order, OrderItem
from .passcodes import new_unique_passcode, normalize_passcode


class CheckoutError(Exception):
    """Checkout was refused; the message names the problem item for the customer."""


def checkout(user):
    """Turn the user's cart into an order, all or nothing.

    Runs in one transaction. Each line's stock is taken with a conditional update that
    only succeeds if enough remains, so stock never goes negative even when two customers
    buy the last unit at once. Any failure raises CheckoutError and rolls everything back.
    """
    with transaction.atomic():
        items = list(cart_items(user))
        if not items:
            raise CheckoutError("Your cart is empty.")
        for item in items:
            product = item.product
            if not product.is_active:
                raise CheckoutError(
                    f"{product.name} is no longer sold. Nothing was ordered; "
                    "please remove it from your cart."
                )
            taken = Product.objects.filter(
                pk=product.pk, is_active=True, stock__gte=item.quantity
            ).update(stock=F("stock") - item.quantity)
            if not taken:
                stock = Product.objects.values_list("stock", flat=True).get(pk=product.pk)
                raise CheckoutError(
                    f"Only {stock} of {product.name} left, but your cart has {item.quantity}. "
                    "Nothing was ordered; please update your cart."
                )

        order = Order.objects.create(
            customer=user, passcode=new_unique_passcode(), total=cart_subtotal(items)
        )
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order,
                product=item.product,
                product_name=item.product.name,
                unit_price=item.product.price,
                quantity=item.quantity,
            )
            for item in items
        )
        user.cart_items.all().delete()
    return order


class OrderStatusError(Exception):
    """A status change was refused; the message says why, for staff."""


def advance_order(order):
    """Move `order` one step forward: Placed -> Preparing -> Ready for Pick Up.

    Raises OrderStatusError for any other status. The update is conditional on the
    status we read, so two staff pressing the button at once can't skip a step.
    """
    current = order.status
    target = order.next_status
    if target is None:
        raise OrderStatusError(
            f"{order.number} is {order.get_status_display()} and can't be advanced here."
        )
    moved = Order.objects.filter(pk=order.pk, status=current).update(
        status=target, updated_at=timezone.now()
    )
    if not moved:
        raise OrderStatusError(f"{order.number} was changed by someone else. Please retry.")
    order.status = target
    return order


def cancel_order(order):
    """Cancel a non-final `order` and return every item's quantity to stock.

    The status change and the restock happen in one transaction. The status update is
    conditional on the order still being non-final, so a double submit can never
    restock twice. Raises OrderStatusError for Picked Up or Cancelled orders.
    """
    with transaction.atomic():
        cancelled = (
            Order.objects.filter(pk=order.pk)
            .exclude(status__in=FINAL_STATUSES)
            .update(status=Order.Status.CANCELLED, updated_at=timezone.now())
        )
        if not cancelled:
            order.refresh_from_db(fields=["status"])
            raise OrderStatusError(
                f"{order.number} is {order.get_status_display()} and can't be cancelled."
            )
        for item in order.items.all():
            Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
    order.status = Order.Status.CANCELLED
    return order


def find_order_by_passcode(code):
    """The order whose pickup passcode matches `code`, or None.

    Accepts typed or scanned input: case, dashes, and whitespace are ignored.
    """
    normalized = normalize_passcode(code)
    if not normalized:
        return None
    return (
        Order.objects.select_related("customer")
        .prefetch_related("items")
        .filter(passcode=normalized)
        .first()
    )


class PickupError(Exception):
    """Pickup was refused; the message tells staff not to hand the items over."""


PICKUP_REFUSALS = {
    Order.Status.PICKED_UP: "{number} was already picked up. Do not hand over any items.",
    Order.Status.CANCELLED: "{number} was cancelled. Do not hand over any items.",
}
NOT_READY = "{number} is {status}, not ready for pickup. Do not hand over any items."


def pickup_refusal(order):
    """Why `order` can't be collected right now, for staff, or None if it is Ready."""
    if order.status == Order.Status.READY:
        return None
    template = PICKUP_REFUSALS.get(order.status, NOT_READY)
    return template.format(number=order.number, status=order.get_status_display())


def confirm_pickup(order):
    """Mark a Ready for Pick Up `order` as Picked Up. This is the only way to set Picked Up.

    The update is conditional on the order still being Ready, so a double submit or a
    concurrent cancel can't slip through. Raises PickupError for any other status.
    """
    picked_up = Order.objects.filter(pk=order.pk, status=Order.Status.READY).update(
        status=Order.Status.PICKED_UP, updated_at=timezone.now()
    )
    if not picked_up:
        order.refresh_from_db(fields=["status"])
        raise PickupError(pickup_refusal(order))
    order.status = Order.Status.PICKED_UP
    return order
