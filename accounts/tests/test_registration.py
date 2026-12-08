import re

import pytest
from django.urls import reverse

from accounts.models import User

REGISTER_URL = reverse("accounts:register")


def registration_data(**overrides):
    data = {
        "username": "newstudent",
        "email": "newstudent@example.com",
        "first_name": "New",
        "last_name": "Student",
        "password1": "Thundering-Herd-42",
        "password2": "Thundering-Herd-42",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
def test_registration_rejects_taken_email_and_logs_in_new_user(client, customer):
    # An email already in use is refused, whatever its letter case.
    taken = customer.email.upper()
    response = client.post(REGISTER_URL, registration_data(email=taken))
    assert response.status_code == 200
    assert "email" in response.context["form"].errors
    assert not User.objects.filter(username="newstudent").exists()

    # A valid registration creates the account and logs the new user in.
    response = client.post(REGISTER_URL, registration_data(), follow=True)
    new_user = User.objects.get(username="newstudent")
    assert response.context["user"] == new_user
    assert response.context["user"].is_authenticated


@pytest.mark.django_db
def test_registration_rejects_mismatched_passwords(client):
    response = client.post(REGISTER_URL, registration_data(password2="Different-Herd-42"))
    assert "password2" in response.context["form"].errors
    assert not User.objects.filter(username="newstudent").exists()


@pytest.mark.django_db
@pytest.mark.parametrize("weak", ["short1", "password123", "12345678901"])
def test_registration_rejects_weak_passwords(client, weak):
    response = client.post(REGISTER_URL, registration_data(password1=weak, password2=weak))
    assert "password2" in response.context["form"].errors
    assert not User.objects.filter(username="newstudent").exists()


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["email", "first_name", "last_name"])
def test_registration_requires_email_and_names(client, field):
    response = client.post(REGISTER_URL, registration_data(**{field: ""}))
    assert field in response.context["form"].errors
    assert not User.objects.filter(username="newstudent").exists()


@pytest.mark.django_db
def test_registration_page_renders(client):
    response = client.get(REGISTER_URL)
    assert response.status_code == 200
    assert b"Create your account" in response.content


@pytest.mark.django_db
def test_failed_registration_shows_error_summary_and_field_error(client, customer):
    response = client.post(REGISTER_URL, registration_data(email=customer.email))
    html = response.content.decode()
    assert "Please fix the highlighted fields below." in html
    assert "An account with this email already exists." in html
    assert "Password rules:" in html


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["accounts:login", "accounts:register"])
def test_login_and_register_show_the_branded_panel_beside_the_form(client, name):
    content = client.get(reverse(name)).content.decode()
    assert "Reserve online, pay at pickup." in content
    assert (
        re.search(r"<h[1-6]", content).group() == "<h1"
    )  # the panel adds no heading before the form's
