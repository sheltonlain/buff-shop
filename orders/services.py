"""Checkout business rules, kept out of views so they can be unit tested."""

from django.db import transaction
from django.db.models import F

from cart.services import cart_items, cart_subtotal
from catalog.models import Product

from .models import Order, OrderItem
from .passcodes import new_unique_passcode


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
