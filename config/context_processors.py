from django.conf import settings


def store(request):
    """Expose the pickup location and opening hours to every template (for the footer)."""
    return {"store_location": settings.STORE_LOCATION, "store_hours": settings.STORE_HOURS}
