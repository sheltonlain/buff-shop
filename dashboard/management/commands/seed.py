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
from catalog.models import Product
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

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
    help = "Create (or reset) Buff Shop demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        self.seed_users()
        self.seed_catalog()
        self.seed_carts()
        self.seed_orders()

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"  Admin:     admin / {ADMIN_PASSWORD}")
        self.stdout.write(f"  Customers: alice, ben / {CUSTOMER_PASSWORD}")
        for order in Order.objects.filter(status=Order.Status.READY):
            self.stdout.write(
                f"  Ready for pickup: {order.number}, passcode {order.passcode_display}"
            )

    def seed_users(self):
        for username, first, last, is_staff, password in DEMO_USERS:
            factory = StaffFactory if is_staff else UserFactory
            user = factory(username=username)
            user.first_name = first
            user.last_name = last
            user.email = f"{username}@buffshop.example"
            user.is_staff = is_staff
            user.is_superuser = is_staff  # lets the demo admin use /django-admin/
            user.is_active = True
            user.set_password(password)
            user.save()

    def seed_catalog(self):
        demo_names = [product[0] for products in DEMO_PRODUCTS.values() for product in products]
        # Anything else active (a renamed demo product, or one staff added) is archived
        # so the catalog matches the demo set. Archived, not deleted: it may have orders.
        Product.objects.filter(is_active=True).exclude(name__in=demo_names).update(is_active=False)
        for category_name, products in DEMO_PRODUCTS.items():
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

    def seed_carts(self):
        for username, lines in DEMO_CARTS.items():
            user = User.objects.get(username=username)
            CartItem.objects.filter(user=user).delete()
            for product_name, quantity in lines:
                add_to_cart(user, Product.objects.get(name=product_name), quantity)

    def seed_orders(self):
        demo_customers = User.objects.filter(username__in={order[0] for order in DEMO_ORDERS})
        Order.objects.filter(customer__in=demo_customers).delete()
        now = timezone.now()
        for username, status, days_ago, lines in DEMO_ORDERS:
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
