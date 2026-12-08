"""Template helpers for dashboard pages."""

from datetime import timedelta

from django.utils import timezone

from dashboard.templatetags.dashboard_tags import recent_time


def test_recent_time_is_relative_within_a_day_and_a_date_after():
    now = timezone.now()
    assert recent_time(now - timedelta(minutes=12)) == "12\xa0minutes ago"

    older = now - timedelta(days=3)
    assert recent_time(older) == older.strftime("%b ") + str(older.day) + older.strftime(", %Y")
