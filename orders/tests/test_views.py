from decimal import Decimal

import pytest
from django.urls import reverse

from cart.factories import CartItemFactory
from orders.factories import OrderFactory, OrderItemFactory
from orders.models import Order

CHECKOUT_URL = reverse("orders:checkout")


@pytest.fixture
def shopper(client, customer):
    client.force_login(customer)
    return client


@pytest.mark.django_db
def test_anonymous_checkout_and_confirmation_redirect_to_login(client):
    order = OrderFactory()
    for response in [client.post(CHECKOUT_URL), client.get(order.get_confirmation_url())]:
        assert response.status_code == 302
        assert response.url.startswith(reverse("accounts:login"))
    assert Order.objects.count() == 1


@pytest.mark.django_db
def test_get_checkout_goes_back_to_cart_without_ordering(shopper, customer):
    CartItemFactory(user=customer)
    response = shopper.get(CHECKOUT_URL)
    assert response.url == reverse("cart:cart")
    assert not Order.objects.exists()


@pytest.mark.django_db
def test_cart_page_offers_place_order(shopper, customer):
    CartItemFactory(user=customer)
    content = shopper.get(reverse("cart:cart")).content.decode()
    assert f'action="{CHECKOUT_URL}"' in content


@pytest.mark.django_db
def test_cart_with_a_problem_line_disables_place_order(shopper, customer):
    CartItemFactory(user=customer, product__stock=0)
    content = shopper.get(reverse("cart:cart")).content.decode()
    assert f'action="{CHECKOUT_URL}"' not in content
    assert "Fix the items marked above" in content


@pytest.mark.django_db
def test_checkout_redirects_to_confirmation_showing_number_items_total_and_passcode(
    shopper, customer
):
    CartItemFactory(
        user=customer,
        product__name="Buff Hoodie",
        product__price=Decimal("54.99"),
        quantity=2,
    )

    response = shopper.post(CHECKOUT_URL, follow=True)

    order = Order.objects.get()
    assert response.redirect_chain == [(order.get_confirmation_url(), 302)]
    content = response.content.decode()
    for expected in [order.number, "Buff Hoodie", "$54.99", "$109.98", order.passcode_display]:
        assert expected in content
    assert 'class="badge badge-secondary badge-sm cart-count">0<' in content  # cart emptied


@pytest.mark.django_db
def test_failed_checkout_returns_to_cart_naming_the_item(shopper, customer):
    CartItemFactory(user=customer, product__name="Buff Tee", product__stock=1, quantity=2)

    response = shopper.post(CHECKOUT_URL, follow=True)

    assert response.redirect_chain == [(reverse("cart:cart"), 302)]
    assert "Only 1 of Buff Tee left" in response.content.decode()
    assert not Order.objects.exists()
    assert customer.cart_items.get().quantity == 2


@pytest.mark.django_db
def test_customers_cannot_open_someone_elses_confirmation(shopper):
    other = OrderItemFactory(product_name="Secret Item").order
    assert shopper.get(other.get_confirmation_url()).status_code == 404
