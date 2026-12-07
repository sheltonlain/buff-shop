import factory

from accounts.factories import UserFactory
from catalog.factories import ProductFactory

from .models import CartItem


class CartItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CartItem

    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = 1
