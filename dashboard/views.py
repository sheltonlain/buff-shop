from django.views.generic import TemplateView

from .mixins import StaffRequiredMixin


class DashboardHomeView(StaffRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"
