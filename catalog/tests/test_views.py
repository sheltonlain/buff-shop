import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from catalog.factories import CategoryFactory, ProductFactory

CATALOG_URL = reverse("catalog:product_list")


@pytest.mark.django_db
def test_anonymous_visitor_can_browse_and_open_product_detail(client):
    product = ProductFactory(name="Buff Classic Hoodie", description="Warm fleece.", stock=12)

    listing = client.get(CATALOG_URL)
    assert listing.status_code == 200
    assert list(listing.context["products"]) == [product]

    detail = client.get(product.get_absolute_url())
    assert detail.status_code == 200
    content = detail.content.decode()
    for expected in ["Buff Classic Hoodie", "Warm fleece.", "$19.99", product.category.name]:
        assert expected in content
    assert "In stock" in content


@pytest.mark.django_db
def test_archived_products_are_hidden_from_listing_search_and_detail(client):
    ProductFactory(name="Visible Mug")
    archived = ProductFactory(name="Retired Mug", is_active=False)

    names = [p.name for p in client.get(CATALOG_URL).context["products"]]
    assert names == ["Visible Mug"]
    names = [p.name for p in client.get(CATALOG_URL, {"q": "mug"}).context["products"]]
    assert names == ["Visible Mug"]
    assert client.get(archived.get_absolute_url()).status_code == 404


@pytest.mark.django_db
def test_catalog_page_combines_keyword_and_category_filter(client):
    apparel = CategoryFactory(name="Buff Apparel")
    textbooks = CategoryFactory(name="Textbooks")
    ProductFactory(name="Buff Hoodie", category=apparel)
    ProductFactory(name="Hoodie History", category=textbooks)
    ProductFactory(name="Buff Tee", category=apparel)

    def names(params):
        return sorted(p.name for p in client.get(CATALOG_URL, params).context["products"])

    assert names({"category": apparel.pk}) == ["Buff Hoodie", "Buff Tee"]
    assert names({"q": "HOODIE"}) == ["Buff Hoodie", "Hoodie History"]
    assert names({"q": "hoodie", "category": apparel.pk}) == ["Buff Hoodie"]
    # Unknown or malformed categories are ignored rather than erroring.
    assert len(names({"category": "999"})) == 3
    assert len(names({"category": "abc"})) == 3


@pytest.mark.django_db
def test_out_of_stock_product_stays_visible_with_disabled_add_button(client):
    sold_out = ProductFactory(name="Buff Cap", stock=0)
    content = client.get(sold_out.get_absolute_url()).content.decode()
    assert "Out of stock" in content
    assert "disabled" in content

    in_stock = ProductFactory(name="Buff Tee", stock=2)
    content = client.get(in_stock.get_absolute_url()).content.decode()
    assert "Only 2 left!" in content
    assert "disabled" not in content

    assert "Buff Cap" in client.get(CATALOG_URL).content.decode()


@pytest.mark.django_db
def test_product_shows_photo_when_present_and_placeholder_otherwise(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    without_photo = ProductFactory(name="Plain Tee")
    with_photo = ProductFactory(
        name="Photo Tee",
        image=SimpleUploadedFile("tee.gif", b"GIF89a", content_type="image/gif"),
    )

    content = client.get(without_photo.get_absolute_url()).content.decode()
    assert "No photo for Plain Tee" in content
    assert "img/product-placeholder.png" in content

    content = client.get(with_photo.get_absolute_url()).content.decode()
    assert with_photo.image.url in content
    assert "No photo" not in content
    assert "product-placeholder" not in content


@pytest.mark.django_db
def test_category_chips_mark_the_selected_one_and_keep_the_search(client):
    books = CategoryFactory(name="Books")
    CategoryFactory(name="Apparel")

    content = client.get(CATALOG_URL, {"q": "buff tee", "category": books.pk}).content.decode()

    assert f'href="{CATALOG_URL}?q=buff%20tee&amp;category={books.pk}#filters"' in content
    assert f'href="{CATALOG_URL}?q=buff%20tee#filters"' in content  # All keeps the search
    assert 'aria-current="page">Books<' in content
    assert f'name="category" value="{books.pk}"' in content  # searching stays in the category


@pytest.mark.django_db
def test_all_chip_is_current_without_a_category(client):
    CategoryFactory(name="Books")
    content = client.get(CATALOG_URL).content.decode()
    assert 'aria-current="page">All<' in content
    assert 'name="category"' not in content


@pytest.mark.django_db
def test_empty_search_offers_to_clear_the_filters(client):
    content = client.get(CATALOG_URL, {"q": "zzz"}).content.decode()
    assert "No products found." in content
    assert f'href="{CATALOG_URL}#filters" class="btn btn-primary mt-5">Clear filters<' in content


@pytest.mark.django_db
def test_footer_shows_the_pickup_location_and_hours_from_settings(client, settings):
    settings.STORE_LOCATION = "Room 101, Student Center"
    settings.STORE_HOURS = ["Mon–Thu 9 AM – 5 PM", "Fri closed"]

    content = client.get(CATALOG_URL).content.decode()

    assert "Room 101, Student Center" in content
    assert "<li>Mon–Thu 9 AM – 5 PM</li><li>Fri closed</li>" in content
