from .services import cart_count


def cart(request):
    """Expose the number of units in the user's cart to every template (for the navbar)."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"cart_count": cart_count(user)}
