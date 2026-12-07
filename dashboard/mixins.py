from django.contrib.auth.mixins import UserPassesTestMixin


class StaffRequiredMixin(UserPassesTestMixin):
    """Allow staff only.

    Anonymous users are redirected to login; logged-in non-staff get 403.
    (UserPassesTestMixin redirects anonymous users and raises PermissionDenied
    for authenticated ones.)
    """

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_staff
