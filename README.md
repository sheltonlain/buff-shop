# Buff Shop

Online ordering for a campus bookstore. Students browse the catalog, keep a cart,
and reserve items online, then pay in person when they pick up. Each order gets a
random pickup passcode and a QR code. Staff manage products, categories, orders,
and accounts from a dashboard at `/admin/`, verify pickups by passcode or QR scan,
and see revenue, best-sellers, and low-stock alerts.

- Full spec: [`prd/buff-shop.md`](prd/buff-shop.md)
- Phased plan: [`plans/buff-shop.md`](plans/buff-shop.md)
- Rules for working on the code: [`CLAUDE.md`](CLAUDE.md)

Built with Django, SQLite, Tailwind CSS + DaisyUI (django-tailwind-cli), and HTMX.

## Setup

You need [uv](https://docs.astral.sh/uv/) installed. uv fetches Python 3.14 and
every package itself.

```bash
# 1. Install dependencies into .venv
uv sync

# 2. Create your .env from the example (.env is git-ignored)
cp .env.example .env            # Windows PowerShell: Copy-Item .env.example .env
#    Then set SECRET_KEY to any long random string.

# 3. Create the database and load the demo data
uv run python manage.py migrate
uv run python manage.py seed

# 4. Build the CSS and start the server
uv run python manage.py tailwind runserver
```

Open <http://127.0.0.1:8000/>. The first `tailwind runserver` downloads the
Tailwind CLI, so it takes a few seconds longer than later runs.

### `.env` settings

| Variable        | Meaning                                                   |
| --------------- | --------------------------------------------------------- |
| `SECRET_KEY`    | Django's secret key. Any long random string for local use. |
| `DEBUG`         | `True` for local development (also serves uploaded images). |
| `ALLOWED_HOSTS` | Comma-separated host names the site answers to.            |

## Demo data

There are two sizes of demo data. Both commands are safe to rerun: each run resets
the demo accounts, products, carts, and orders to a known state.

### The standard set (matches the PRD)

```bash
uv run python manage.py seed
```

- 1 admin and 2 customers
- 3 categories (Textbooks, Buff Apparel, Devices) with 7 active products, 2 of them
  below 5 in stock (one sold out), and 1 archived product
- 5 orders, one in each status. The command prints the passcode of the order that
  is Ready for Pick Up.
- Alice has items in her cart. Ben's cart is empty.

The manual test checklist below uses this set.

### The showcase set (for video demos)

```bash
uv run python manage.py seed --showcase
```

It builds the standard set, then adds:

- 6 more customers: chloe, diego, emma, farah, and grace, plus **henry, whose account
  is disabled** (his login is refused until staff re-enable him)
- 3 more categories (School Supplies, Dorm & Gifts, Lab & Studio), for 24 active
  products in 6 categories
- 26 more orders spread over the last 30 days. Best-sellers rank with no ties, a few
  orders are cancelled, 4 orders wait in Placed, and 2 are Ready for Pick Up (the
  command prints both passcodes).
- Wireless Earbuds with exactly 1 left: buy it and watch it become "Out of stock"
- Several never-ordered products (Highlighter Set, Fleece Blanket, Drafting &
  Drawing Kit, Power Bank), so the dashboard's Delete button appears

To go back to the standard set, run plain `seed` again. It removes the showcase
customers, orders, products, and categories. If an account you registered during a
demo ordered a showcase product, that product and its category are archived
instead of deleted, so the order's history stays intact.

### Demo logins

| Role     | Username                                | Password         |
| -------- | --------------------------------------- | ---------------- |
| Staff    | `admin`                                 | `BuffAdmin!2026` |
| Customer | `alice`, `ben`                          | `BuffShop!2026`  |
| Customer | `chloe`, `diego`, `emma`, `farah`, `grace` (showcase only) | `BuffShop!2026` |
| Disabled | `henry` (showcase only)                 | `BuffShop!2026`  |

The staff dashboard is at `/admin/`. Django's built-in admin is a developer tool at
`/django-admin/` (the demo admin can sign in there too).

## Scanning QR codes with a real phone or tablet

The QR code on an order encodes the dashboard's pickup URL, built from the address
you opened the site with. To scan it with another device on the same Wi-Fi:

1. Find your computer's LAN IP (Windows: `ipconfig`, macOS/Linux: `ip addr` or
   `ifconfig`), for example `192.168.1.20`.
2. Add it to `ALLOWED_HOSTS` in `.env`:
   `ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.20`
3. Serve on all interfaces:
   `uv run python manage.py tailwind runserver 0.0.0.0:8000`
4. Open the site at `http://192.168.1.20:8000` (not `localhost`), so the QR codes
   point back to that address.
5. Sign in as `admin` on the tablet, then scan a customer's QR code with its camera
   app. It opens the pickup page with the code filled in.

Your firewall may ask to allow Python on private networks. Allow it.

## Tests and linting

```bash
uv run pytest            # unit tests and the end-to-end journey test
uv run ruff check .      # lint
uv run ruff format .     # format
```

The end-to-end journey test is `orders/tests/test_journey.py`.

## Manual test checklist

Run `uv run python manage.py seed` first, and note the passcode it prints for the
order that is Ready for Pick Up. Use a private window when you switch accounts.

1. **Browse as a visitor.** Without logging in, open `/`. Search `calculus`, then
   `CALCULUS`: both find the calculus textbook. Pick the Buff Apparel category and
   search `buff`: only apparel shows. Introduction to Psychology shows
   "Only 3 left!", and the Buff Baseball Cap shows "Out of stock" with a disabled
   Add to cart button. Open a product to see its detail page.
2. **An account is required to buy.** Still logged out, press Add to cart on any
   product. You are sent to the login page.
3. **Register.** Sign up with a weak password like `password` (refused), then with
   the email `alice@buffshop.example` (refused as already used), then with
   mismatched passwords (refused). Fill the form correctly. You are logged in and
   your name shows in the navbar.
4. **Cart.** Add Graphing Calculator twice: the cart shows one line with quantity 2.
   On `/cart/`, change the quantity to 3: the line total and subtotal update without
   a page reload. Enter 99: it is capped at the stock (15) with a message. Set it back to 2, add
   Buff Logo Tee, then remove the tee.
5. **Checkout.** Press Place order. The confirmation page shows a `BS-00xx` number,
   the items, the total, a passcode like `K7P3-QX9M`, and a QR code. The cart is
   now empty, and the calculator's product page shows 2 fewer in stock (13 left).
6. **Order history and privacy.** Open My orders: the new order is listed as Placed.
   Open it to see the receipt. Log out and log in as `alice`: her cart still holds
   the hoodie and two tees, and her orders show Placed, Ready for Pick Up, and
   Picked Up. Change the order number in the address bar to one of Ben's orders:
   you get a 404 Not Found page. Visit `/admin/`: you get a 403 Forbidden page.
7. **Dashboard overview.** Log in as `admin` and open `/admin/`. You see total
   revenue, the order count, the top 5 best-sellers, and the low-stock list (the
   psychology textbook and the cap). The reminder bar shows the orders waiting in
   Placed and the low-stock count.
8. **Move an order forward.** In Orders, filter by Placed and open the order you
   placed in step 5. Only "Mark as Preparing" and Cancel are offered. Advance it to
   Preparing: within about 30 seconds the reminder bar's Placed count drops by
   one. Advance it again to Ready for Pick Up. No "Picked Up" button is offered.
9. **Cancel and restock.** Open Ben's order that is Preparing (graphing calculator
   and cap) and cancel it. It becomes Cancelled with no further actions, the cap's
   stock goes from 0 to 1, and the calculator's stock goes up by one.
10. **Verify a pickup.** Open Verify pickup and type a wrong code: "No matching order".
    Type the passcode of your step 5 order in lowercase with the dash: the order,
    its items, and your full name are shown. Confirm pickup: it becomes Picked Up.
    Now type the passcode of Alice's Placed order: it is refused as not ready.
11. **Products and categories.** Create a product with a photo and see it in the
    catalog. Archive it: it disappears from the catalog. Un-archive it with the
    Archived filter. Delete it (the button appears because it was never ordered).
    Products that have been ordered offer no Delete. In Categories, try to delete
    Textbooks: refused because it still has products. Create and rename a category.
12. **Disable an account.** In Users, disable `ben`, then try to log in as Ben in a
    private window: refused. Re-enable him and log in successfully. Your own row
    (`admin`) says "This is you" instead of a Disable button.
