from decimal import Decimal

import pytest

from cart.factories import CartItemFactory
from cart.services import (
    CartError,
    add_to_cart,
    cart_count,
    cart_items,
    cart_subtotal,
    remove_from_cart,
    set_cart_quantity,
    set_quantity,
)
from catalog.factories import ProductFactory


@pytest.mark.django_db
def test_adding_same_product_twice_gives_one_line_with_quantity_two(customer):
    product = ProductFactory(stock=10)

    add_to_cart(customer, product)
    add_to_cart(customer, product)

    lines = list(cart_items(customer))
    assert len(lines) == 1
    assert lines[0].product == product
    assert lines[0].quantity == 2


@pytest.mark.django_db
def test_set_quantity_is_capped_at_stock_and_below_one_removes_the_line(customer):
    product = ProductFactory(stock=3)
    add_to_cart(customer, product)

    set_quantity(customer, product, 10)
    assert [line.quantity for line in cart_items(customer)] == [3]

    set_quantity(customer, product, 2)
    assert [line.quantity for line in cart_items(customer)] == [2]

    set_quantity(customer, product, 0)
    assert list(cart_items(customer)) == []


@pytest.mark.django_db
def test_subtotal_sums_price_times_quantity_across_lines(customer):
    tee = ProductFactory(price=Decimal("19.99"), stock=10)
    hoodie = ProductFactory(price=Decimal("54.99"), stock=10)
    add_to_cart(customer, tee, quantity=3)
    add_to_cart(customer, hoodie)

    assert cart_subtotal(cart_items(customer)) == Decimal("114.96")
    assert cart_subtotal([]) == Decimal("0.00")


@pytest.mark.django_db
def test_add_to_cart_caps_the_line_at_stock(customer):
    product = ProductFactory(stock=3)
    add_to_cart(customer, product, quantity=2)
    item = add_to_cart(customer, product, quantity=5)
    assert item.quantity == 3


@pytest.mark.django_db
@pytest.mark.parametrize("product_kwargs", [{"stock": 0}, {"is_active": False}])
def test_add_to_cart_rejects_sold_out_and_archived_products(customer, product_kwargs):
    product = ProductFactory(**product_kwargs)
    with pytest.raises(CartError):
        add_to_cart(customer, product)
    assert not cart_items(customer).exists()


@pytest.mark.django_db
def test_set_quantity_ignores_products_not_in_the_cart(customer):
    product = ProductFactory(stock=5)
    assert set_quantity(customer, product, 2) is None
    assert not cart_items(customer).exists()


@pytest.mark.django_db
def test_carts_are_per_user_and_remove_only_touches_own_line(customer):
    other = CartItemFactory(quantity=4)
    add_to_cart(customer, other.product)

    remove_from_cart(customer, other.product)

    assert not cart_items(customer).exists()
    other.refresh_from_db()
    assert other.quantity == 4
    assert cart_count(other.user) == 4


@pytest.mark.django_db
def test_cart_line_flags_problems_that_checkout_would_reject():
    assert CartItemFactory(product__stock=5, quantity=2).problem == ""
    assert "Only 1 left" in CartItemFactory(product__stock=1, quantity=2).problem
    assert "Out of stock" in CartItemFactory(product__stock=0).problem
    assert "No longer sold" in CartItemFactory(product__is_active=False).problem


# --- set_cart_quantity (typed quantities) ----------------------------------------------


@pytest.mark.django_db
def test_set_cart_quantity_sets_an_exact_total_creating_the_line_if_needed(customer):
    product = ProductFactory(stock=10)

    assert set_cart_quantity(customer, product, 4).quantity == 4
    assert set_cart_quantity(customer, product, 2).quantity == 2
    assert cart_items(customer).get().quantity == 2


@pytest.mark.django_db
def test_set_cart_quantity_caps_at_stock(customer):
    product = ProductFactory(stock=3)
    assert set_cart_quantity(customer, product, 99).quantity == 3


@pytest.mark.django_db
@pytest.mark.parametrize("quantity", [0, -2])
def test_set_cart_quantity_below_one_removes_the_line(customer, quantity):
    line = CartItemFactory(user=customer, quantity=2)
    assert set_cart_quantity(customer, line.product, quantity) is None
    assert not cart_items(customer).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("fields", [{"stock": 0}, {"is_active": False}])
def test_set_cart_quantity_refuses_to_add_unavailable_products(customer, fields):
    product = ProductFactory(**fields)
    with pytest.raises(CartError):
        set_cart_quantity(customer, product, 1)
    assert not cart_items(customer).exists()


@pytest.mark.django_db
def test_set_cart_quantity_can_still_lower_an_archived_line(customer):
    line = CartItemFactory(user=customer, quantity=3, product__stock=10)
    line.product.is_active = False
    line.product.save()
    assert set_cart_quantity(customer, line.product, 1).quantity == 1
