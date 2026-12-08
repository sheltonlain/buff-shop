from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from catalog.models import Product

from .services import (
    CartError,
    add_to_cart,
    cart_count,
    cart_items,
    cart_subtotal,
    remove_from_cart,
    set_cart_quantity,
    set_quantity,
    with_cart_quantities,
)


def parse_quantity(value, default=1):
    """Read a quantity from form data. Anything that is not a whole number gets the default."""
    try:
        return int(value)
    except TypeError, ValueError:
        return default


def cart_context(user, **extra):
    items = list(cart_items(user))
    return {
        "items": items,
        "subtotal": cart_subtotal(items),
        "has_problems": any(item.problem for item in items),
        "cart_count": cart_count(user),
        **extra,
    }


class CartView(LoginRequiredMixin, TemplateView):
    template_name = "cart/cart.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(**cart_context(self.request.user), **kwargs)


class ProductCartControlView(LoginRequiredMixin, View):
    """Base for the catalog's cart control (Add to cart, then − qty +). POST-only.

    HTMX requests get the re-rendered control for that product, so the page does not move.
    Other requests get a flash message and a redirect back to the page they came from.
    """

    http_method_names = ["post"]

    def handle_no_permission(self):
        # After logging in, send the visitor back to the product rather than to this POST URL.
        product = get_object_or_404(Product, pk=self.kwargs["pk"])
        return redirect_to_login(product.get_absolute_url())

    def get_product(self):
        return get_object_or_404(Product, pk=self.kwargs["pk"], is_active=True)

    def post(self, request, pk):
        product = self.get_product()
        level, notice = self.change(request, product)
        if request.htmx:
            product = with_cart_quantities(Product.objects.filter(pk=product.pk), request.user)
            context = {
                "product": product.select_related("category").get(),
                "compact": request.POST.get("compact") == "1",
                "notice": notice if level != messages.SUCCESS else "",
                "cart_count": cart_count(request.user),
            }
            return TemplateResponse(request, "catalog/partials/cart_control_response.html", context)
        if notice:
            messages.add_message(request, level, notice)
        return redirect(self.get_next_url())

    def change(self, request, product):
        """Apply the change. Return (message level, message for the customer or "")."""
        raise NotImplementedError

    def get_next_url(self):
        next_url = self.request.POST.get("next", "")
        if url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={self.request.get_host()}, require_https=False
        ):
            return next_url
        return "cart:cart"


class AddToCartView(ProductCartControlView):
    """Add one (or `quantity`) of a product, capped at stock."""

    def change(self, request, product):
        requested = max(parse_quantity(request.POST.get("quantity")), 1)
        existing = cart_items(request.user).filter(product=product).first()
        before = existing.quantity if existing else 0
        try:
            item = add_to_cart(request.user, product, requested)
        except CartError as error:
            return messages.ERROR, str(error)
        if item.quantity < before + requested:
            return (
                messages.WARNING,
                f"Only {product.stock} of {product.name} in stock. Your cart has {item.quantity}.",
            )
        return messages.SUCCESS, f"Added {product.name} to your cart."


class DecrementCartView(ProductCartControlView):
    """Take one of a product out of the cart. At zero the line is removed."""

    def get_product(self):
        # Archived products can still be taken out of a cart.
        return get_object_or_404(Product, pk=self.kwargs["pk"])

    def change(self, request, product):
        item = cart_items(request.user).filter(product=product).first()
        if item is None:
            return messages.INFO, ""
        set_quantity(request.user, product, item.quantity - 1)
        return messages.INFO, ""


class SetCartQuantityView(ProductCartControlView):
    """Set the quantity typed into the catalog's stepper. 0 removes it; capped at stock."""

    def get_product(self):
        # Archived products can still be lowered or removed.
        return get_object_or_404(Product, pk=self.kwargs["pk"])

    def change(self, request, product):
        requested = parse_quantity(request.POST.get("quantity"), default=None)
        if requested is None:
            return messages.ERROR, "Please enter a whole number."
        try:
            item = set_cart_quantity(request.user, product, requested)
        except CartError as error:
            return messages.ERROR, str(error)
        if item is None:
            return messages.SUCCESS, f"Removed {product.name} from your cart."
        if item.quantity < requested:
            return (
                messages.WARNING,
                f"Only {product.stock} of {product.name} in stock. Your cart has {item.quantity}.",
            )
        return messages.SUCCESS, f"Your cart has {item.quantity} of {product.name}."


class CartLineView(LoginRequiredMixin, View):
    """Base for POST-only cart line changes. HTMX gets the cart body; others get a redirect."""

    http_method_names = ["post"]

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        notice = self.change(request, product)
        if request.htmx:
            return TemplateResponse(
                request,
                "cart/partials/cart_response.html",
                cart_context(request.user, notice=notice),
            )
        if notice:
            messages.warning(request, notice)
        return redirect("cart:cart")

    def change(self, request, product):
        """Apply the change. Return a message for the customer, or ""."""
        raise NotImplementedError


class UpdateCartItemView(CartLineView):
    def change(self, request, product):
        requested = parse_quantity(request.POST.get("quantity"), default=None)
        if requested is None:
            return "Please enter a whole number."
        item = set_quantity(request.user, product, requested)
        if item is not None and item.quantity < requested:
            return f"Only {product.stock} of {product.name} in stock."
        return ""


class RemoveCartItemView(CartLineView):
    def change(self, request, product):
        remove_from_cart(request.user, product)
        return ""
