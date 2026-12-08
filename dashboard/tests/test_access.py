import pytest
from django.urls import reverse

from accounts.factories import StaffFactory
from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Category
from orders.factories import OrderFactory
from orders.models import Order

DASHBOARD_URL = reverse("dashboard:home")


@pytest.mark.django_db
def test_only_staff_can_open_the_dashboard(client, customer, staff):
    # Anonymous visitors are sent to the login page, then back here.
    response = client.get(DASHBOARD_URL)
    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={DASHBOARD_URL}"

    # Logged-in customers are refused.
    client.force_login(customer)
    assert client.get(DASHBOARD_URL).status_code == 403

    # Staff get the page.
    client.force_login(staff)
    assert client.get(DASHBOARD_URL).status_code == 200


@pytest.mark.django_db
def test_disabled_staff_cannot_open_the_dashboard(client):
    disabled = StaffFactory(is_active=False)
    client.force_login(disabled)
    response = client.get(DASHBOARD_URL)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_dashboard_link_shown_only_to_staff(client, customer, staff):
    client.force_login(customer)
    assert DASHBOARD_URL.encode() not in client.get(reverse("catalog:product_list")).content

    client.force_login(staff)
    assert DASHBOARD_URL.encode() in client.get(reverse("catalog:product_list")).content


@pytest.mark.django_db
def test_django_admin_lives_only_at_django_admin(client):
    superuser = StaffFactory(is_superuser=True)
    client.force_login(superuser)
    assert client.get("/django-admin/").status_code == 200
    # /admin/ is the custom dashboard, not Django's admin.
    assert client.get("/admin/login/").status_code == 404
    assert client.get("/admin/accounts/user/").status_code == 404


@pytest.mark.django_db
def test_pickup_page_is_staff_only_even_from_a_customers_own_qr(client, customer, staff):
    url = f"{reverse('dashboard:pickup')}?code=K7P3QX9M"
    response = client.get(url)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))

    client.force_login(customer)
    assert client.get(url).status_code == 403

    client.force_login(staff)
    response = client.get(url)
    assert response.status_code == 200
    assert "K7P3QX9M" in response.content.decode()


def staff_page_urls(product, category):
    return [
        reverse("dashboard:product_list"),
        reverse("dashboard:product_create"),
        reverse("dashboard:product_edit", args=[product.pk]),
        reverse("dashboard:category_list"),
        reverse("dashboard:category_create"),
        reverse("dashboard:category_edit", args=[category.pk]),
    ]


def staff_action_urls(product, category):
    return [
        reverse("dashboard:product_archive", args=[product.pk]),
        reverse("dashboard:product_restore", args=[product.pk]),
        reverse("dashboard:product_delete", args=[product.pk]),
        reverse("dashboard:category_delete", args=[category.pk]),
    ]


@pytest.mark.django_db
def test_product_and_category_pages_are_staff_only(client, customer, staff):
    product = ProductFactory()
    urls = staff_page_urls(product, product.category)

    for url in urls:
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.url.startswith(reverse("accounts:login")), url

    client.force_login(customer)
    for url in urls:
        assert client.get(url).status_code == 403, url
        assert client.post(url, {"name": "Hacked"}).status_code == 403, url

    client.force_login(staff)
    for url in urls:
        assert client.get(url).status_code == 200, url


@pytest.mark.django_db
def test_product_and_category_actions_are_staff_only_and_post_only(client, customer, staff):
    product = ProductFactory()
    category = CategoryFactory()
    urls = staff_action_urls(product, category)

    for url in urls:
        assert client.post(url).status_code == 302, url

    client.force_login(customer)
    for url in urls:
        assert client.post(url).status_code == 403, url
    product.refresh_from_db()
    assert product.is_active
    assert Category.objects.filter(pk=category.pk).exists()

    client.force_login(staff)
    for url in urls:
        assert client.get(url).status_code == 405, url


@pytest.mark.django_db
def test_dashboard_navigation_links_every_section(client, staff):
    client.force_login(staff)
    content = client.get(DASHBOARD_URL).content.decode()
    names = [
        "dashboard:product_list",
        "dashboard:category_list",
        "dashboard:order_list",
        "dashboard:pickup",
        "dashboard:user_list",
    ]
    for name in names:
        assert reverse(name) in content


@pytest.mark.django_db
def test_order_pages_and_actions_are_staff_only(client, staff):
    order = OrderFactory(status=Order.Status.PLACED)
    pages = [
        reverse("dashboard:order_list"),
        reverse("dashboard:order_detail", args=[order.pk]),
    ]
    actions = [
        reverse("dashboard:order_advance", args=[order.pk]),
        reverse("dashboard:order_cancel", args=[order.pk]),
    ]

    for url in pages + actions:
        response = client.post(url) if url in actions else client.get(url)
        assert response.status_code == 302, url
        assert response.url.startswith(reverse("accounts:login")), url

    # Even the order's own customer is refused.
    client.force_login(order.customer)
    for url in pages:
        assert client.get(url).status_code == 403, url
    for url in actions:
        assert client.post(url).status_code == 403, url
    order.refresh_from_db()
    assert order.status == Order.Status.PLACED

    client.force_login(staff)
    for url in pages:
        assert client.get(url).status_code == 200, url
    for url in actions:
        assert client.get(url).status_code == 405, url
