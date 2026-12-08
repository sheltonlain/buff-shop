"""Account business rules, kept out of views so they can be reused and unit tested."""


class AccountError(Exception):
    """An account change that the shop's rules refuse."""


def toggle_user_active(user, *, by):
    """Disable an active account or re-enable a disabled one, on behalf of `by`.

    Disabled accounts (`is_active=False`) are refused by Django's standard login.
    Staff cannot disable themselves, so nobody locks themselves out.
    """
    if user.pk == by.pk:
        raise AccountError("You can't disable your own account.")
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
