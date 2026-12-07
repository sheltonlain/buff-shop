# Buff Shop

Campus bookstore ordering site. Customers reserve online and pay in person at pickup. Full spec: `prd/buff-shop.md`. Phased plan: `plans/buff-shop.md`.

## Stack
Python, Django, SQLite, uv, Tailwind + DaisyUI (django-tailwind-cli), HTMX (django-htmx), Ruff, pytest + pytest-django + factory_boy.

## Architecture
- Multi-page, server-rendered Django. Not an SPA. HTMX only for cart line updates and the admin reminder bar.
- Apps: `accounts`, `catalog`, `cart`, `orders`, `dashboard`.
- Business rules (checkout, cancel/restock, status transitions, passcodes, search, analytics) live in a service/model layer, not views, and are unit tested.
- Custom staff dashboard at `/admin/`. Django's built-in admin lives at `/django-admin/` (dev tool only).

## Key rules
- **Auth:** Admin = `is_staff` only (no Groups or role fields). Dashboard: anonymous → login, non-staff → 403. Catalog is public; cart, checkout, and orders require login. `is_active=False` cannot log in.
- **Stock:** Never reserved by the cart. Deducted only at checkout, in one transaction with conditional updates. Any shortfall or archived product rolls back the whole order. Stock never goes negative.
- **Low stock:** One threshold, `< 5`, shared by customer badges and admin alerts.
- **Order snapshots:** OrderItem stores name and unit price at purchase. Receipts and analytics use snapshots.
- **Statuses:** Placed → Preparing → Ready for Pick Up → Picked Up, forward only. Staff can cancel any non-final order, which restores stock atomically. Picked Up is set only via passcode/QR verification. Validate every transition on the server.
- **Passcode:** 8 chars, `secrets`, no `0 O 1 I L`, unique, shown as `XXXX-XXXX`. Matching ignores case, dashes, and whitespace. QR encodes the admin pickup URL with `?code=`.
- **Products:** Archive with `is_active` instead of deleting. Hard delete only if never ordered (`PROTECT`). Categories with products cannot be deleted.
- **Config:** `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` from `.env`; keep `.env.example` updated.
- **Seed:** One rerunnable seed command, built on the same factory_boy factories as the tests.

## Out of scope
Online payment, guest checkout, customer cancellation, email, WebSockets, in-page camera scanner, multiple admin roles, deployment, browser-automation tests, taxes/discounts. AI chatbot is a possible final phase only.

## Conventions
- Run Ruff and pytest before calling work done.
- Only append to `PROMPTS.md` when explicitly asked; follow that file's rules.
