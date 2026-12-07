"""Pickup passcodes: random, hard to guess, and free of look-alike characters."""

import secrets

PASSCODE_LENGTH = 8
# Uppercase letters and digits without the look-alikes 0, O, 1, I, and L.
PASSCODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def generate_passcode():
    """A random passcode drawn with `secrets` from the look-alike-free alphabet."""
    return "".join(secrets.choice(PASSCODE_ALPHABET) for _ in range(PASSCODE_LENGTH))


def new_unique_passcode():
    """A passcode no existing order uses. The database's unique constraint is the backstop."""
    from .models import Order

    while True:
        code = generate_passcode()
        if not Order.objects.filter(passcode=code).exists():
            return code


def format_passcode(code):
    """Show a stored passcode as XXXX-XXXX."""
    half = PASSCODE_LENGTH // 2
    return f"{code[:half]}-{code[half:]}"


def normalize_passcode(text):
    """Turn typed or scanned input into stored form: uppercase, no dashes or whitespace."""
    return "".join(ch for ch in (text or "").upper() if ch != "-" and not ch.isspace())
