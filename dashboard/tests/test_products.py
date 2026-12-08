from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Product
from orders.factories import OrderItemFactory


@pytest.mark.django_db
def test_only_never_ordered_products_can_be_deleted(client, staff):
    never_ordered = ProductFactory(name="Typo Product")
    ordered = OrderItemFactory(product__name="Buff Hoodie").product
    client.force_login(staff)

    response = client.post(reverse("dashboard:product_delete", args=[never_ordered.pk]))
    assert response.status_code == 302
    assert not Product.objects.filter(pk=never_ordered.pk).exists()

    # Posting directly for an ordered product is refused with a message, not a crash.
    response = client.post(reverse("dashboard:product_delete", args=[ordered.pk]), follow=True)
    assert response.status_code == 200
    assert Product.objects.filter(pk=ordered.pk).exists()
    assert "Buff Hoodie has been ordered" in response.content.decode()


@pytest.mark.django_db
def test_archiving_hides_a_product_from_the_catalog_but_keeps_receipts(client, staff):
    item = OrderItemFactory(product__name="Buff Winter Scarf")
    product, order = item.product, item.order
    catalog_url = reverse("catalog:product_list")

    client.force_login(staff)
    client.post(reverse("dashboard:product_archive", args=[product.pk]))

    client.logout()
    assert "Buff Winter Scarf" not in client.get(catalog_url).content.decode()
    assert client.get(product.get_absolute_url()).status_code == 404

    # The customer's receipt still shows the archived product.
    client.force_login(order.customer)
    assert "Buff Winter Scarf" in client.get(order.get_absolute_url()).content.decode()

    client.force_login(staff)
    client.post(reverse("dashboard:product_restore", args=[product.pk]))

    client.logout()
    assert "Buff Winter Scarf" in client.get(catalog_url).content.decode()
    assert client.get(product.get_absolute_url()).status_code == 200


def png_upload(name="hoodie.png"):
    buffer = BytesIO()
    Image.new("RGB", (2, 2), "maroon").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def product_data(category, **overrides):
    data = {
        "name": "Buff Beanie",
        "description": "Warm knit beanie.",
        "category": category.pk,
        "price": "14.50",
        "stock": "7",
    }
    return {**data, **overrides}


@pytest.mark.django_db
def test_staff_can_create_a_product_with_an_image(client, staff, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    category = CategoryFactory(name="Buff Apparel")
    client.force_login(staff)

    response = client.post(
        reverse("dashboard:product_create"), product_data(category, image=png_upload())
    )

    assert response.status_code == 302
    product = Product.objects.get(name="Buff Beanie")
    assert (product.category, product.price, product.stock) == (category, Decimal("14.50"), 7)
    assert product.is_active
    assert product.image.name.startswith("products/hoodie")
    assert (tmp_path / product.image.name).exists()


@pytest.mark.django_db
def test_image_is_optional(client, staff):
    client.force_login(staff)
    client.post(reverse("dashboard:product_create"), product_data(CategoryFactory()))
    assert not Product.objects.get(name="Buff Beanie").image


@pytest.mark.django_db
def test_staff_can_edit_price_and_restock(client, staff):
    product = ProductFactory(price=Decimal("10.00"), stock=2)
    client.force_login(staff)

    response = client.post(
        reverse("dashboard:product_edit", args=[product.pk]),
        product_data(product.category, name="Renamed", price="12.25", stock="30"),
    )

    assert response.status_code == 302
    product.refresh_from_db()
    assert (product.name, product.price, product.stock) == ("Renamed", Decimal("12.25"), 30)


@pytest.mark.django_db
@pytest.mark.parametrize("field, value", [("stock", "-1"), ("price", "-0.01"), ("name", "")])
def test_invalid_product_values_are_rejected(client, staff, field, value):
    product = ProductFactory(stock=4, price=Decimal("9.99"))
    client.force_login(staff)

    response = client.post(
        reverse("dashboard:product_edit", args=[product.pk]),
        product_data(product.category, **{field: value}),
    )

    assert response.status_code == 200
    assert field in response.context["form"].errors
    product.refresh_from_db()
    assert (product.stock, product.price) == (4, Decimal("9.99"))


@pytest.mark.django_db
def test_product_list_filters_by_active_or_archived(client, staff):
    ProductFactory(name="Active Tee")
    ProductFactory(name="Old Scarf", is_active=False)
    client.force_login(staff)
    url = reverse("dashboard:product_list")

    def shown(query):
        return {p.name for p in client.get(url, query).context["products"]}

    assert shown({}) == {"Active Tee"}
    assert shown({"status": "active"}) == {"Active Tee"}
    assert shown({"status": "archived"}) == {"Old Scarf"}
    assert shown({"status": "all"}) == {"Active Tee", "Old Scarf"}
    assert shown({"status": "nonsense"}) == {"Active Tee"}


@pytest.mark.django_db
def test_delete_button_works_only_for_never_ordered_products(client, staff):
    never_ordered = ProductFactory()
    ordered = OrderItemFactory().product
    client.force_login(staff)

    content = client.get(reverse("dashboard:product_list")).content.decode()

    assert reverse("dashboard:product_delete", args=[never_ordered.pk]) in content
    assert reverse("dashboard:product_delete", args=[ordered.pk]) not in content
    # Ordered products get a disabled Delete instead, so every row has the same buttons.
    # Each product appears twice: phone card and desktop row.
    assert content.count('data-tip="Already ordered, so archive it instead"') == 2


@pytest.mark.django_db
def test_product_actions_return_to_the_filtered_list_but_never_off_site(client, staff):
    product = ProductFactory()
    client.force_login(staff)
    archive_url = reverse("dashboard:product_archive", args=[product.pk])

    response = client.post(archive_url, {"next": "/admin/products/?status=active"})
    assert response.url == "/admin/products/?status=active"

    response = client.post(archive_url, {"next": "https://evil.example/"})
    assert response.url == reverse("dashboard:product_list")


@pytest.mark.django_db
def test_product_filters_keep_the_scroll_position(client, staff):
    client.force_login(staff)

    html = client.get(reverse("dashboard:product_list")).content.decode()

    for key in ("active", "archived", "all"):
        assert f'href="?status={key}" class="tab' in html
    assert html.count("data-keep-scroll>") == 3


@pytest.mark.django_db
def test_archiving_returns_to_the_same_list_with_its_message_in_a_corner_toast(client, staff):
    product = ProductFactory(name="Buff Hoodie")
    client.force_login(staff)
    list_url = f"{reverse('dashboard:product_list')}?status=all"

    response = client.post(
        reverse("dashboard:product_archive", args=[product.pk]), {"next": list_url}, follow=True
    )

    # Same page it was clicked on, so the keep-scroll script restores the position...
    assert response.redirect_chain[-1][0] == list_url
    html = response.content.decode()
    assert "dashboard-keep-scroll" in html
    # ...and the confirmation floats in view instead of sitting at the top of the page.
    toasts = html.split('id="dashboard-toasts"', 1)[1].split("</main>", 1)[0]
    assert "Buff Hoodie" in toasts.split('role="tablist"', 1)[0]
