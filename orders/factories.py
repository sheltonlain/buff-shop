from decimal import Decimal

import factory

from accounts.factories import UserFactory
from catalog.factories import ProductFactory

from .models import Order, OrderItem
from .passcodes import new_unique_passcode


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    customer = factory.SubFactory(UserFactory)
    passcode = factory.LazyFunction(new_unique_passcode)
    total = Decimal("0.00")


class OrderItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = OrderItem

    order = factory.SubFactory(OrderFactory)
    product = factory.SubFactory(ProductFactory)
    product_name = factory.LazyAttribute(lambda item: item.product.name)
    unit_price = factory.LazyAttribute(lambda item: item.product.price)
    quantity = 1
