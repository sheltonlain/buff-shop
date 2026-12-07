import pytest
from django.urls import reverse

from accounts.factories import StaffFactory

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
