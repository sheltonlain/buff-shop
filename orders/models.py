from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

from .passcodes import PASSCODE_LENGTH, format_passcode


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "Placed"
        PREPARING = "preparing", "Preparing"
        READY = "ready", "Ready for Pick Up"
        PICKED_UP = "picked_up", "Picked Up"
        CANCELLED = "cancelled", "Cancelled"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLACED)
    passcode = models.CharField(max_length=PASSCODE_LENGTH, unique=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse("orders:order_detail", args=[self.pk])

    @property
    def number(self):
        """The customer-facing order number, such as BS-0042."""
        return f"BS-{self.pk:04d}"

    @property
    def is_final(self):
        """Picked Up and Cancelled orders can no longer change, or be collected."""
        return self.status in FINAL_STATUSES

    @property
    def next_status(self):
        """The one forward step staff may take, or None.

        Ready for Pick Up has no next step here: Picked Up is set only by pickup
        verification.
        """
        return NEXT_STATUS.get(self.status)

    @property
    def progress_steps(self):
        """The forward path as tracker steps: dicts with `label`, `done` and `current`.

        A step is done once the order has reached or passed it. Cancelled orders are
        off the path, so they get an empty list and templates show a notice instead.
        """
        if self.status == self.Status.CANCELLED:
            return []
        reached = PROGRESS_PATH.index(self.status)
        return [
            {"label": status.label, "done": i <= reached, "current": i == reached}
            for i, status in enumerate(PROGRESS_PATH)
        ]

    @property
    def passcode_display(self):
        return format_passcode(self.passcode)

    def get_confirmation_url(self):
        return reverse("orders:confirmation", args=[self.pk])


PROGRESS_PATH = [
    Order.Status.PLACED,
    Order.Status.PREPARING,
    Order.Status.READY,
    Order.Status.PICKED_UP,
]

FINAL_STATUSES = {Order.Status.PICKED_UP, Order.Status.CANCELLED}

NEXT_STATUS = {
    Order.Status.PLACED: Order.Status.PREPARING,
    Order.Status.PREPARING: Order.Status.READY,
}


class OrderItem(models.Model):
    """One line of an order. Name and unit price are snapshots taken at checkout."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.PROTECT, related_name="order_items"
    )
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1), name="orderitem_quantity_gte_1"
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"

    @property
    def line_total(self):
        return self.unit_price * self.quantity
