from django.views.generic import DetailView, ListView

from .models import Category, Product
from .services import search_products


class ProductListView(ListView):
    """Public catalog: active products, with optional keyword search and category filter."""

    template_name = "catalog/product_list.html"
    context_object_name = "products"

    def get(self, request, *args, **kwargs):
        self.query = request.GET.get("q", "").strip()
        category_id = request.GET.get("category", "")
        self.category = (
            Category.objects.filter(pk=category_id).first() if category_id.isdigit() else None
        )
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return search_products(self.query, category=self.category)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            query=self.query,
            selected_category=self.category,
            categories=Category.objects.all(),
            **kwargs,
        )


class ProductDetailView(DetailView):
    """Public product page. Archived products are not found."""

    template_name = "catalog/product_detail.html"
    context_object_name = "product"
    queryset = Product.objects.filter(is_active=True).select_related("category")
