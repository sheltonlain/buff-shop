from dataclasses import dataclass

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

# One threshold shared by customer badges and admin low-stock alerts.
LOW_STOCK_THRESHOLD = 5


@dataclass(frozen=True)
class Availability:
    """What a customer sees about a product's stock."""

    label: str
    level: str  # "in_stock", "low", or "out"

    @property
    def can_buy(self):
        return self.level != "out"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="products/", blank=True)
    is_active = models.BooleanField(default=True, help_text="Untick to archive the product.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=models.Q(stock__gte=0), name="product_stock_gte_0"),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="product_price_gte_0"),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.pk])

    @property
    def availability(self):
        if self.stock <= 0:
            return Availability("Out of stock", "out")
        if self.stock < LOW_STOCK_THRESHOLD:
            return Availability(f"Only {self.stock} left!", "low")
        return Availability("In stock", "in_stock")
