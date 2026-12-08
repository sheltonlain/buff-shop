import pytest
from django.urls import reverse

from accounts.factories import DEFAULT_PASSWORD
from orders.factories import OrderFactory

ACCOUNT_URL = reverse("accounts:account")
PASSWORD_URL = reverse("accounts:password_change")
NEW_PASSWORD = "a-much-better-passphrase-42"


@pytest.mark.django_db
@pytest.mark.parametrize("url", [ACCOUNT_URL, PASSWORD_URL])
def test_account_pages_require_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


@pytest.mark.django_db
def test_account_page_shows_the_users_details(client, customer):
    OrderFactory(customer=customer)
    client.force_login(customer)
    response = client.get(ACCOUNT_URL)
    content = response.content.decode()
    for value in (customer.username, customer.email, customer.get_full_name()):
        assert value in content
    assert "1 order" in content
    assert PASSWORD_URL in content


@pytest.mark.django_db
def test_navbar_links_to_the_account_page(client, customer):
    client.force_login(customer)
    response = client.get(reverse("catalog:product_list"))
    assert ACCOUNT_URL.encode() in response.content


@pytest.mark.django_db
def test_change_password_keeps_user_logged_in(client, customer):
    client.force_login(customer)
    response = client.post(
        PASSWORD_URL,
        {
            "old_password": DEFAULT_PASSWORD,
            "new_password1": NEW_PASSWORD,
            "new_password2": NEW_PASSWORD,
        },
        follow=True,
    )
    assert response.redirect_chain[-1][0] == ACCOUNT_URL
    assert response.context["user"].is_authenticated
    assert b"Your password was changed." in response.content
    customer.refresh_from_db()
    assert customer.check_password(NEW_PASSWORD)


@pytest.mark.django_db
def test_change_password_rejects_wrong_old_password(client, customer):
    client.force_login(customer)
    response = client.post(
        PASSWORD_URL,
        {
            "old_password": "not-my-password",
            "new_password1": NEW_PASSWORD,
            "new_password2": NEW_PASSWORD,
        },
    )
    assert response.status_code == 200
    assert response.context["form"].errors["old_password"]
    customer.refresh_from_db()
    assert customer.check_password(DEFAULT_PASSWORD)
