"""Store analytics for the dashboard home. Revenue and best-sellers ignore cancelled orders."""

from decimal import Decimal

from django.db.models import OuterRef, Subquery, Sum

from catalog.models import LOW_STOCK_THRESHOLD, Product
from orders.models import Order, OrderItem

CENTS = Decimal("0.01")


def total_revenue():
    """Sum of totals of every non-cancelled order."""
    live_orders = Order.objects.exclude(status=Order.Status.CANCELLED)
    revenue = live_orders.aggregate(revenue=Sum("total"))["revenue"]
    # SQLite sums Decimals with extra precision; round back to cents.
    return (revenue or Decimal("0")).quantize(CENTS)


def total_orders():
    """Every order ever placed, cancelled ones included: a measure of demand."""
    return Order.objects.count()


def top_sellers(limit=5):
    """Best-selling products by quantity sold in non-cancelled orders, highest first.

    Each row is a dict of product_id, name, and quantity_sold. The name is the snapshot
    from the product's most recent sale, so archived or renamed products still read
    as customers bought them.
    """
    sold = OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
    latest_name = sold.filter(product=OuterRef("product")).order_by("-pk").values("product_name")
    return list(
        sold.values("product_id")
        .annotate(quantity_sold=Sum("quantity"), name=Subquery(latest_name[:1]))
        .order_by("-quantity_sold", "name")
        .values("product_id", "name", "quantity_sold")[:limit]
    )


def low_stock_products():
    """Active products with stock under the shared low-stock threshold, lowest first."""
    return (
        Product.objects.filter(is_active=True, stock__lt=LOW_STOCK_THRESHOLD)
        .select_related("category")
        .order_by("stock", "name")
    )


def reminder_counts():
    """Outstanding work for the admin reminder bar.

    "New" orders are those still Placed, so a reminder clears as soon as staff start
    preparing the order or restock the product; nothing per-user is stored.
    """
    return {
        "placed_orders": Order.objects.filter(status=Order.Status.PLACED).count(),
        "low_stock": low_stock_products().count(),
    }
