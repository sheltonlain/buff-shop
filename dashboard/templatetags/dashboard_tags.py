from django import template

from dashboard import analytics

register = template.Library()


@register.inclusion_tag("dashboard/partials/reminder_bar.html")
def reminder_bar():
    """The reminder bar with current counts, so it is filled in before its first poll."""
    return analytics.reminder_counts()
