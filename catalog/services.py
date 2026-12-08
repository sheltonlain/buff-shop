"""Catalog business rules, kept out of views so they can be reused and unit tested."""

from django.db import transaction
from django.db.models import ProtectedError, Q

from .models import Product


def search_products(query="", category=None):
    """Return active products matching `query`, optionally limited to `category`.

    The keyword is matched case-insensitively against name and description.
    `category` may be a Category or its pk; None means every category.
    """
    products = Product.objects.filter(is_active=True).select_related("category")
    query = (query or "").strip()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        products = products.filter(category=category)
    return products


def delete_product(product):
    """Permanently delete `product` if it has never been ordered.

    Returns True if it was deleted. Returns False, leaving it untouched, if any order
    item references it: the database PROTECTs order history, so archive it instead.
    """
    try:
        with transaction.atomic():
            product.delete()
    except ProtectedError:
        return False
    return True


def delete_category(category):
    """Delete `category` if no product (active or archived) belongs to it.

    Returns True if it was deleted, False if products still reference it.
    """
    try:
        with transaction.atomic():
            category.delete()
    except ProtectedError:
        return False
    return True


def set_product_active(product, active):
    """Archive (active=False) or un-archive (active=True) `product`.

    Archived products are hidden from the catalog and rejected at checkout, while
    their order history and receipts stay intact.
    """
    product.is_active = active
    product.save(update_fields=["is_active", "updated_at"])


class StockError(ValueError):
    """A stock count staff entered that can't be saved."""


# PositiveIntegerField's range that every database backend supports.
MAX_STOCK = 2_147_483_647


def set_product_stock(product, stock):
    """Set `product`'s shelf count to `stock` after a restock or count.

    Raises StockError for a negative or impossibly large count; the product is left
    unchanged.
    """
    if stock < 0:
        raise StockError("Stock can't be negative.")
    if stock > MAX_STOCK:
        raise StockError("Stock is too large.")
    product.stock = stock
    product.save(update_fields=["stock", "updated_at"])
