from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views import View
from django.views.generic import DetailView, ListView

from .models import Order
from .qr import pickup_qr_svg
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


class CustomerOrderMixin(LoginRequiredMixin):
    """One of the logged-in customer's own orders, with its pickup QR code.

    Anyone else's order is a 404, so customers cannot even learn that it exists.
    """

    context_object_name = "order"

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).prefetch_related("items")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["qr_svg"] = pickup_qr_svg(self.request, self.object)
        return context


class OrderConfirmationView(CustomerOrderMixin, DetailView):
    template_name = "orders/confirmation.html"


class OrderListView(LoginRequiredMixin, ListView):
    template_name = "orders/order_list.html"
    context_object_name = "orders"

    def get_queryset(self):
        # Model ordering is newest first.
        return Order.objects.filter(customer=self.request.user)


class OrderDetailView(CustomerOrderMixin, DetailView):
    """The itemized receipt, built from the snapshots taken at checkout."""

    template_name = "orders/order_detail.html"
