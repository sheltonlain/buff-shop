"""Catalog business rules, kept out of views so they can be reused and unit tested."""

from django.db.models import Q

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
