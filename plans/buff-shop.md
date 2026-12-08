# Plan: Buff Shop Online Ordering Platform

> Source PRD: `prd/buff-shop.md`

> **Reminder:** `README.md` is still a placeholder. Write it once Phase 12 is
> complete (setup steps, `.env` setup, demo logins, LAN serving for QR demos,
> manual test checklist).

## Architectural decisions

Durable decisions that apply across all phases:

- **Stack**: Python, Django, SQLite, uv, Tailwind CSS + DaisyUI via django-tailwind-cli, HTMX + django-htmx, Ruff, pytest + pytest-django + factory_boy.
- **Rendering**: Multi-page Django app with server-rendered templates. HTMX is used only for cart line updates and the admin reminder bar.
- **Apps (owning domains)**:
  - `accounts`: custom User, registration, login/logout
  - `catalog`: Category, Product, public browse/search
  - `cart`: CartItem, cart page
  - `orders`: Order, OrderItem, checkout, passcode/QR, customer order history
  - `dashboard`: all staff pages under `/admin/`, analytics, reminder bar
- **URLs** (app-namespaced, named routes):
  - Storefront: catalog at `/`, product detail by pk, `/cart/`, `/checkout/`, `/orders/` (list) and order detail/receipt by pk, plus register/login/logout under `/accounts/`.
  - Custom dashboard under `/admin/`: analytics home, products, categories, orders, users, pickup verification (`?code=` query parameter for QR scans).
  - Django's built-in admin is moved to `/django-admin/` and kept as a developer tool only.
- **Models**:
  - `User(AbstractUser)` with a unique email. Created before the first migration.
  - `Category`: unique name. Product FK uses `PROTECT`.
  - `Product`: name, description, category FK, price (Decimal), stock (never negative), optional image, `is_active`, timestamps.
  - `CartItem`: user FK, product FK, quantity. Unique per (user, product). There is no Cart model.
  - `Order`: customer FK, status, unique pickup passcode, total, timestamps. Displayed as `BS-` + zero-padded id.
  - `OrderItem`: order FK, product FK (`PROTECT`), snapshot name, snapshot unit price, quantity.
- **Shared rules**: One low-stock threshold (`< 5`) drives both customer badges and admin alerts. Order statuses are Placed → Preparing → Ready for Pick Up → Picked Up, and Cancelled can be reached from any non-final status.
- **Auth**: Admin role is `is_staff` only. Dashboard pages send anonymous users to login and return 403 to logged-in non-staff. Cart, checkout, and order pages require login. The catalog is public. Disabled accounts are blocked by Django's standard login.
- **Business logic**: Checkout, cancellation/restock, status transitions, passcode generation and verification, search, and analytics live in a service/model layer separate from views, so they can be unit tested.
- **Seed data**: One rerunnable seed management command that grows with each phase. It builds on factory_boy factories, which the tests share. Each phase adds the data needed to demo that phase. Phase 12 brings it up to the full PRD spec.
- **Config**: `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` come from `.env`. `.env.example` is committed and `.env` is git-ignored. Media is served by Django in dev only.

---

## Phase 1: Project skeleton and accounts

**User stories**: 1, 2, 3, 4, 5, 6, 9, 10, 68

### What to build

Set up the Django project with uv, env-based settings, Tailwind/DaisyUI, HTMX, Ruff, and pytest. Create the custom User model before any migration. Build a responsive shared base layout with a navbar that shows login/register or the user's name and logout. Add registration (username, unique email, first and last name, password twice, Django's password validators), login, and logout. Add a staff-only `/admin/` placeholder page that enforces the access rules, and move Django's admin to `/django-admin/`. Create the seed command with one admin and two customers.

### Acceptance criteria

- [x] `uv run` starts the dev server and the styled base layout renders on phone, tablet, and desktop widths
- [x] Registration rejects mismatched passwords, weak passwords, and duplicate emails. On success the user is logged in.
- [x] Login and logout work. Users with `is_active=False` cannot log in.
- [x] `/admin/` redirects anonymous users to login, returns 403 for customers, and renders for staff
- [x] Django's built-in admin is reachable only at `/django-admin/`
- [x] The seed command creates 1 staff admin and 2 customers with documented demo passwords, and can be rerun safely
- [x] Ruff passes. Access-control tests cover anonymous, customer, staff, and disabled users.

---

## Phase 2: Public catalog with search and category filter

**User stories**: 7, 11, 12, 13, 14, 15, 16, 17, 18

### What to build

Add the Category and Product models. The public catalog page lists active products only, as a responsive grid with an image or placeholder, price, and an availability badge ("In stock" / "Only N left!" / "Out of stock"). Customers can filter by category and search name and description by keyword, ignoring case, and combine the two. Sold-out products stay visible with "Add to cart" disabled (the button can be a placeholder until Phase 3). The product detail page shows price, description, category, and availability. Write search as a reusable function. Extend the seed with the three categories and at least six products, two of them under 5 in stock and one at 0.

### Acceptance criteria

- [x] Anonymous visitors can browse, search, filter, and open product detail pages
- [x] Archived (`is_active=False`) products never appear in listings or search
- [x] Search is case-insensitive across name and description, and combines with the category filter
- [x] Badge thresholds are correct: ≥5 In stock, 1–4 "Only N left!", 0 Out of stock. Out-of-stock products show a disabled add button.
- [x] Products without an image show a placeholder. Image upload storage is configured.
- [x] The seed adds Textbooks, Buff Apparel, and Devices with at least 6 products, including low-stock and out-of-stock examples
- [x] Unit tests cover badge thresholds and search/filter behavior

---

## Phase 3: Cart with HTMX quantity editing

**User stories**: 8, 19, 20, 21, 22, 23, 24, 25

### What to build

Add the CartItem model and cart service. Anonymous users who press "Add to cart" are sent to login. Adding a product already in the cart increases its quantity instead of creating a second line. The `/cart/` page shows lines, line totals, and a subtotal. Changing a quantity or removing a line is done through HTMX, which updates the line and subtotal in place. Quantities are capped at current stock on both the input and the server. The cart is stored in the database, so it persists across logins and devices. Extend the seed so one customer has a cart with items in it.

### Acceptance criteria

- [x] Anonymous add-to-cart and `/cart/` redirect to login
- [x] Adding the same product twice gives one line with quantity 2
- [x] Quantity changes and removals update the line total and subtotal without a full page reload
- [x] The server rejects or clamps quantities above stock. Quantities below 1 remove the line.
- [x] The cart survives logout and login
- [x] Unit tests cover deduplication, the quantity cap, and subtotal calculation

---

## Phase 4: Checkout and order confirmation

**User stories**: 26, 27, 28, 29, 30, 31, 32, 38, 39

### What to build

Add the Order and OrderItem models and the checkout service. Checkout runs in one transaction. For each cart line, stock is decremented with a conditional update that succeeds only if enough stock remains. Any shortfall or archived product rolls back the whole transaction, and the customer sees which item caused it. On success, checkout creates the Order with OrderItem name and price snapshots, computes the total, generates a unique 8-character passcode with `secrets` from the alphabet without look-alike characters, empties the cart, and redirects to a confirmation page. The confirmation page shows the `BS-xxxx` number, items, total, and the passcode formatted as `XXXX-XXXX`. The QR code is added in Phase 5. No payment is taken. Extend the seed with a few historical orders whose snapshots and stock are consistent.

### Acceptance criteria

- [x] A successful checkout deducts stock, creates snapshots, sets status Placed, empties the cart, and shows the confirmation page
- [x] Insufficient stock on any line rejects the whole order with the item named, and stock is unchanged
- [x] Buying exactly the last unit succeeds and leaves stock at 0. Stock never goes negative.
- [x] Archived products in the cart are rejected at checkout
- [x] Passcodes are 8 characters, contain no 0/O/1/I/L, are unique in the database, and display with a dash
- [x] Unit tests cover success, insufficient stock, last unit, multi-item rollback, archived item, and passcode format and uniqueness

---

## Phase 5: Order history, receipts, and QR code

**User stories**: 33, 34, 35, 36, 37 (and the QR code part of 30)

### What to build

The `/orders/` page lists the logged-in customer's orders with number, date, status, and total. The order detail page is an itemized receipt using snapshot names and prices, and shows the passcode and a server-generated QR code. The QR code encodes the absolute URL of the admin pickup-verification page with the code as a query parameter. Add the same QR code to the confirmation page. Customers can only open their own orders. Extend the seed so the demo customers have orders in several statuses.

### Acceptance criteria

- [x] The order list shows only the current user's orders, newest first, with readable `BS-0042` numbers
- [x] The receipt shows snapshot prices even after the product is repriced or renamed
- [x] Opening another user's order returns 404 (or 403)
- [x] A QR code image renders and decodes to `<absolute>/admin/pickup/?code=<passcode>` (the exact path is set in Phase 8)
- [x] Tests cover order ownership and snapshot-based receipts

---

## Phase 6: Admin products and categories

**User stories**: 40, 41, 42, 43, 44, 45, 46, 47, 48, 69

### What to build

The staff product list has an active/archived filter. Staff can create and edit products, including image upload, price, and stock adjustment, and archive or un-archive them. A hard delete is offered only when the product has never been ordered, and the database protects it either way. The category list supports create and rename, and blocks deletion while the category has products, with a friendly message. Dashboard pages share the storefront's layout and work well on a tablet. Add dashboard navigation.

### Acceptance criteria

- [x] Staff can create and edit products with an optional image. Stock cannot be set negative.
- [x] Archiving hides a product from the catalog. Un-archiving restores it. Existing receipts are unaffected.
- [x] The delete action appears only for never-ordered products, and the server refuses to delete ordered ones
- [x] Deleting a category that has products is refused with a message. Create and rename work.
- [x] The active/archived filter works
- [x] All pages enforce the staff-only rule (tested)

---

## Phase 7: Admin order management

**User stories**: 49, 50, 51, 52, 53

### What to build

The staff order list has a status filter, and each order has a detail page showing the customer, items, total, and status. The page offers only the next valid forward step (Placed → Preparing → Ready for Pick Up) plus Cancel for non-final orders. A Picked Up button is never offered here. Cancelling returns every item's quantity to stock in the same transaction as the status change. The server validates every transition. Extend the seed so there are orders in Placed, Preparing, and Ready for Pick Up to act on.

### Acceptance criteria

- [x] The list filters by each status
- [x] Only the single next step is offered. Invalid transitions posted directly are rejected by the server.
- [x] Picked Up and Cancelled orders offer no actions and cannot be changed
- [x] Cancelling restores stock for every line, atomically
- [x] Unit tests cover allowed and blocked transitions and cancellation restock

---

## Phase 8: Pickup verification

**User stories**: 54, 55, 56, 57, 58

### What to build

Build the staff pickup-verification page under `/admin/`. It accepts a code from the query string (from a QR scan) or a typed form field. Matching ignores case, dashes, and whitespace. The page shows the matching order's number, the customer's full name, items, and status. A Confirm pickup action moves the order to Picked Up, and only while it is Ready for Pick Up. A wrong code or an order that isn't ready shows a clear error. Write the verification logic as a reusable function. Make sure the QR URL from Phase 5 points to this page, and document running the dev server on the LAN address so a real phone can scan.

### Acceptance criteria

- [ ] Scanning or opening the QR URL as staff lands on the page with the code pre-filled and the order shown
- [ ] Lowercase, dashed, or space-padded codes still match
- [ ] Confirming moves a Ready for Pick Up order to Picked Up. Orders in any other status are refused with an error.
- [ ] An unknown code shows a "no matching order" error
- [ ] A customer opening their own QR URL gets 403
- [ ] Unit tests cover normalization, a wrong code, an order that isn't ready, and successful pickup

---

## Phase 9: Admin user management

**User stories**: 59, 60

### What to build

The staff user list shows username, name, email, staff flag, and active status, with an enable/disable toggle for each account. Disabled users can no longer log in. Staff cannot disable their own account, which keeps them from locking themselves out. Extend the seed with a disabled customer if that helps the demo.

### Acceptance criteria

- [ ] All registered users are listed
- [ ] The toggle flips `is_active`. A disabled user's login fails and a re-enabled user can log in again.
- [ ] Toggling is POST-only and staff-only (tested)

---

## Phase 10: Analytics home

**User stories**: 61, 62, 63, 64

### What to build

The `/admin/` home shows summary cards for total revenue (sum of non-cancelled order totals) and total order count, a top-5 table of best-selling products by quantity sold from non-cancelled orders (using snapshots), and a low-stock list of active products with stock under 5, linking to their edit pages. The calculations live in a tested analytics service.

### Acceptance criteria

- [ ] Revenue excludes cancelled orders
- [ ] Top 5 is ranked by quantity from non-cancelled orders and handles fewer than 5 products
- [ ] The low-stock list includes active products with stock under 5 and excludes archived ones
- [ ] Unit tests cover each calculation against known fixtures

---

## Phase 11: Admin reminder bar

**User stories**: 65, 66, 67

### What to build

A reminder bar is included on every dashboard page. It shows the count of orders still in Placed and the count of low-stock products, each linking to its filtered list. It is an HTMX partial that polls about every 30 seconds. The bar has no read tracking: a reminder clears once the order leaves Placed or the product is restocked. The bar is hidden or neutral when both counts are zero.

### Acceptance criteria

- [ ] The bar appears on every `/admin/` page with correct counts and links
- [ ] The partial endpoint is staff-only and is polled every ~30s
- [ ] Moving an order to Preparing or restocking a product updates the counts on the next poll

---

## Phase 12: Final seed data, end-to-end test, and README

**User stories**: 70, 71

### What to build

Bring the seed command up to the full PRD spec: 1 admin, 2 customers, at least 6 products across Textbooks, Buff Apparel, and Devices (2 below 5 in stock), and 5 orders, one in each status, with consistent snapshots and stock. Write the end-to-end journey test with Django's test client. A customer registers or logs in, searches, adds to cart, adjusts quantity, checks out, and views the order and passcode. Then staff advance the order to Ready for Pick Up and verify the passcode, and the order ends as Picked Up with stock correctly reduced. Write the README with setup steps, the `.env` setup, demo logins, LAN serving for QR demos, and a manual test checklist of about 10 steps.

### Acceptance criteria

- [ ] On a fresh database, the seed command produces exactly the PRD-specified demo data and can be rerun safely
- [ ] The end-to-end journey test passes
- [ ] The full test suite and Ruff pass
- [ ] Following the README from a clean checkout gets a working app with demo logins
