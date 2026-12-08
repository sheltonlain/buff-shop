import pytest
from django.urls import reverse

from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Category


@pytest.mark.django_db
def test_only_empty_categories_can_be_deleted(client, staff):
    empty = CategoryFactory(name="Snacks")
    # An archived product still belongs to its category, so it blocks deletion too.
    in_use = ProductFactory(category__name="Textbooks", is_active=False).category
    client.force_login(staff)

    response = client.post(reverse("dashboard:category_delete", args=[empty.pk]))
    assert response.status_code == 302
    assert not Category.objects.filter(pk=empty.pk).exists()

    response = client.post(reverse("dashboard:category_delete", args=[in_use.pk]), follow=True)
    assert response.status_code == 200
    assert Category.objects.filter(pk=in_use.pk).exists()
    assert "Textbooks still has products" in response.content.decode()


@pytest.mark.django_db
def test_staff_can_create_and_rename_categories(client, staff):
    client.force_login(staff)

    response = client.post(reverse("dashboard:category_create"), {"name": "  Snacks  "})
    assert response.status_code == 302
    category = Category.objects.get(name="Snacks")

    response = client.post(
        reverse("dashboard:category_edit", args=[category.pk]), {"name": "Snacks & Drinks"}
    )
    assert response.status_code == 302
    category.refresh_from_db()
    assert category.name == "Snacks & Drinks"


@pytest.mark.django_db
def test_category_names_must_be_unique_ignoring_case(client, staff):
    CategoryFactory(name="Textbooks")
    devices = CategoryFactory(name="Devices")
    client.force_login(staff)

    response = client.post(reverse("dashboard:category_create"), {"name": "textbooks"})
    assert response.status_code == 200
    assert "name" in response.context["form"].errors

    # Renaming to its own name (different case) is fine; taking another's is not.
    edit_url = reverse("dashboard:category_edit", args=[devices.pk])
    assert client.post(edit_url, {"name": "DEVICES"}).status_code == 302
    assert client.post(edit_url, {"name": "TEXTBOOKS"}).status_code == 200
    assert Category.objects.count() == 2


@pytest.mark.django_db
def test_category_list_shows_product_counts_and_offers_delete_only_when_empty(client, staff):
    empty = CategoryFactory(name="Snacks")
    used = ProductFactory(category__name="Devices").category
    client.force_login(staff)

    response = client.get(reverse("dashboard:category_list"))

    counts = {c.name: c.product_count for c in response.context["categories"]}
    assert counts == {"Devices": 1, "Snacks": 0}
    content = response.content.decode()
    assert reverse("dashboard:category_delete", args=[empty.pk]) in content
    assert reverse("dashboard:category_delete", args=[used.pk]) not in content
