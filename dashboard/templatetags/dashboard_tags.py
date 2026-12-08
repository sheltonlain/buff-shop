from datetime import timedelta

from django import template
from django.contrib.humanize.templatetags.humanize import naturaltime
from django.template.defaultfilters import date as format_date
from django.utils import timezone

from dashboard import analytics

register = template.Library()


@register.simple_tag
def reminder_counts():
    """Outstanding-work counts, worked out once per page for the nav badges and reminder bar."""
    return analytics.reminder_counts()


@register.filter
def recent_time(value):
    """ "12 minutes ago" within the last day, else a short date such as "Mar 4, 2026"."""
    if timezone.now() - value < timedelta(days=1):
        return naturaltime(value)
    return format_date(value, "M j, Y")
