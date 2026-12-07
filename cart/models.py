from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class CartItem(models.Model):
    """One line in a user's cart. There is no Cart model: a cart is a user's CartItems."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items"
    )
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="+")
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"], name="cartitem_unique_user_product"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1), name="cartitem_quantity_gte_1"
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product}"

    @property
    def line_total(self):
        return self.product.price * self.quantity

    @property
    def problem(self):
        """Why checkout would reject this line, or "" if it looks fine right now."""
        product = self.product
        if not product.is_active:
            return "No longer sold. Please remove it."
        if product.stock < 1:
            return "Out of stock. Please remove it."
        if self.quantity > product.stock:
            return f"Only {product.stock} left. Please lower the quantity."
        return ""
