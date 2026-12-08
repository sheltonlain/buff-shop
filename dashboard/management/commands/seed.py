"""Create Buff Shop demo data. Safe to rerun: it resets demo records to a known state."""

from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.factories import StaffFactory, UserFactory
from accounts.models import User
from cart.models import CartItem
from cart.services import add_to_cart
from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Category, Product
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

from ._showcase_data import DISABLED_USERS, SHOWCASE_ORDERS, SHOWCASE_PRODUCTS, SHOWCASE_USERS

ADMIN_PASSWORD = "BuffAdmin!2026"
CUSTOMER_PASSWORD = "BuffShop!2026"

DEMO_USERS = [
    # username, first, last, is_staff, password
    ("admin", "Avery", "Admin", True, ADMIN_PASSWORD),
    ("alice", "Alice", "Johnson", False, CUSTOMER_PASSWORD),
    ("ben", "Ben", "Carter", False, CUSTOMER_PASSWORD),
]

DEMO_PRODUCTS = {
    # category: [(name, price, stock, description), ...]
    "Textbooks": [
        (
            "Calculus: Early Transcendentals",
            "189.99",
            12,
            "Required text for MATH 1300 and 2300. Hardcover, 9th edition.",
        ),
        (
            "Introduction to Psychology",
            "95.50",
            3,  # low stock
            "Covers PSYC 1001. Includes an online study-guide access code.",
        ),
    ],
    "Buff Apparel": [
        (
            "Buff Classic Hoodie",
            "54.99",
            25,
            "Heavyweight fleece hoodie in maroon with the gold Buff logo.",
        ),
        ("Buff Logo Tee", "19.99", 40, "Soft cotton tee with the Buff logo across the chest."),
        (
            "Buff Baseball Cap",
            "24.00",
            0,  # out of stock
            "Adjustable maroon cap with an embroidered gold Buff logo.",
        ),
        (
            "Buff Winter Scarf",
            "22.00",
            6,
            "Seasonal knit scarf in maroon and gold. Archived until winter.",
        ),
    ],
    "Devices": [
        (
            "Graphing Calculator",
            "129.00",
            15,
            "Color graphing calculator approved for campus math and science exams.",
        ),
        (
            "USB-C Laptop Charger",
            "39.99",
            8,
            "65W USB-C charger that works with most laptops, tablets, and phones.",
        ),
    ],
}


# Seasonal stock, archived to demo the dashboard's archived filter and un-archive action.
ARCHIVED_PRODUCTS = {"Buff Winter Scarf"}


DEMO_CARTS = {
    # username: [(product name, quantity), ...]
    "alice": [("Buff Classic Hoodie", 1), ("Buff Logo Tee", 2)],
}

# Past orders, oldest first. Product stock above is what is left on the shelf after these,
# so stock and orders stay consistent. Snapshots copy the seeded name and price.
DEMO_ORDERS = [
    # (username, status, days ago, [(product name, quantity), ...])
    ("alice", Order.Status.PICKED_UP, 9, [("Calculus: Early Transcendentals", 1)]),
    ("ben", Order.Status.CANCELLED, 6, [("Buff Classic Hoodie", 1)]),
    ("alice", Order.Status.READY, 3, [("Buff Logo Tee", 2), ("USB-C Laptop Charger", 1)]),
    ("ben", Order.Status.PREPARING, 1, [("Graphing Calculator", 1), ("Buff Baseball Cap", 1)]),
    ("alice", Order.Status.PLACED, 0, [("Introduction to Psychology", 1)]),
]


class Command(BaseCommand):
    help = (
        "Create (or reset) Buff Shop demo data. Plain `seed` builds the PRD set; "
        "`seed --showcase` adds a fuller store for video demos."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--showcase",
            action="store_true",
            help="Add extra customers, categories, products, and a month of orders.",
        )

    @transaction.atomic
    def handle(self, *args, showcase=False, **options):
        users, products, orders = DEMO_USERS, DEMO_PRODUCTS, DEMO_ORDERS
        if showcase:
            users = users + [
                (username, first, last, False, CUSTOMER_PASSWORD)
                for username, first, last in SHOWCASE_USERS
            ]
            products = merge_catalogs(products, SHOWCASE_PRODUCTS)
            orders = orders + SHOWCASE_ORDERS

        self.clear_orders()
        self.seed_users(users)
        self.seed_catalog(products)
        if not showcase:
            self.remove_showcase_extras()
        self.seed_carts()
        self.seed_orders(orders)

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        if showcase:
            self.stdout.write("  Showcase set: extra customers, categories, and a month of orders.")
        self.stdout.write(f"  Admin:     admin / {ADMIN_PASSWORD}")
        customers = [u[0] for u in users if not u[3] and u[0] not in DISABLED_USERS]
        self.stdout.write(f"  Customers: {', '.join(customers)} / {CUSTOMER_PASSWORD}")
        if showcase:
            self.stdout.write(f"  Disabled:  {', '.join(sorted(DISABLED_USERS))} (cannot log in)")
        for order in Order.objects.filter(status=Order.Status.READY):
            self.stdout.write(
                f"  Ready for pickup: {order.number}, passcode {order.passcode_display}"
            )

    def clear_orders(self):
        """Delete every demo and showcase customer's orders; seed_orders recreates them."""
        usernames = {u[0] for u in DEMO_USERS} | {u[0] for u in SHOWCASE_USERS}
        Order.objects.filter(customer__username__in=usernames).delete()

    def seed_users(self, users):
        for username, first, last, is_staff, password in users:
            factory = StaffFactory if is_staff else UserFactory
            user = factory(username=username)
            user.first_name = first
            user.last_name = last
            user.email = f"{username}@buffshop.example"
            user.is_staff = is_staff
            user.is_superuser = is_staff  # lets the demo admin use /django-admin/
            user.is_active = username not in DISABLED_USERS
            user.set_password(password)
            user.save()

    def seed_catalog(self, catalog):
        demo_names = [product[0] for products in catalog.values() for product in products]
        # Anything else active (a renamed demo product, or one staff added) is archived
        # so the catalog matches the demo set. Archived, not deleted: it may have orders.
        Product.objects.filter(is_active=True).exclude(name__in=demo_names).update(is_active=False)
        for category_name, products in catalog.items():
            category = CategoryFactory(name=category_name)
            for name, price, stock, description in products:
                product = Product.objects.filter(name=name).first() or ProductFactory(
                    name=name, category=category
                )
                product.category = category
                product.price = Decimal(price)
                product.stock = stock
                product.description = description
                product.is_active = name not in ARCHIVED_PRODUCTS
                product.save()

    def remove_showcase_extras(self):
        """Take a store seeded with --showcase back to the PRD set.

        Showcase customers go (their orders are already cleared). Showcase products and
        categories are deleted unless something else still uses them, such as an order
        placed during a demo by a newly registered customer; those stay archived.
        """
        User.objects.filter(username__in=[u[0] for u in SHOWCASE_USERS]).delete()
        names = [p[0] for products in SHOWCASE_PRODUCTS.values() for p in products]
        Product.objects.filter(name__in=names, order_items__isnull=True).delete()
        extra_categories = set(SHOWCASE_PRODUCTS) - set(DEMO_PRODUCTS)
        Category.objects.filter(name__in=extra_categories, products__isnull=True).delete()

    def seed_carts(self):
        for username, lines in DEMO_CARTS.items():
            user = User.objects.get(username=username)
            CartItem.objects.filter(user=user).delete()
            for product_name, quantity in lines:
                add_to_cart(user, Product.objects.get(name=product_name), quantity)

    def seed_orders(self, orders):
        now = timezone.now()
        for username, status, days_ago, lines in orders:
            products = [(Product.objects.get(name=name), qty) for name, qty in lines]
            order = OrderFactory(
                customer=User.objects.get(username=username),
                status=status,
                total=sum(product.price * qty for product, qty in products),
            )
            for product, qty in products:
                OrderItemFactory(order=order, product=product, quantity=qty)
            # created_at is auto_now_add, so backdate it with an update.
            placed = now - timedelta(days=days_ago, hours=len(lines))
            Order.objects.filter(pk=order.pk).update(created_at=placed, updated_at=placed)


def merge_catalogs(*catalogs):
    """Combine {category: [products]} dicts, keeping category order."""
    merged = {}
    for catalog in catalogs:
        for category, products in catalog.items():
            merged.setdefault(category, []).extend(products)
    return merged
