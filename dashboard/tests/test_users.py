import pytest
from django.test import Client
from django.urls import reverse

from accounts.factories import DEFAULT_PASSWORD, UserFactory


def toggle_url(user):
    return reverse("dashboard:user_toggle_active", args=[user.pk])


def can_log_in(user):
    """Log in through the real login form in a fresh browser session."""
    return Client().login(username=user.username, password=DEFAULT_PASSWORD)


@pytest.mark.django_db
def test_toggling_a_user_disables_then_re_enables_their_login(client, staff, customer):
    client.force_login(staff)

    response = client.post(toggle_url(customer))
    assert response.status_code == 302
    customer.refresh_from_db()
    assert not customer.is_active
    assert not can_log_in(customer)

    client.post(toggle_url(customer))
    customer.refresh_from_db()
    assert customer.is_active
    assert can_log_in(customer)


@pytest.mark.django_db
def test_staff_cannot_disable_their_own_account(client, staff):
    client.force_login(staff)

    response = client.post(toggle_url(staff), follow=True)

    staff.refresh_from_db()
    assert staff.is_active
    assert "You can't disable your own account." in response.content.decode()


@pytest.mark.django_db
def test_user_pages_and_toggle_are_staff_only_and_toggle_is_post_only(client, staff, customer):
    target = UserFactory()
    list_url = reverse("dashboard:user_list")

    # Anonymous visitors are sent to log in.
    for response in (client.get(list_url), client.post(toggle_url(target))):
        assert response.status_code == 302
        assert response.url.startswith(reverse("accounts:login"))

    # Customers are refused, and the target account is untouched.
    client.force_login(customer)
    assert client.get(list_url).status_code == 403
    assert client.post(toggle_url(target)).status_code == 403
    target.refresh_from_db()
    assert target.is_active

    # Staff can open the list, but the toggle refuses GET.
    client.force_login(staff)
    assert client.get(list_url).status_code == 200
    assert client.get(toggle_url(target)).status_code == 405
    target.refresh_from_db()
    assert target.is_active


@pytest.mark.django_db
def test_user_list_shows_every_account_and_no_toggle_for_yourself(client, staff, customer):
    disabled = UserFactory(is_active=False, first_name="Dana", last_name="Doe")
    client.force_login(staff)

    response = client.get(reverse("dashboard:user_list"))

    assert set(response.context["users"]) == {staff, customer, disabled}
    content = response.content.decode()
    for account in (staff, customer, disabled):
        assert account.username in content
        assert account.email in content
    assert "Dana Doe" in content
    assert "Disabled" in content and "Staff" in content
    assert toggle_url(customer) in content
    assert toggle_url(disabled) in content
    assert toggle_url(staff) not in content


@pytest.mark.django_db
def test_toggling_returns_to_the_toggled_row(client, staff, customer):
    client.force_login(staff)

    response = client.post(toggle_url(customer))

    anchor = f"user-{customer.pk}"
    assert response.url == f"{reverse('dashboard:user_list')}#{anchor}"
    # The anchor must exist exactly once, or the browser may jump to a hidden copy.
    page = client.get(reverse("dashboard:user_list")).content.decode()
    assert page.count(f'id="{anchor}"') == 1
