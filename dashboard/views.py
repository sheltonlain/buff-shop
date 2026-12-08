from django.contrib import messages
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from catalog.models import Category, Product
from catalog.services import delete_category, delete_product, set_product_active
from orders.models import OrderItem

from .forms import CategoryForm, ProductForm
from .mixins import StaffRequiredMixin


class DashboardHomeView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"


def safe_next(request, fallback):
    """The POSTed `next` URL if it stays on this site, else `fallback`."""
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return fallback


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


class ProductCreateView(StaffRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "dashboard/product_form.html"
    success_url = reverse_lazy("dashboard:product_list")

    def form_valid(self, form):
        messages.success(self.request, f"Added {form.instance.name}.")
        return super().form_valid(form)


class ProductUpdateView(StaffRequiredMixin, UpdateView):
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


# --- Pickup -----------------------------------------------------------------


class PickupVerifyView(StaffRequiredMixin, TemplateView):
    """Pickup verification. Placeholder until Phase 8; the QR code already links here."""

    template_name = "dashboard/pickup.html"
