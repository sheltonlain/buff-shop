from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views import View
from django.views.generic import DetailView

from .models import Order
from .services import CheckoutError, checkout


class CheckoutView(LoginRequiredMixin, View):
    """Place an order from the cart. POST-only; a GET just goes back to the cart."""

    def get(self, request):
        return redirect("cart:cart")

    def post(self, request):
        try:
            order = checkout(request.user)
        except CheckoutError as error:
            messages.error(request, str(error))
            return redirect("cart:cart")
        return redirect(order.get_confirmation_url())


class OrderConfirmationView(LoginRequiredMixin, DetailView):
    template_name = "orders/confirmation.html"
    context_object_name = "order"

    def get_queryset(self):
        # Customers can only open their own orders; anyone else's is a 404.
        return Order.objects.filter(customer=self.request.user).prefetch_related("items")
