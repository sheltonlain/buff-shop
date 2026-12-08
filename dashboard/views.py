from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Count, Exists, OuterRef, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from accounts.models import User
from accounts.services import AccountError, toggle_user_active
from catalog.models import LOW_STOCK_THRESHOLD, Category, Product
from catalog.services import (
    StockError,
    delete_category,
    delete_product,
    set_product_active,
    set_product_stock,
)
from orders.models import Order, OrderItem
from orders.services import (
    OrderStatusError,
    PickupError,
    advance_order,
    cancel_order,
    confirm_pickup,
    find_order_by_passcode,
    pickup_refusal,
)

from . import analytics
from .forms import CategoryForm, ProductForm
from .mixins import StaffRequiredMixin

# Extra message tag for stock feedback, which the overview shows in its low-stock card.
STOCK_MESSAGE_TAG = "stock"


class DashboardHomeView(StaffRequiredMixin, TemplateView):
    """Analytics overview: revenue, order count, best-sellers, and low stock."""

    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            revenue=analytics.total_revenue(),
            order_count=analytics.total_orders(),
            pipeline=analytics.open_order_pipeline(),
            top_sellers=analytics.top_sellers(),
            low_stock=analytics.low_stock_products(),
            low_stock_threshold=LOW_STOCK_THRESHOLD,
            inline_message_tag=STOCK_MESSAGE_TAG,
            **kwargs,
        )


class ReminderBarView(StaffRequiredMixin, TemplateView):
    """The reminder bar, which every dashboard page polls to refresh itself.

    The response also carries out-of-band copies of the nav badges, so they stay current.
    """

    template_name = "dashboard/partials/reminder_poll.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(**analytics.reminder_counts(), **kwargs)


def safe_next(request, fallback):
    """The `next` URL (POSTed, else in the query string) if it stays on this site.

    Otherwise `fallback`.
    """
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return fallback


class ReturnToNextMixin:
    """Edit views reached with ?next=<url> go back there on Save, Cancel, and Back."""

    back_label = "All products"

    def get_back_url(self):
        return safe_next(self.request, str(self.success_url))

    def get_success_url(self):
        return self.get_back_url()

    def get_context_data(self, **kwargs):
        back_url = self.get_back_url()
        from_overview = back_url == reverse("dashboard:home")
        return super().get_context_data(
            back_url=back_url,
            back_label="Overview" if from_overview else self.back_label,
            next_url=back_url if back_url != str(self.success_url) else "",
            **kwargs,
        )


# --- Products ---------------------------------------------------------------

PRODUCT_FILTERS = {
    "active": ("Active", {"is_active": True}),
    "archived": ("Archived", {"is_active": False}),
    "all": ("All", {}),
}


class ProductListView(StaffRequiredMixin, ListView):
    """Every product, filtered by ?status=active (default), archived, or all."""

    template_name = "dashboard/product_list.html"
    context_object_name = "products"

    def get(self, request, *args, **kwargs):
        status = request.GET.get("status", "active")
        self.status = status if status in PRODUCT_FILTERS else "active"
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Product.objects.filter(**PRODUCT_FILTERS[self.status][1])
            .select_related("category")
            .annotate(has_orders=Exists(OrderItem.objects.filter(product=OuterRef("pk"))))
        )

    def get_context_data(self, **kwargs):
        filters = [(key, label) for key, (label, _) in PRODUCT_FILTERS.items()]
        return super().get_context_data(status=self.status, filters=filters, **kwargs)


class ProductCreateView(StaffRequiredMixin, ReturnToNextMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "dashboard/product_form.html"
    success_url = reverse_lazy("dashboard:product_list")

    def form_valid(self, form):
        messages.success(self.request, f"Added {form.instance.name}.")
        return super().form_valid(form)


class ProductUpdateView(StaffRequiredMixin, ReturnToNextMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "dashboard/product_form.html"
    success_url = reverse_lazy("dashboard:product_list")

    def form_valid(self, form):
        messages.success(self.request, f"Saved {form.instance.name}.")
        return super().form_valid(form)


class ProductActionView(StaffRequiredMixin, View):
    """POST-only action on one product, then back to the product list."""

    http_method_names = ["post"]

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        self.act(product)
        return redirect(safe_next(request, "dashboard:product_list"))

    def act(self, product):
        raise NotImplementedError


class ProductArchiveView(ProductActionView):
    def act(self, product):
        set_product_active(product, False)
        messages.success(self.request, f"Archived {product.name}. It is hidden from the catalog.")


class ProductRestoreView(ProductActionView):
    def act(self, product):
        set_product_active(product, True)
        messages.success(self.request, f"Un-archived {product.name}. It is back in the catalog.")


class ProductStockView(ProductActionView):
    """Set a product's stock count in place, e.g. from the overview's low-stock list."""

    def act(self, product):
        try:
            set_product_stock(product, int(self.request.POST.get("stock", "")))
        except ValueError, StockError:
            messages.error(
                self.request,
                f"Enter a whole number of 0 or more for {product.name}.",
                extra_tags=STOCK_MESSAGE_TAG,
            )
        else:
            messages.success(
                self.request,
                f"{product.name} now has {product.stock} in stock.",
                extra_tags=STOCK_MESSAGE_TAG,
            )


class ProductDeleteView(ProductActionView):
    def act(self, product):
        name = product.name
        if delete_product(product):
            messages.success(self.request, f"Deleted {name}.")
        else:
            messages.error(
                self.request,
                f"{name} has been ordered, so it can't be deleted. Archive it instead.",
            )


# --- Categories -------------------------------------------------------------


class CategoryListView(StaffRequiredMixin, ListView):
    template_name = "dashboard/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.annotate(product_count=Count("products"))


class CategoryCreateView(StaffRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/category_form.html"
    success_url = reverse_lazy("dashboard:category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Added category {form.instance.name}.")
        return super().form_valid(form)


class CategoryUpdateView(StaffRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/category_form.html"
    success_url = reverse_lazy("dashboard:category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Renamed category to {form.instance.name}.")
        return super().form_valid(form)


class CategoryDeleteView(StaffRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        name = category.name
        if delete_category(category):
            messages.success(request, f"Deleted category {name}.")
        else:
            messages.error(
                request,
                f"{name} still has products, so it can't be deleted. "
                "Move them to another category first.",
            )
        return redirect("dashboard:category_list")


# --- Orders -----------------------------------------------------------------


class OrderListView(StaffRequiredMixin, ListView):
    """Every customer order, newest first, filtered by ?status=<status> or all (default)."""

    template_name = "dashboard/order_list.html"
    context_object_name = "orders"

    def get(self, request, *args, **kwargs):
        status = request.GET.get("status", "all")
        self.status = status if status in Order.Status.values else "all"
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        orders = Order.objects.select_related("customer").annotate(
            item_count=Sum("items__quantity")
        )
        if self.status != "all":
            orders = orders.filter(status=self.status)
        return orders

    def get_context_data(self, **kwargs):
        filters = [("all", "All"), *Order.Status.choices]
        status_label = dict(filters)[self.status]
        # Opened from the overview (?next=/admin/): offer a way back, kept across filters.
        back_url = safe_next(self.request, "")
        return super().get_context_data(
            status=self.status,
            status_label=status_label,
            filters=filters,
            back_url=back_url,
            back_label="Overview" if back_url == reverse("dashboard:home") else "Back",
            **kwargs,
        )


class OrderDetailView(StaffRequiredMixin, DetailView):
    """One order with its items, the next valid step, and Cancel while non-final."""

    template_name = "dashboard/order_detail.html"
    context_object_name = "order"
    queryset = Order.objects.select_related("customer").prefetch_related("items")

    def get_context_data(self, **kwargs):
        next_status = self.object.next_status
        label = Order.Status(next_status).label if next_status else None
        return super().get_context_data(next_status_label=label, **kwargs)


class OrderActionView(StaffRequiredMixin, View):
    """POST-only status change. The service validates it; a refusal becomes a message."""

    http_method_names = ["post"]

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        try:
            self.act(order)
        except OrderStatusError as error:
            messages.error(request, str(error))
        return redirect("dashboard:order_detail", pk=order.pk)

    def act(self, order):
        raise NotImplementedError


class OrderAdvanceView(OrderActionView):
    def act(self, order):
        advance_order(order)
        messages.success(self.request, f"{order.number} is now {order.get_status_display()}.")


class OrderCancelView(OrderActionView):
    def act(self, order):
        cancel_order(order)
        messages.success(self.request, f"Cancelled {order.number}. Its items are back in stock.")


# --- Pickup -----------------------------------------------------------------


NO_MATCH = "No matching order for {code}. Check the code and do not hand over any items."


class PickupVerifyView(StaffRequiredMixin, View):
    """Look up an order by pickup passcode and confirm its collection.

    GET ?code=... comes from a QR scan or the typed lookup form and shows the matching
    order. POST code=... confirms pickup, which only succeeds while it is Ready.
    """

    template_name = "dashboard/pickup.html"

    def get(self, request):
        code = request.GET.get("code", "").strip()
        order = find_order_by_passcode(code) if code else None
        context = {
            "code": order.passcode_display if order else code,
            "order": order,
            "refusal": pickup_refusal(order) if order else None,
            "no_match": NO_MATCH.format(code=code) if code and not order else None,
        }
        return render(request, self.template_name, context)

    def post(self, request):
        code = request.POST.get("code", "").strip()
        order = find_order_by_passcode(code)
        if order is None:
            messages.error(request, NO_MATCH.format(code=code or "an empty code"))
            return redirect("dashboard:pickup")
        try:
            confirm_pickup(order)
        except PickupError as error:
            messages.error(request, str(error))
        else:
            name = order.customer.get_full_name() or order.customer.username
            messages.success(request, f"{order.number} picked up by {name}.")
        return redirect(f"{reverse('dashboard:pickup')}?{urlencode({'code': order.passcode})}")


# --- Users ------------------------------------------------------------------


class UserListView(StaffRequiredMixin, ListView):
    """Every registered account, staff first, then by username."""

    template_name = "dashboard/user_list.html"
    context_object_name = "users"
    queryset = User.objects.order_by("-is_staff", "username")


class UserToggleActiveView(StaffRequiredMixin, View):
    """POST-only: disable an active account or re-enable a disabled one."""

    http_method_names = ["post"]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        try:
            toggle_user_active(user, by=request.user)
        except AccountError as error:
            messages.error(request, str(error))
        else:
            state = "Re-enabled" if user.is_active else "Disabled"
            messages.success(request, f"{state} {user.username}.")
        # Land back on the row that was toggled, not the top of the list.
        return redirect(f"{reverse('dashboard:user_list')}#user-{user.pk}")
