import pytest
from django.urls import reverse

from accounts.factories import DEFAULT_PASSWORD, UserFactory

LOGIN_URL = reverse("accounts:login")
LOGOUT_URL = reverse("accounts:logout")


def log_in(client, username, password=DEFAULT_PASSWORD):
    return client.post(LOGIN_URL, {"username": username, "password": password}, follow=True)


@pytest.mark.django_db
def test_login_with_correct_credentials(client, customer):
    response = log_in(client, customer.username)
    assert response.context["user"] == customer
    assert response.redirect_chain[-1][0] == reverse("catalog:product_list")


@pytest.mark.django_db
def test_login_with_wrong_password_fails(client, customer):
    response = log_in(client, customer.username, "wrong-password")
    assert not response.context["user"].is_authenticated
    assert response.context["form"].non_field_errors()


@pytest.mark.django_db
def test_disabled_user_cannot_log_in(client):
    disabled = UserFactory(is_active=False)
    response = log_in(client, disabled.username)
    assert not response.context["user"].is_authenticated
    assert response.context["form"].non_field_errors()


@pytest.mark.django_db
def test_logout_ends_the_session(client, customer):
    client.force_login(customer)
    response = client.post(LOGOUT_URL, follow=True)
    assert not response.context["user"].is_authenticated


@pytest.mark.django_db
def test_navbar_shows_login_links_or_user_name(client, customer):
    response = client.get(reverse("catalog:product_list"))
    assert b"Log in" in response.content and b"Register" in response.content

    client.force_login(customer)
    response = client.get(reverse("catalog:product_list"))
    assert customer.first_name.encode() in response.content
    assert b"Log out" in response.content
