from django.views.generic import TemplateView

from .mixins import StaffRequiredMixin


class DashboardHomeView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"


class PickupVerifyView(StaffRequiredMixin, TemplateView):
    """Pickup verification. Placeholder until Phase 8; the QR code already links here."""

    template_name = "dashboard/pickup.html"
