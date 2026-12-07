from decimal import Decimal

import pytest

from cart.factories import CartItemFactory
from orders.factories import OrderFactory
from orders.models import Order
from orders.services import CheckoutError, checkout


@pytest.mark.django_db
def test_one_short_line_rejects_the_whole_order_and_names_the_item(customer):
    hoodie = CartItemFactory(
        user=customer, product__name="Buff Hoodie", product__stock=5, quantity=2
    )
    tee = CartItemFactory(user=customer, product__name="Buff Tee", product__stock=1, quantity=3)

    with pytest.raises(CheckoutError, match="Buff Tee"):
        checkout(customer)

    assert not Order.objects.exists()
    hoodie.product.refresh_from_db()
    tee.product.refresh_from_db()
    assert hoodie.product.stock == 5  # the earlier line's deduction was rolled back
    assert tee.product.stock == 1
    assert sorted(customer.cart_items.values_list("quantity", flat=True)) == [2, 3]


@pytest.mark.django_db
def test_checkout_deducts_stock_snapshots_lines_totals_and_empties_the_cart(customer):
    hoodie = CartItemFactory(
        user=customer,
        product__name="Buff Hoodie",
        product__price=Decimal("54.99"),
        product__stock=10,
        quantity=2,
    )
    last = CartItemFactory(
        user=customer,
        product__name="Buff Cap",
        product__price=Decimal("24.00"),
        product__stock=1,
        quantity=1,
    )

    order = checkout(customer)

    assert isinstance(order, Order)
    assert order.customer == customer
    assert order.status == Order.Status.PLACED
    assert order.total == Decimal("133.98")
    assert len(order.passcode) == 8
    assert [(i.product, i.product_name, i.unit_price, i.quantity) for i in order.items.all()] == [
        (hoodie.product, "Buff Hoodie", Decimal("54.99"), 2),
        (last.product, "Buff Cap", Decimal("24.00"), 1),
    ]
    hoodie.product.refresh_from_db()
    last.product.refresh_from_db()
    assert hoodie.product.stock == 8
    assert last.product.stock == 0  # buying exactly the last unit succeeds
    assert not customer.cart_items.exists()


@pytest.mark.django_db
def test_archived_product_in_the_cart_rejects_the_whole_order(customer):
    fine = CartItemFactory(user=customer, product__stock=5, quantity=1)
    CartItemFactory(user=customer, product__name="Old Mug", product__is_active=False)

    with pytest.raises(CheckoutError, match="Old Mug is no longer sold"):
        checkout(customer)

    assert not Order.objects.exists()
    fine.product.refresh_from_db()
    assert fine.product.stock == 5
    assert customer.cart_items.count() == 2


@pytest.mark.django_db
def test_empty_cart_cannot_be_checked_out(customer):
    with pytest.raises(CheckoutError, match="empty"):
        checkout(customer)
    assert not Order.objects.exists()


@pytest.mark.django_db
def test_two_customers_buying_the_last_unit_never_both_succeed(customer):
    first = CartItemFactory(user=customer, product__name="Buff Cap", product__stock=1)
    second = CartItemFactory(product=first.product)  # another customer, same last unit

    checkout(customer)
    with pytest.raises(CheckoutError, match="Only 0 of Buff Cap left"):
        checkout(second.user)

    first.product.refresh_from_db()
    assert first.product.stock == 0
    assert Order.objects.count() == 1


@pytest.mark.django_db
def test_snapshots_keep_purchase_name_and_price_after_the_product_changes(customer):
    line = CartItemFactory(user=customer, product__name="Buff Tee", product__price=Decimal("19.99"))
    order = checkout(customer)

    line.product.name = "Buff Tee (2027)"
    line.product.price = Decimal("29.99")
    line.product.save()

    item = order.items.get()
    assert (item.product_name, item.unit_price) == ("Buff Tee", Decimal("19.99"))


@pytest.mark.django_db
def test_order_number_is_bs_plus_zero_padded_id():
    order = OrderFactory()
    assert order.number == f"BS-{order.pk:04d}"
    assert OrderFactory.build(pk=42).number == "BS-0042"
