"""Cart business rules, kept out of views so they can be unit tested.

Adding to the cart never reserves stock. Quantities are capped at current stock here,
and checkout re-checks stock regardless.
"""

from decimal import Decimal

from django.db.models import IntegerField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from .models import CartItem


class CartError(Exception):
    """A cart change that cannot be made, such as adding a sold-out product."""


def add_to_cart(user, product, quantity=1):
    """Add `quantity` of `product` to the user's cart, merging with an existing line.

    The line's total quantity is capped at current stock. Archived or sold-out products
    raise CartError. Returns the CartItem.
    """
    if not product.is_active or product.stock < 1:
        raise CartError(f"{product.name} is not available right now.")
    quantity = max(int(quantity), 1)
    item, created = CartItem.objects.get_or_create(
        user=user, product=product, defaults={"quantity": min(quantity, product.stock)}
    )
    if not created:
        item.quantity = min(item.quantity + quantity, product.stock)
        item.save(update_fields=["quantity"])
    return item


def cart_items(user):
    """The user's cart lines, with products loaded."""
    return CartItem.objects.filter(user=user).select_related("product", "product__category")


def cart_count(user):
    """Total number of units in the user's cart."""
    return CartItem.objects.filter(user=user).aggregate(total=Sum("quantity"))["total"] or 0


def set_quantity(user, product, quantity):
    """Set an existing cart line's quantity, capped at stock. Below 1 removes the line.

    Returns the updated CartItem, or None if the line was removed or never existed.
    """
    item = CartItem.objects.filter(user=user, product=product).first()
    if item is None:
        return None
    quantity = min(quantity, product.stock)
    if quantity < 1:
        item.delete()
        return None
    item.quantity = quantity
    item.save(update_fields=["quantity"])
    return item


def set_cart_quantity(user, product, quantity):
    """Make the user's cart hold exactly `quantity` of `product`, capped at stock.

    Unlike `set_quantity`, this creates the line if it is missing, so a typed quantity
    works even if the line was removed elsewhere. Below 1 removes the line. Putting an
    archived or sold-out product into the cart raises CartError, but such a line can
    still be lowered or removed. Returns the CartItem, or None if the cart has none.
    """
    if quantity < 1:
        remove_from_cart(user, product)
        return None
    if CartItem.objects.filter(user=user, product=product).exists():
        return set_quantity(user, product, quantity)
    if not product.is_active or product.stock < 1:
        raise CartError(f"{product.name} is not available right now.")
    return CartItem.objects.create(
        user=user, product=product, quantity=min(quantity, product.stock)
    )


def remove_from_cart(user, product):
    """Remove the product's line from the user's cart, if there is one."""
    CartItem.objects.filter(user=user, product=product).delete()


def cart_subtotal(items):
    """Sum of price × quantity across the given cart lines, as a Decimal."""
    return sum((item.line_total for item in items), Decimal("0.00"))


def with_cart_quantities(products, user):
    """Annotate a Product queryset with `cart_quantity`: how many the user has in their cart."""
    if not user.is_authenticated:
        return products.annotate(cart_quantity=Value(0, output_field=IntegerField()))
    in_cart = CartItem.objects.filter(user=user, product=OuterRef("pk")).values("quantity")[:1]
    return products.annotate(
        cart_quantity=Coalesce(Subquery(in_cart), Value(0), output_field=IntegerField())
    )
