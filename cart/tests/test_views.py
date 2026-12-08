from decimal import Decimal

import pytest
from django.urls import reverse

from accounts.factories import DEFAULT_PASSWORD
from cart.factories import CartItemFactory
from cart.models import CartItem
from catalog.factories import ProductFactory

CART_URL = reverse("cart:cart")


def add_url(product):
    return reverse("cart:add", args=[product.pk])


def update_url(product):
    return reverse("cart:update", args=[product.pk])


def remove_url(product):
    return reverse("cart:remove", args=[product.pk])


@pytest.fixture
def shopper(client, customer):
    client.force_login(customer)
    return client


# --- Access ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_anonymous_cart_page_redirects_to_login(client):
    response = client.get(CART_URL)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_anonymous_add_to_cart_redirects_to_login_and_back_to_product(client):
    product = ProductFactory()
    response = client.post(add_url(product))
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))
    assert f"next={product.get_absolute_url()}" in response.url
    assert not CartItem.objects.exists()


@pytest.mark.django_db
def test_anonymous_catalog_add_button_links_to_login(client):
    product = ProductFactory()
    content = client.get(product.get_absolute_url()).content.decode()
    assert f"{reverse('accounts:login')}?next=" in content
    assert add_url(product) not in content


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["cart:update", "cart:remove"])
def test_anonymous_line_changes_redirect_to_login(client, name):
    product = ProductFactory()
    response = client.post(reverse(name, args=[product.pk]), {"quantity": 1})
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["cart:add", "cart:decrement", "cart:update", "cart:remove"])
def test_cart_changes_are_post_only(shopper, name):
    product = ProductFactory()
    assert shopper.get(reverse(name, args=[product.pk])).status_code == 405


# --- Adding -----------------------------------------------------------------------------


@pytest.mark.django_db
def test_add_to_cart_from_catalog_twice_gives_one_line_and_returns_to_page(shopper, customer):
    product = ProductFactory(stock=10)
    content = shopper.get(product.get_absolute_url()).content.decode()
    assert add_url(product) in content

    for _ in range(2):
        response = shopper.post(add_url(product), {"next": product.get_absolute_url()})
        assert response.status_code == 302
        assert response.url == product.get_absolute_url()

    assert list(customer.cart_items.values_list("product", "quantity")) == [(product.pk, 2)]


@pytest.mark.django_db
def test_add_to_cart_ignores_offsite_next_url(shopper):
    response = shopper.post(add_url(ProductFactory()), {"next": "https://evil.example/"})
    assert response.url == CART_URL


@pytest.mark.django_db
def test_add_sold_out_product_shows_error_and_adds_nothing(shopper, customer):
    product = ProductFactory(name="Buff Cap", stock=0)
    response = shopper.post(add_url(product), follow=True)
    assert "Buff Cap is not available" in response.content.decode()
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_add_archived_product_is_not_found(shopper, customer):
    product = ProductFactory(is_active=False)
    assert shopper.post(add_url(product)).status_code == 404
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_add_beyond_stock_is_capped_with_a_warning(shopper, customer):
    product = ProductFactory(name="Buff Tee", stock=2)
    shopper.post(add_url(product), {"quantity": 2})
    response = shopper.post(add_url(product), follow=True)
    assert "Only 2 of Buff Tee in stock" in response.content.decode()
    assert customer.cart_items.get().quantity == 2


# --- Cart page and HTMX line changes -------------------------------------------------------


@pytest.mark.django_db
def test_cart_page_shows_lines_line_totals_and_subtotal(shopper, customer):
    CartItemFactory(
        user=customer, product__name="Buff Tee", product__price=Decimal("19.99"), quantity=3
    )
    CartItemFactory(user=customer, product__name="Buff Hoodie", product__price=Decimal("54.99"))

    response = shopper.get(CART_URL)
    content = response.content.decode()
    assert response.context["subtotal"] == Decimal("114.96")
    for expected in ["Buff Tee", "Buff Hoodie", "$59.97", "$54.99", "$114.96"]:
        assert expected in content


@pytest.mark.django_db
def test_cart_page_only_shows_own_lines(shopper, customer):
    CartItemFactory(product__name="Someone Else's Mug")
    assert "Someone Else" not in shopper.get(CART_URL).content.decode()


@pytest.mark.django_db
def test_htmx_quantity_change_returns_cart_fragment_with_new_totals(shopper, customer):
    line = CartItemFactory(user=customer, product__price=Decimal("10.00"), product__stock=10)

    response = shopper.post(
        update_url(line.product), {"quantity": 4}, headers={"HX-Request": "true"}
    )

    assert response.status_code == 200
    content = response.content.decode()
    assert "<html" not in content  # a fragment, not a full page
    assert "$40.00" in content
    assert 'hx-swap-oob="innerHTML:.cart-count"' in content
    line.refresh_from_db()
    assert line.quantity == 4


@pytest.mark.django_db
def test_htmx_quantity_above_stock_is_clamped_with_notice(shopper, customer):
    line = CartItemFactory(user=customer, product__name="Buff Tee", product__stock=3)
    response = shopper.post(
        update_url(line.product), {"quantity": 99}, headers={"HX-Request": "true"}
    )
    assert "Only 3 of Buff Tee in stock" in response.content.decode()
    line.refresh_from_db()
    assert line.quantity == 3


@pytest.mark.django_db
@pytest.mark.parametrize("quantity", ["0", "-2"])
def test_htmx_quantity_below_one_removes_the_line(shopper, customer, quantity):
    line = CartItemFactory(user=customer)
    response = shopper.post(
        update_url(line.product), {"quantity": quantity}, headers={"HX-Request": "true"}
    )
    assert "Your cart is empty" in response.content.decode()
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_non_numeric_quantity_leaves_line_unchanged(shopper, customer):
    line = CartItemFactory(user=customer, quantity=2)
    response = shopper.post(
        update_url(line.product), {"quantity": "abc"}, headers={"HX-Request": "true"}
    )
    assert "whole number" in response.content.decode()
    line.refresh_from_db()
    assert line.quantity == 2


@pytest.mark.django_db
def test_htmx_remove_updates_subtotal(shopper, customer):
    keep = CartItemFactory(user=customer, product__price=Decimal("5.00"))
    drop = CartItemFactory(user=customer, product__price=Decimal("7.00"))

    response = shopper.post(remove_url(drop.product), headers={"HX-Request": "true"})

    assert response.context["subtotal"] == Decimal("5.00")
    assert list(customer.cart_items.all()) == [keep]


@pytest.mark.django_db
def test_line_changes_without_htmx_redirect_to_cart(shopper, customer):
    line = CartItemFactory(user=customer, product__stock=10)
    response = shopper.post(update_url(line.product), {"quantity": 3})
    assert response.status_code == 302
    assert response.url == CART_URL
    response = shopper.post(remove_url(line.product))
    assert response.url == CART_URL
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_changing_another_users_product_does_not_touch_their_cart(shopper):
    other = CartItemFactory(quantity=4, product__stock=10)
    shopper.post(update_url(other.product), {"quantity": 1})
    shopper.post(remove_url(other.product))
    other.refresh_from_db()
    assert other.quantity == 4


# --- Persistence ----------------------------------------------------------------------------


@pytest.mark.django_db
def test_cart_survives_logout_and_login(client, customer):
    product = ProductFactory(name="Buff Hoodie")
    client.force_login(customer)
    client.post(add_url(product))
    client.post(reverse("accounts:logout"))
    assert client.get(CART_URL).status_code == 302

    assert client.login(username=customer.username, password=DEFAULT_PASSWORD)
    response = client.get(CART_URL)
    assert [item.product for item in response.context["items"]] == [product]
    assert "Buff Hoodie" in response.content.decode()


def decrement_url(product):
    return reverse("cart:decrement", args=[product.pk])


HTMX = {"HX-Request": "true", "HX-Current-URL": "http://testserver/?q=buff"}


@pytest.mark.django_db
def test_catalog_and_detail_show_a_stepper_once_the_product_is_in_your_cart(shopper, customer):
    product = ProductFactory(name="Buff Tee", stock=10)
    other = ProductFactory(name="Buff Mug", stock=10)
    shopper.post(add_url(product))
    shopper.post(add_url(product))

    listing = shopper.get(reverse("catalog:product_list"))
    assert {p.name: p.cart_quantity for p in listing.context["products"]} == {
        "Buff Tee": 2,
        "Buff Mug": 0,
    }
    content = listing.content.decode()
    assert decrement_url(product) in content  # Buff Tee has − / +
    assert decrement_url(other) not in content  # Buff Mug still has plain Add to cart
    detail = shopper.get(product.get_absolute_url()).content.decode()
    assert decrement_url(product) in detail
    assert "in your cart" in detail


@pytest.mark.django_db
def test_stepper_is_per_user(client, customer):
    product = ProductFactory(stock=10)
    CartItemFactory(product=product, quantity=3)  # someone else's cart
    assert decrement_url(product) not in client.get(product.get_absolute_url()).content.decode()
    client.force_login(customer)
    assert decrement_url(product) not in client.get(product.get_absolute_url()).content.decode()


@pytest.mark.django_db
def test_htmx_add_returns_the_control_fragment_with_a_stepper(shopper, customer):
    product = ProductFactory(stock=10)

    response = shopper.post(add_url(product), {"compact": "1"}, headers=HTMX)

    assert response.status_code == 200
    content = response.content.decode()
    assert "<html" not in content
    assert decrement_url(product) in content
    assert response.context["product"].cart_quantity == 1
    assert response.context["compact"] is True
    assert 'hx-swap-oob="innerHTML:.cart-count"' in content
    assert 'value="/?q=buff"' in content  # no-JS fallback returns to the page the user was on


@pytest.mark.django_db
def test_htmx_plus_is_disabled_at_the_stock_limit_and_capped_on_the_server(shopper, customer):
    product = ProductFactory(name="Buff Tee", stock=2)
    shopper.post(add_url(product), headers=HTMX)
    response = shopper.post(add_url(product), headers=HTMX)
    assert 'title="No more in stock"' in response.content.decode()

    response = shopper.post(add_url(product), headers=HTMX)  # a forced extra click
    assert "Only 2 of Buff Tee in stock" in response.content.decode()
    assert customer.cart_items.get().quantity == 2


@pytest.mark.django_db
def test_htmx_minus_takes_one_away_and_at_zero_shows_add_to_cart_again(shopper, customer):
    line = CartItemFactory(user=customer, quantity=2, product__stock=10)

    response = shopper.post(decrement_url(line.product), headers=HTMX)
    assert response.context["product"].cart_quantity == 1
    line.refresh_from_db()
    assert line.quantity == 1

    response = shopper.post(decrement_url(line.product), headers=HTMX)
    content = response.content.decode()
    assert decrement_url(line.product) not in content
    assert "Add to cart" in content
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_minus_without_htmx_redirects_back_and_is_a_no_op_when_not_in_cart(shopper, customer):
    product = ProductFactory()
    response = shopper.post(decrement_url(product), {"next": product.get_absolute_url()})
    assert response.status_code == 302
    assert response.url == product.get_absolute_url()
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_anonymous_minus_redirects_to_login(client):
    product = ProductFactory()
    response = client.post(decrement_url(product))
    assert response.url.startswith(reverse("accounts:login"))


# --- Typed quantities -------------------------------------------------------------------


def set_url(product):
    return reverse("cart:set", args=[product.pk])


@pytest.mark.django_db
def test_stepper_has_a_typed_quantity_box(shopper, customer):
    line = CartItemFactory(user=customer, quantity=2, product__stock=10)
    detail = shopper.get(line.product.get_absolute_url()).content.decode()
    assert set_url(line.product) in detail
    assert f'id="cart-qty-{line.product.pk}" type="number" name="quantity" value="2"' in detail


@pytest.mark.django_db
def test_htmx_typed_quantity_sets_the_total(shopper, customer):
    line = CartItemFactory(user=customer, quantity=1, product__stock=10)

    response = shopper.post(set_url(line.product), {"quantity": "6"}, headers=HTMX)

    assert response.context["product"].cart_quantity == 6
    assert response.context["notice"] == ""
    assert 'hx-swap-oob="innerHTML:.cart-count"' in response.content.decode()


@pytest.mark.django_db
def test_htmx_typed_quantity_over_stock_is_capped_with_a_notice(shopper, customer):
    line = CartItemFactory(user=customer, quantity=1, product__name="Buff Tee", product__stock=4)

    response = shopper.post(set_url(line.product), {"quantity": "50"}, headers=HTMX)

    assert "Only 4 of Buff Tee in stock. Your cart has 4." in response.content.decode()
    line.refresh_from_db()
    assert line.quantity == 4


@pytest.mark.django_db
def test_htmx_typed_zero_removes_and_shows_add_to_cart(shopper, customer):
    line = CartItemFactory(user=customer, quantity=3, product__stock=10)

    content = shopper.post(set_url(line.product), {"quantity": "0"}, headers=HTMX).content.decode()

    assert "Add to cart" in content
    assert not customer.cart_items.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["", "two", "1.5"])
def test_htmx_typed_junk_leaves_the_cart_alone(shopper, customer, value):
    line = CartItemFactory(user=customer, quantity=3, product__stock=10)

    response = shopper.post(set_url(line.product), {"quantity": value}, headers=HTMX)

    assert "Please enter a whole number." in response.content.decode()
    line.refresh_from_db()
    assert line.quantity == 3


@pytest.mark.django_db
def test_typed_quantity_without_htmx_redirects_back_with_a_message(shopper, customer):
    line = CartItemFactory(user=customer, quantity=1, product__name="Buff Tee", product__stock=10)
    next_url = line.product.get_absolute_url()

    response = shopper.post(set_url(line.product), {"quantity": "3", "next": next_url}, follow=True)

    assert response.redirect_chain[-1][0] == next_url
    assert "Your cart has 3 of Buff Tee." in response.content.decode()


@pytest.mark.django_db
def test_anonymous_typed_quantity_redirects_to_login(client):
    product = ProductFactory()
    response = client.post(set_url(product), {"quantity": "2"})
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_detail_add_to_cart_takes_a_typed_quantity(shopper, customer):
    product = ProductFactory(stock=10)
    detail = shopper.get(product.get_absolute_url()).content.decode()
    assert f'id="add-qty-{product.pk}"' in detail

    shopper.post(add_url(product), {"quantity": "3"}, headers=HTMX)

    assert customer.cart_items.get().quantity == 3


@pytest.mark.django_db
def test_catalog_cards_keep_a_plain_add_to_cart(shopper):
    product = ProductFactory(stock=10)
    listing = shopper.get(reverse("catalog:product_list")).content.decode()
    assert f'id="add-qty-{product.pk}"' not in listing


@pytest.mark.django_db
def test_cart_page_minus_and_plus_post_the_new_total(shopper, customer):
    line = CartItemFactory(user=customer, quantity=3, product__stock=3)

    content = shopper.get(CART_URL).content.decode()

    assert 'name="quantity" value="2"' in content  # −
    assert 'name="quantity" value="4"' in content  # +, disabled at the stock limit
    assert 'title="No more in stock"' in content
    response = shopper.post(update_url(line.product), {"quantity": "2"}, headers=HTMX)
    assert response.context["cart_count"] == 2
