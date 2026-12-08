# Buff Shop

Campus bookstore ordering site. Customers reserve online and pay in person at pickup. Full spec: `prd/buff-shop.md`. Phased plan: `plans/buff-shop.md`.

## Stack
Python, Django, SQLite, uv, Tailwind + DaisyUI (django-tailwind-cli), HTMX (django-htmx), Ruff, pytest + pytest-django + factory_boy.

## Commands
- Run: `uv run python manage.py tailwind runserver` (builds CSS and serves)
- Demo data: `uv run python manage.py seed` (rerunnable)
- Checks: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`

## Architecture
- Multi-page, server-rendered Django. Not an SPA. HTMX only for cart line updates (the cart page and the catalog's Add to cart / − qty + control) and the admin reminder bar.
- Apps: `accounts`, `catalog`, `cart`, `orders`, `dashboard`.
- Business rules (checkout, cancel/restock, status transitions, passcodes, search, analytics) live in a service/model layer, not views, and are unit tested.
- Custom staff dashboard at `/admin/`. Django's built-in admin lives at `/django-admin/` (dev tool only). Every dashboard view must use `StaffRequiredMixin` (`dashboard/mixins.py`).

## Key rules
- **Auth:** Admin = `is_staff` only (no Groups or role fields). Dashboard: anonymous → login, non-staff → 403. Catalog is public; cart, checkout, and orders require login. `is_active=False` cannot log in.
- **Stock:** Never reserved by the cart. Deducted only at checkout, in one transaction with conditional updates. Any shortfall or archived product rolls back the whole order. Stock never goes negative.
- **Routes:** The catalog at `/` is `catalog:product_list`; there is no `home` route. Login, logout, and register redirect there.
- **Low stock:** One threshold, `< 5`, shared by customer badges and admin alerts. Use `catalog.models.LOW_STOCK_THRESHOLD` and `Product.availability`, never a hard-coded 5.
- **Order snapshots:** OrderItem stores name and unit price at purchase. Receipts and analytics use snapshots.
- **Statuses:** Placed → Preparing → Ready for Pick Up → Picked Up, forward only. Staff can cancel any non-final order, which restores stock atomically. Picked Up is set only via passcode/QR verification. Validate every transition on the server.
- **Passcode:** 8 chars, `secrets`, no `0 O 1 I L`, unique, shown as `XXXX-XXXX`. Matching ignores case, dashes, and whitespace. QR encodes the admin pickup URL with `?code=`.
- **Pickup:** `orders/services.py` holds `find_order_by_passcode`, `confirm_pickup` (the only way to reach Picked Up), and `pickup_refusal`; reuse them (e.g. a future chatbot). The order-detail "Verify pickup" button deliberately does not pre-fill the code, so staff always check the customer's code.
- **Users:** `accounts/services.py` `toggle_user_active(user, by=...)` is the only way to enable/disable accounts; it refuses self-toggling so staff can't lock themselves out. Dashboard toggles redirect back to the row's `#user-<pk>` anchor, so list rows render each record once (no duplicate phone/desktop markup).
- **Back links:** Dashboard pages opened with `?next=` return there via `safe_next` (POST or GET, same-site only; see `ReturnToNextMixin`). Messages tagged with a page's `inline_message_tag` render in place instead of the top banner (the overview's low-stock card).
- **Customer order pages** use `CustomerOrderMixin` (`orders/views.py`): owner-only (others get 404) and it supplies `qr_svg`. The QR URL is built from the request host, so LAN demos need the LAN IP in `ALLOWED_HOSTS`.
- **Products:** Archive with `is_active` instead of deleting. Hard delete only if never ordered (`PROTECT`). Categories with products cannot be deleted.
- **Config:** `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` from `.env`; keep `.env.example` updated.
- **Seed:** One rerunnable command, `dashboard/management/commands/seed.py`, built on the same factory_boy factories as the tests. Each phase extends it. It matches demo products by name, and a rerun archives every other active product (renamed demo items, staff-added items). `seed --showcase` layers a larger video-demo set (`_showcase_data.py`) on the PRD set; plain `seed` must stay exactly the PRD set and removes showcase records.
- **Theme:** DaisyUI theme colours live in `styles/source.css`. Any colour the theme omits (e.g. `error`) silently renders unstyled.

## Out of scope
Online payment, guest checkout, customer cancellation, email, WebSockets, in-page camera scanner, multiple admin roles, deployment, browser-automation tests, taxes/discounts. AI chatbot is a possible final phase only.

## Conventions
- Run Ruff and pytest before calling work done.
- Only append to `PROMPTS.md` when explicitly asked; follow that file's rules.
