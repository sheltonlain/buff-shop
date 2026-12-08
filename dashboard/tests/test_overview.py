"""The overview page's in-place stock adjuster and links to product pages."""

import pytest
from django.urls import reverse

from catalog.factories import ProductFactory
from catalog.models import Product
from catalog.services import StockError, set_product_stock
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

HOME = reverse("dashboard:home")


def stock_url(product):
    return reverse("dashboard:product_stock", args=[product.pk])


@pytest.mark.django_db
@pytest.mark.parametrize("stock", [-1, 2_147_483_648])
def test_set_product_stock_refuses_impossible_counts(stock):
    product = ProductFactory(stock=3)

    with pytest.raises(StockError):
        set_product_stock(product, stock)

    assert Product.objects.get(pk=product.pk).stock == 3


@pytest.mark.django_db
def test_setting_stock_from_the_overview_restocks_and_clears_the_low_stock_row(client, staff):
    product = ProductFactory(name="Graphing Calculator", stock=2)
    client.force_login(staff)

    response = client.post(
        stock_url(product), {"stock": "12", "next": f"{HOME}#low-stock"}, follow=True
    )

    assert response.redirect_chain == [(f"{HOME}#low-stock", 302)]
    assert Product.objects.get(pk=product.pk).stock == 12
    assert "Graphing Calculator now has 12 in stock." in response.content.decode()
    assert product not in response.context["low_stock"]


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["-3", "2.5", "lots", "", "99999999999"])
def test_invalid_stock_from_the_overview_is_refused_with_a_message(client, staff, value):
    product = ProductFactory(name="Lab Kit", stock=2)
    client.force_login(staff)

    response = client.post(stock_url(product), {"stock": value, "next": HOME}, follow=True)

    assert Product.objects.get(pk=product.pk).stock == 2
    assert "Enter a whole number of 0 or more for Lab Kit." in response.content.decode()


@pytest.mark.django_db
def test_setting_stock_is_post_only_staff_only_and_never_redirects_off_site(
    client, customer, staff
):
    product = ProductFactory(stock=2)
    url = stock_url(product)

    assert client.post(url, {"stock": "9"}).status_code == 302  # anonymous → login
    client.force_login(customer)
    assert client.post(url, {"stock": "9"}).status_code == 403
    assert Product.objects.get(pk=product.pk).stock == 2

    client.force_login(staff)
    assert client.get(url).status_code == 405
    response = client.post(url, {"stock": "9", "next": "https://evil.example/"})
    assert response.url == reverse("dashboard:product_list")


@pytest.mark.django_db
def test_overview_links_best_sellers_and_low_stock_to_their_product_pages(client, staff):
    seller = OrderItemFactory(product__name="Buff Hoodie", product__stock=50).product
    low = ProductFactory(name="Lab Kit", stock=1)
    client.force_login(staff)

    html = client.get(HOME).content.decode()

    for product in (seller, low):
        edit_url = reverse("dashboard:product_edit", args=[product.pk])
        assert f'href="{edit_url}?next=/admin/"' in html
    assert f'action="{stock_url(low)}"' in html
    assert f'action="{stock_url(seller)}"' not in html  # only low-stock rows get the adjuster


@pytest.mark.django_db
def test_product_page_opened_from_overview_goes_back_there(client, staff):
    product = ProductFactory(name="Buff Hoodie", stock=10)
    edit_url = reverse("dashboard:product_edit", args=[product.pk])
    client.force_login(staff)

    html = client.get(f"{edit_url}?next={HOME}").content.decode()
    assert f'href="{HOME}" class="btn btn-ghost btn-sm' in html
    assert "&larr; Overview" in html

    data = {
        "name": "Buff Hoodie",
        "description": "",
        "category": product.category.pk,
        "price": "40.00",
        "stock": "15",
        "next": HOME,
    }
    response = client.post(edit_url, data)
    assert response.url == HOME


@pytest.mark.django_db
def test_product_page_opened_from_the_list_still_goes_back_to_the_list(client, staff):
    product = ProductFactory()
    edit_url = reverse("dashboard:product_edit", args=[product.pk])
    client.force_login(staff)

    html = client.get(edit_url).content.decode()
    assert "&larr; All products" in html
    assert 'name="next"' not in html

    html = client.get(f"{edit_url}?next=https://evil.example/").content.decode()
    assert "evil.example" not in html


def page_sections(html):
    """Split the overview into what sits above the low-stock card and the card itself."""
    top, low_stock = html.split('id="low-stock"', 1)
    return top, low_stock


@pytest.mark.django_db
def test_set_stock_returns_to_the_low_stock_card_with_its_message_there(client, staff):
    product = ProductFactory(name="Lab Kit", stock=1)
    ProductFactory(name="Mug", stock=2)  # keeps the list non-empty after the restock
    client.force_login(staff)

    html = client.get(HOME).content.decode()
    assert 'name="next" value="/admin/#low-stock"' in html

    response = client.post(stock_url(product), {"stock": "3", "next": f"{HOME}#low-stock"})
    assert response.url == f"{HOME}#low-stock"

    top, low_stock = page_sections(client.get(response.url).content.decode())
    assert "Lab Kit now has 3 in stock." in low_stock
    assert "Lab Kit now has 3 in stock." not in top
    assert 'role="alert"' not in top


@pytest.mark.django_db
def test_stock_error_message_also_shows_in_the_low_stock_card(client, staff):
    product = ProductFactory(name="Lab Kit", stock=1)
    client.force_login(staff)

    response = client.post(stock_url(product), {"stock": "-1", "next": HOME}, follow=True)

    top, low_stock = page_sections(response.content.decode())
    assert "Enter a whole number of 0 or more for Lab Kit." in low_stock
    assert "alert-error" in low_stock
    assert 'role="alert"' not in top


@pytest.mark.django_db
def test_other_messages_on_the_overview_still_show_at_the_top(client, staff):
    product = ProductFactory(name="Buff Hoodie", stock=10)
    client.force_login(staff)
    data = {
        "name": "Buff Hoodie",
        "description": "",
        "category": product.category.pk,
        "price": "40.00",
        "stock": "10",
        "next": HOME,
    }

    response = client.post(reverse("dashboard:product_edit", args=[product.pk]), data, follow=True)

    top, _ = page_sections(response.content.decode())
    assert "Saved Buff Hoodie." in top


@pytest.mark.django_db
def test_view_all_orders_from_the_overview_offers_a_way_back(client, staff):
    client.force_login(staff)
    orders_url = reverse("dashboard:order_list")

    html = client.get(HOME).content.decode()
    assert f'href="{orders_url}?next=/admin/"' in html

    html = client.get(f"{orders_url}?next={HOME}").content.decode()
    assert f'href="{HOME}" class="btn btn-ghost btn-sm' in html
    assert "&larr; Overview" in html
    # Switching status filters keeps the way back.
    assert 'href="?status=placed&amp;next=/admin/"' in html

    html = client.get(f"{orders_url}?status=placed&next={HOME}").content.decode()
    assert "&larr; Overview" in html


@pytest.mark.django_db
def test_order_list_opened_directly_has_no_back_button(client, staff):
    client.force_login(staff)
    orders_url = reverse("dashboard:order_list")

    for url in (orders_url, f"{orders_url}?next=https://evil.example/"):
        html = client.get(url).content.decode()
        assert "&larr;" not in html
        assert "evil.example" not in html
        assert 'href="?status=placed"' in html


@pytest.mark.django_db
def test_overview_pipeline_links_each_open_step_to_its_filtered_order_list(client, staff):
    OrderFactory(status=Order.Status.PLACED)
    OrderFactory(status=Order.Status.READY)
    client.force_login(staff)

    response = client.get(HOME)
    html = response.content.decode()

    assert [row["count"] for row in response.context["pipeline"]] == [1, 0, 1]
    orders_url = reverse("dashboard:order_list")
    for status in ("placed", "preparing", "ready"):
        assert f'href="{orders_url}?status={status}&amp;next=/admin/"' in html
