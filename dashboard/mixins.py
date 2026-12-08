from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django_htmx.http import HttpResponseClientRedirect


class StaffRequiredMixin(UserPassesTestMixin):
    """Allow staff only.

    Anonymous users are redirected to login; logged-in non-staff get 403.
    (UserPassesTestMixin redirects anonymous users and raises PermissionDenied
    for authenticated ones.)
    """

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_staff

    def handle_no_permission(self):
        request = self.request
        if request.htmx and not request.user.is_authenticated:
            # An HTMX request (e.g. the reminder bar's poll after the session expired)
            # would follow a plain redirect and swap the login page into part of the
            # page. Send the whole browser to login instead, then back to the page.
            next_url = request.htmx.current_url_abs_path or request.get_full_path()
            login = redirect_to_login(next_url, self.get_login_url())
            return HttpResponseClientRedirect(login.url)
        return super().handle_no_permission()
