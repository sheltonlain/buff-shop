import pytest

from catalog.factories import CategoryFactory, ProductFactory
from catalog.services import search_products


@pytest.mark.django_db
def test_search_matches_name_or_description_ignoring_case_within_category_and_active_only():
    apparel = CategoryFactory(name="Buff Apparel")
    textbooks = CategoryFactory(name="Textbooks")
    hoodie = ProductFactory(name="Buff HOODIE", description="Warm.", category=apparel)
    tee = ProductFactory(name="Campus Tee", description="Pairs with a hoodie.", category=apparel)
    ProductFactory(name="Hoodie Care Guide", description="Book.", category=textbooks)
    ProductFactory(name="Old Hoodie", category=apparel, is_active=False)  # archived
    ProductFactory(name="Water Bottle", description="Steel.", category=apparel)

    assert set(search_products("hoodie", category=apparel)) == {hoodie, tee}
