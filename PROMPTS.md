# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

---

## 2026-12-07 — Admin dashboard polish: nav, overview, tables, stepper, no scroll jumps

### Prompts
1. `What UI changes can we make to the admin dashboard to make it look better?`
2. `do 1, 2 and the order-detail stepper`
3. `How can we make the products, categories, orders, and users tables look
   better?`
4. `Let's start with your rec`
5. `When I click on the placed, preparing, etc in orders, do not jump to the
   top of the page`
6. `yes work on those too`: the same fix for the Products filters.
7. `I don't like the edit, archive, delete row in products. It looks odd when
   some rows have 2 buttons on the end and some rows have 3. How can we fix
   this?`
8. `1`: always show Delete, disabled when the product has been ordered.
9. `when you click archive/unarchive make sure we don't jump to the top of the
   page. No jumping to the top of the page when you click a button in the
   admin dashboard`
10. `Update Prompts then commit to main`

### Summary
- **Outcome:** Claude proposed five groups of dashboard improvements, then
  four more for the list tables; the picked ones were built.
  - The section tabs got icons and a maroon active tab. Orders shows a count
    of new orders and Products a count of low-stock items. Both counts
    refresh with the 30-second reminder poll (out-of-band swap,
    `reminder_poll.html`).
  - Verify pickup became a gold button apart from the tabs, and a gold
    "Staff" label marks the dashboard.
  - The reminder bar became small pill buttons, with a green "All caught up".
  - The overview got stat cards with icons. A new "Open orders" row shows
    Placed / Preparing / Ready counts (`analytics.open_order_pipeline`), each
    linking to its filtered order list. Best-sellers got thumbnails and
    sales bars.
  - The staff order page reuses the customer progress tracker.
  - The four list tables share one style (`dash-table` in
    `styles/source.css`).
  - Products got thumbnails, the category under the name, and stock coloured
    by `Product.availability`; archived rows are faded.
  - Orders got monospace numbers, item counts (sum of quantities), initials
    avatars, "12 minutes ago" times (new `recent_time` filter;
    `django.contrib.humanize` added), a blue edge on Placed rows, and
    whole-row links.
  - Users got initials avatars, with disabled accounts faded.
  - Product rows always show Edit, Archive and Delete. Delete is disabled,
    with a hover note, once a product has been ordered, as on Categories.
  - Filters and every dashboard form now return to the same scroll position
    (sessionStorage script in `dashboard/base.html`). Dashboard messages float
    in a top-right toast so they stay visible; success toasts fade after 5s.
  - 261 tests (10 new) and `ruff check` pass. The pages were checked by tests
    and a CSS build only, not opened in a browser.
- **Deviations:** I took Claude's recommended starting sets each time. On the
  product buttons I chose the recommended option 1 (disabled Delete) over a
  "⋯" menu or moving Delete to the edit page. No-jump uses plain JavaScript,
  not HTMX, because CLAUDE.md limits HTMX to the cart and the reminder bar.
  Keeping the scroll meant top-of-page messages would go unseen, so Claude
  also moved dashboard messages into a toast, which I had not asked for.
- **Sideways:**
  - `uv run ruff format .` fails on PROMPTS.md: the previous entry's heading
    has a non-UTF-8 dash byte. Old entries are never rewritten, so it was left
    alone and Ruff was run on the Python folders instead.
  - A template splice in the users list left a duplicate copy of the old page
    body. The test suite caught it ("block appears more than once") and the
    stale copy was removed.

---

## 2026-12-07 � Account page with user details and password change

### Prompts
1. `When logged in, I want to be able to click on the account tab in the nav
   bar and show user information and have a change password option`
2. `Update PROMPTS and commit and push to main`

### Summary
- **Outcome:** On desktop, the navbar's "Hi, <name>" greeting became an
  **Account** tab. On phones, the menu gained an Account item and kept the
  greeting. Added `/accounts/account/`, a login-required page with the user's
  name, Staff/Customer badge, username, email, join date and order count
  (linked to My orders). Added `/accounts/password/`, which uses Django's
  built-in password change, keeps the user logged in, and returns to the
  account page with a success message. The shared form partial now shows the
  password rules and the re-enter note on the change form. Six new tests in
  `accounts/tests/test_account.py`. Ruff and the full pytest suite pass.
- **Deviations:** None. There was no Account tab yet, so Claude treated the
  greeting as the tab and replaced it with an "Account" label on desktop.
- **Sideways:** Nothing went wrong. The pages were checked by tests only, not
  opened in a browser.

---

## 2026-12-07 — UI polish: status tracker, fonts, navbar, catalog, cart, footer, auth pages

### Prompts
1. `What UI changes can we make to the website to improve its overall look?`
2. `Start with 1-4`: status tracker, typography, navbar brand/active state/cart
   icon, and message alerts with icons and dismiss.
3. `The current selection in the navbar shows up as white, which makes the
   words hard to read when the tab is selected`: correction after item 3.
4. `What other UI options did we have again?`
5. `Do 5-7. Can we make it to where you can also type a quantity on the
   catalog, detail page, or at checkout in addition to the addition and
   subtraction?`
6. `When I click a category chip, don't jump back up to the top of the page.`
7. `Do 8, 11, and 12`: empty states, footer, two-column login/register.
8. `put icons next to all the tabs in the nav bar depicting what they are`
9. `Update PROMPTS.md`

### Summary
- **Outcome:** Claude proposed 13 UI improvements; items 1–8, 11 and 12 were
  built.
  - Order pages got a Placed → Picked Up tracker (`Order.progress_steps`;
    cancelled orders get a notice).
  - Self-hosted Inter and Roboto Slab fonts in `assets/fonts` (OFL), with
    tabular numbers.
  - The navbar got a gold "B" brand mark, a current-section highlight, and
    icons on every link (`partials/icon.html`).
  - Alerts got icons and a dismiss button.
  - The catalog got a maroon banner and category chips that land on
    `#filters`.
  - Photo-less products show a branded initial placeholder.
  - Quantities can be typed on catalog cards (new `cart:set` route on the
    `set_cart_quantity` service), next to Add to cart on the detail page, and
    between new − / + buttons on the cart page.
  - Empty states use a shared partial.
  - The footer shows pickup location and hours from the new `STORE_LOCATION`
    and `STORE_HOURS` settings (in `.env.example`).
  - Login and register share a two-column layout with a branded panel.
  - 245 tests (32 new) and Ruff pass. Nothing has been committed, and the
    pages have not been checked in a browser.
- **Deviations:** I picked the items in my own batches instead of only
  Claude's suggested next set. I added typed quantities, which was not on the
  list. I asked for no jump on chip clicks; Claude used an anchor instead of
  HTMX because CLAUDE.md limits HTMX to the cart and the reminder bar. That
  means the banner still scrolls out of view. The PRD gives no store hours or
  location, so the footer uses placeholder defaults until real ones are set in
  `.env`. Still open: adding the store settings to CLAUDE.md's Config rule,
  and icons on the dashboard section tabs.
- **Sideways:**
  - The navbar's selected link was white on near-white. DaisyUI styles a
    `.btn` with `aria-current` as pressed (light background), which Claude
    had not checked. Claude fixed it with an unlayered navbar rule, then
    swapped a `color-mix` tint for a fixed translucent white, because
    Tailwind's fallback for older browsers was solid white and would have
    brought the bug back.
  - Three of Claude's new tests were wrong at first and failed until fixed:
    expecting `+` instead of `%20` in an encoded search, and two heading-order
    attempts (one matched `<html`).
  - Claude also caught its own heading-order slip on the auth panel, and a
    misplaced container-query class on the placeholder, before testing.

---

## 2026-12-07 — Phase 12: final seed data, end-to-end test, and README

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 12`
2. `I want to have a good amount of seeded data so that I can best showcase my
   application in a video demonstration. What are your recommendations for
   that? The rest sounds good`: accepted that the phase had no TDD candidates
   and asked for richer demo data.
3. `Let's add more categories as well. What are the pros and cons of adding the
   default flag vs changing this new set to the default?`
4. `yes, go with option 1 and those categories. Let's be sure to add
   instructions on how to seed the larger set as well.`
5. `The checks pass`: confirmed the manual verification.
6. `yes, add it and remove the note, then commit and push`: approved the
   CLAUDE.md seed note, removing the plan's stale README reminder, and the
   commit and push.

### Summary
- **Outcome:** Plain `seed` stays exactly the PRD set; a new test pins it to
  five orders, one per status. `seed --showcase` (data in
  `dashboard/management/commands/_showcase_data.py`) adds six customers (henry
  disabled), three categories (School Supplies, Dorm & Gifts, Lab & Studio),
  17 products (a last-unit item, sold-out and never-ordered ones), and 26 fixed
  orders over 30 days with a tie-free top 5. Plain `seed` after a showcase run
  removes the showcase records again. Added the end-to-end journey test
  (`orders/tests/test_journey.py`) and wrote the README: setup, `.env`, both
  seed sets, demo logins, LAN QR scanning, tests, and a 12-step manual
  checklist. 213 tests and Ruff pass.
- **Deviations:** The user asked for a richer demo seed beyond the PRD. Of the
  two options offered (a `--showcase` flag versus enlarging the default and
  rewording the PRD), they chose the recommended flag, and added extra
  categories, which I had suggested keeping optional.
- **Sideways:** Nothing significant. Showcase analytics were checked in a
  throwaway test rather than against the user's dev database.

---

## 2026-12-07 — Phase 11: admin reminder bar

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 11`
2. `yes`: approved the three TDD behaviours (reminder counts include only
   outstanding work; the bar endpoint is staff-only and shows handled work
   cleared on the next poll; every `/admin/` page includes the polling bar).
3. `yes`: approved the RED reminder-counts test.
4. `yes`: agreed the counts code implements the behaviour.
5. `yes`: approved the RED endpoint test, including the change to
   `StaffRequiredMixin` for HTMX requests from logged-out users.
6. `yes`: agreed the endpoint code implements the behaviour.
7. `Yes`: approved the RED every-page test.
8. `yes, manual verification passed`
9. `Are these necessary for CLAUDE.md?`: questioned the two suggested
   CLAUDE.md additions.
10. `yes, go ahead`: agreed to leave CLAUDE.md unchanged, and to update this
    log, commit and push.

### Summary
- **Outcome:** Built Phase 11. `dashboard/analytics.py` has
  `reminder_counts()` (orders still Placed, and the count of
  `low_stock_products()`). A staff-only endpoint, `dashboard:reminders` at
  `/admin/reminders/`, renders `dashboard/partials/reminder_bar.html`, which
  replaces itself every 30s through HTMX. A new `{% reminder_bar %}` inclusion
  tag in `dashboard/base.html` renders it filled in on every dashboard page.
  It links to the Placed order list and to the overview's `#low-stock` card,
  and becomes a grey "All caught up" line when both counts are zero.
  `StaffRequiredMixin` now answers HTMX requests from logged-out users with an
  `HX-Redirect` to login (back to the page being viewed), so an expired
  session's poll doesn't put the login page inside the bar. Tests: 3 in
  `dashboard/tests/test_reminders.py`; 206 in total, all passing, Ruff clean.
- **Deviations:** None from the plan. Claude suggested two CLAUDE.md
  additions; the user asked whether they were necessary, Claude agreed they
  were not (the code and the existing mixin rule already cover them), and
  CLAUDE.md was left unchanged.
- **Sideways:** The second test first failed with a KeyError instead of an
  assertion; Claude changed it to read the header with `.get()` before asking
  for approval. During the session Claude reported 134 total tests (and 86
  dashboard tests), guessed from the rows of dots in pytest's quiet output;
  the real total is 206, all passing. The error was caught before the commit,
  when Claude read pytest's summary line.

---

## 2026-12-07 — Phase 10: analytics home

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 10`
2. `yes`: approved the three TDD behaviours (revenue leaves out cancelled
   orders; top 5 best-sellers by quantity from non-cancelled orders; the
   low-stock list uses the shared threshold and leaves out archived products).
3. `yes`: approved the RED revenue test.
4. `yes`: agreed the revenue code implements the behaviour.
5. `yes`: approved the RED top-sellers test.
6. `yes, go ahead`: agreed the top-sellers code implements the behaviour.
7. `yes`: approved the RED low-stock test.
8. `yes, go ahead`: agreed, and proceeded with the rest of the phase (order
   count, overview page, view tests).
9. `manual verification passed. I do think it would be helpful if we could
   adjust the stock directly from this page and if the top 5 best sellers were
   links to their detail cards with a back button that would get us back to
   the overviews page`
10. `When i set stock, I don't want the page to jump to the top. Also, when i
    click see all orders, I want a back button to overview.`
11. `manual verification passed`
12. `Are these necessary to add?`: questioned the four suggested CLAUDE.md
    additions.
13. `yes, add that line`: accepted the single trimmed CLAUDE.md line on back
    links and in-place messages.

### Summary
- **Outcome:** Built Phase 10. `dashboard/analytics.py` has
  `total_revenue` (non-cancelled totals, rounded to cents), `total_orders`
  (every order), `top_sellers` (quantity from non-cancelled orders, grouped
  by product, named by the latest snapshot, at most 5) and
  `low_stock_products` (active products under `LOW_STOCK_THRESHOLD`, lowest
  first). The `/admin/` overview shows revenue and order-count cards, a top-5
  table and a low-stock list. At the user's request it also has: a Set stock
  form on each low-stock row (new `catalog.services.set_product_stock`, which
  refuses negative or overflowing counts), product names linking to the
  dashboard product page with a `?next=` back button, and a back button on the
  orders list when opened from the overview, kept across status filters. Stock
  changes return to `#low-stock`, and their message renders inside that card.
  Tests: 25 in `dashboard/tests/test_analytics.py` and `test_overview.py`;
  203 in total, all passing, Ruff clean. One line added to CLAUDE.md.
- **Deviations:** The user asked for three features beyond the plan (in-place
  stock editing, linked best-sellers with a back button, an orders back
  button) and a fix for the page jumping to the top after setting stock.
  Claude read "detail cards" as the dashboard product page, not the storefront
  page, because the storefront page returns 404 for archived products. Claude
  suggested four CLAUDE.md additions; the user asked whether they were
  necessary, Claude agreed that most were not, and only one line was added.
- **Sideways:** Minor. The first overview template used the `humanize` filter,
  which isn't installed; Claude switched to `floatformat:"2g"` before any test
  ran. Checking against the seed data showed that SQLite returned revenue as
  `518.460000000000`, so `total_revenue` now rounds to cents and a test pins
  the exact string. One Ruff import-order error was auto-fixed.

---

## 2026-12-07 — Phase 9: admin user management

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 9`
2. `go ahead`: approved the three TDD behaviours (the toggle flips
   `is_active` and changes who can log in; staff can't disable their own
   account; the toggle is staff-only and POST-only).
3. `go ahead`: approved the RED toggle test.
4. `go ahead`: moved on to the self-disable behaviour.
5. `yes`: approved the RED self-disable test.
6. `go ahead`: moved on to the access-control behaviour.
7. `go ahead`: proceeded with the rest of the phase (user list page, nav tab).
8. `Manual verification checks out. When I clicked disable/enable and it went
   through, I was taken back to the very top of the page. Is there a way we
   can fix this?`
9. `works now, go ahead`
10. `add it and go ahead`: accepted the suggested CLAUDE.md line on user
    toggling and row anchors.

### Summary
- **Outcome:** Built Phase 9. `toggle_user_active(user, by=...)` in
  `accounts/services.py` flips `is_active` and raises `AccountError` when
  staff target their own account. The staff page at `/admin/users/` lists
  every account with username, name, email, Staff/Customer and
  Active/Disabled badges, and a POST-only Disable/Enable button (none on your
  own row). A Users tab was added to the dashboard navigation. The toggle
  redirects back to the row's `#user-<pk>` anchor and `:target` highlights
  it. No disabled customer was added to the seed, since Phase 12 needs
  exactly two customers. 178 tests pass; Ruff clean.
- **Deviations:** The user asked a follow-up after manual verification: the
  toggle jumped back to the top of the page. Claude fixed it with a fragment
  redirect, which meant merging the separate phone-card and desktop-table
  markup into one responsive list so each anchor is unique.
- **Sideways:** The access-control test passed on first run because the
  scaffolding already reused `StaffRequiredMixin` and POST-only views, so it
  was never a true RED; Claude showed it could fail by temporarily removing
  each guard, then restored `views.py`. Claude first used a non-existent
  DaisyUI class (`md:card-none`) in the merged list and removed it before the
  user's re-check. The product list's archive buttons still jump to the top;
  that was left out of scope.

---

## 2026-12-07 — Phase 8: pickup verification

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 8`
2. `Yes`: approved the three TDD behaviours (finding an order by a messy
   passcode; confirming pickup only when Ready; the staff pickup page from a
   QR URL through to Picked Up, with a wrong code refused).
3. `yes`: approved the RED lookup test.
4. `go ahead`: moved on to the `confirm_pickup` behaviour.
5. `Yes approved`: approved the RED `confirm_pickup` test.
6. `go ahead`: moved on to the pickup page behaviour.
7. `yes approved`: approved the RED pickup page test.
8. `go ahead`: proceeded with the rest of the phase.
9. `Manual verification passed, go ahead`
10. `add it and proceed`: accepted the suggested CLAUDE.md line on the pickup
    services.

### Summary
- **Outcome:** Built Phase 8. `find_order_by_passcode` (ignores case, dashes,
  and whitespace; exact match on the unique passcode), `confirm_pickup` (a
  conditional update that only moves a Ready order to Picked Up, so double
  submits and concurrent cancels are refused), and `pickup_refusal` (shared
  staff-facing reason text) in `orders/services.py`. The staff page at
  `/admin/pickup/` looks up a code from `?code=` (QR scan) or the typed form,
  shows the order number, customer full name, items, and status, and offers
  Confirm pickup only for Ready orders; it redirects after each POST.
  `.env.example` documents LAN serving for phone QR scans, and the seed now
  prints the Ready order's passcode. 173 tests pass; Ruff clean.
- **Deviations:** None from the user. Claude chose to keep the order-detail
  "Verify pickup" button without a pre-filled code so staff must check the
  customer's code; this was recorded in CLAUDE.md.
- **Sideways:** The first lookup stub raised `NotImplementedError`, which is
  not a true RED; it was changed to return `None` so the test failed on an
  assertion. Claude misreported the suite size as 93 tests after the first
  GREEN steps (it was already over 150) and corrected it to 173 at the end.

---

## 2026-12-07 — Phase 7: admin order management

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 7`
2. `approved, go ahead`: approved the three TDD behaviours (advance moves an
   order exactly one step forward and refuses Ready and final statuses;
   cancel restores stock for every line and refuses final orders; invalid
   transitions posted directly to the dashboard are rejected by the server).
3. `approved, go ahead`: approved the RED advance test.
4. `approved, go ahead`: moved on to the cancellation behaviour.
5. `approved, go ahead`: approved the RED cancellation test.
6. `approved, go ahead`: moved on to building the order views and the third
   behaviour.
7. `approved, go ahead`: accepted the third test (which never ran RED; see
   below) and proceeded with the rest of the phase.
8. `manual verification passed, go ahead`
9. `Is that rule absolutely necessary?`: asked about the suggested CLAUDE.md
   line on `NEXT_STATUS` / `FINAL_STATUSES`.

### Summary
- **Outcome:** Built Phase 7. `advance_order` and `cancel_order` services in
  `orders/services.py` (conditional updates so concurrent clicks can't skip a
  step or restock twice; cancel restores stock in one transaction), with
  `NEXT_STATUS`, `FINAL_STATUSES`, and `Order.next_status` on the model.
  Staff order list at `/admin/orders/` with All / per-status filter tabs, an
  order detail page showing customer, items, and total, POST-only advance and
  cancel endpoints that turn refusals into error messages, and an Orders tab
  in the dashboard nav. Picked Up is never offered; Ready orders link to
  pickup verification instead. Seed already had Placed, Preparing, and Ready
  orders, so it was unchanged. 151 tests pass; Ruff clean.
- **Deviations:** The suggested CLAUDE.md line was dropped after the user
  asked whether it was necessary; it failed the "only if not easily
  determined from the codebase" test set in Phase 6.
- **Sideways:** The third TDD behaviour never had a true RED: the order
  views, built as scaffolding before its test, already delegated to the
  service and caught `OrderStatusError`, so the test passed first time. This
  was disclosed, and the test was mutation-checked by temporarily swapping in
  naive views that set the status directly (it failed on assertions), then
  restoring them. Lesson: write the endpoint test before wiring the view to
  the service.

---

## 2026-12-07 — Phase 6: admin products and categories

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 6`
2. `yes, go ahead with those three`: approved the three TDD behaviours (only
   never-ordered products can be deleted; only empty categories can be
   deleted; archiving hides a product from the catalog but keeps receipts,
   and un-archiving restores it).
3. `yes`: approved the RED product-delete test.
4. `Yes, proceed`: moved on to the category-delete behaviour.
5. `go ahead`: approved the RED category-delete test.
6. `yes, proceed`: moved on to the archive behaviour.
7. `go ahead`: approved the RED archive test.
8. `Yes`: proceeded with the rest of the phase.
9. `manual checks all pass. One thing to note is that in a previous phase, I
   changed the name of the INtroduction to Pschycology book to Introduction
   to Pscyhc. Now both names appear in the catalog as separate objects. I
   don't think this is the correct behavior`
10. `How hard would it be to add SKUs?`
11. `archive leftovers only`
12. `Only add them if they are necessary and cannot be easily determined by
    reading the codebase. Then proceed with the rest`

### Summary
- **Outcome:** Built Phase 6. Staff pages under `/admin/` for products
  (Active / Archived / All filter, create and edit with image upload, price
  and stock, POST-only Archive / Un-archive / Delete that return to the
  filtered list via a same-site-only `next`) and categories (product counts,
  create, rename with case-insensitive unique names, protected delete). A
  shared `dashboard/base.html` adds section tabs; dashboard forms get DaisyUI
  classes from `StyledFormMixin`. `catalog/services.py` gained
  `delete_product`, `delete_category` (both turn the database's PROTECT
  error into a refusal) and `set_product_active`. The seed adds an archived
  "Buff Winter Scarf", and a rerun now archives any active product outside
  the demo list. 127 tests pass and Ruff is clean. CLAUDE.md got one line
  about the seed's archiving.
- **Deviations:** I asked whether SKUs would be a better fix for the seed
  problem; Claude laid out the cost and decisions and recommended against
  them for now, and I chose its original suggestion (archive leftovers). Of
  three proposed CLAUDE.md lines I kept only the one that can't be read off
  the code. Claude noted, without fixing, that saving the edit form writes
  stock as an absolute value and can overwrite a checkout made while the
  page was open.
- **Sideways:** During manual testing I found a duplicate product in the
  catalog. The cause was an earlier phase: the seed matched demo products by
  name, so reseeding after I renamed one created a second copy. Claude
  confirmed it in the database, added a failing seed test, fixed the seed,
  and reseeding archived the leftover. While writing this log, one of
  Claude's shell commands hung waiting on input and had to be stopped; it
  had not changed any file.

---

## 2026-12-07 — Phase 5: order history, receipts, and QR code

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 5`
2. `Yes go ahead`: approved the three TDD behaviours (order list shows only
   my orders, newest first; receipt shows snapshot name and price after the
   product changes; QR encodes the absolute admin pickup URL with the code).
3. `Yes go ahead`: approved the RED order-list test.
4. `Yes go ahead`: moved on to the receipt-snapshot behaviour.
5. `Yes go ahead`: approved the RED receipt-snapshot test.
6. `Yes go ahead`: moved on to the QR-URL behaviour.
7. `approved`: approved the RED QR-URL test.
8. `Yes go ahead`: proceeded with the rest of the phase.
9. `All verified, go ahead`: manual verification passed.
10. `Yes add that one line and then proceed with the rest`: approved the
    proposed one-line CLAUDE.md addition.

### Summary
- **Outcome:** Built Phase 5. `/orders/` lists the customer's own orders
  newest first (cards on phones, a table on wider screens, an empty state),
  and `/orders/<id>/` is an owner-only receipt built from OrderItem
  snapshots. `orders/qr.py` builds the pickup URL from the request host
  (`/admin/pickup/?code=<passcode>`) and renders it as an inline SVG QR code
  with the `qrcode` library (new dependency). The receipt and confirmation
  pages share a `CustomerOrderMixin` and partials for the items table, status
  badge, and pickup card; final orders hide the passcode and QR. A
  staff-only placeholder `dashboard:pickup` route exists for Phase 8 to fill
  in. Added a "My orders" navbar link, `Order.is_final`, and
  `Order.get_absolute_url`. The seed now has five backdated orders, one in
  each status, split between alice and ben. 107 tests and Ruff pass.
- **Deviations:** None. All recommendations were accepted as proposed. The
  CLAUDE.md addition was limited to one line, per the earlier "only what is
  necessary" guidance.
- **Sideways:** The first draft of the order-list test had a comment that
  contradicted its setup (it would not have proved date-based ordering); it
  was fixed before running. Two follow-up test assertions were wrong (the
  navbar icon is also an `<svg>`, and a template apostrophe is not
  HTML-escaped) and were corrected. Ruff flagged model method order (DJ012).
  The QR image cannot be decoded in the test suite, so decoding was
  confirmed by a manual phone scan.

---

## 2026-12-07 — Phase 4: checkout and order confirmation

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 4`
2. `I approve`: approved the three TDD behaviours (whole-order rollback when
   one line is short; successful checkout including the last unit; passcode
   format, randomness and uniqueness).
3. `I approve`: approved the RED passcode test.
4. `yes`: moved on to the rollback behaviour.
5. `I approve`: approved the RED rollback test.
6. `Yes proceed`: moved on to the successful-checkout behaviour.
7. `I approve`: approved the RED successful-checkout test.
8. `Manual verification passed, proceed`
9. `Only add to CLAUDE what is absolutely necessary and cannot be easily
   figured out. Then go ahead with the rest`

### Summary
- **Outcome:** Built Phase 4. A new `orders` app with `Order` (statuses,
  unique passcode, `BS-0042` numbers) and `OrderItem` (name and price
  snapshots, product `PROTECT`). `orders.services.checkout()` runs in one
  transaction with conditional stock updates, rejects archived products and
  empty carts, and rolls back the whole order on any failure, naming the item.
  `orders/passcodes.py` generates 8-character `secrets` codes without
  0/O/1/I/L, retries on collision, formats them as `XXXX-XXXX`, and has a
  normaliser ready for Phase 8. The cart's placeholder button is now a working
  Place order button (disabled when a line has a problem); `/checkout/` is
  POST-only and redirects to an owner-only confirmation page. The seed adds
  one Placed order each for alice and ben, with consistent snapshots and
  stock. 92 tests and Ruff pass; all six acceptance criteria ticked.
- **Deviations:** None from Claude's recommendations. Claude offered two
  CLAUDE.md additions; I asked for only what is essential and not easily
  figured out, and Claude judged both already covered by code comments and
  docstrings, so CLAUDE.md was left unchanged.
- **Sideways:** Two RED runs first failed for the wrong reason
  (`NotImplementedError` from a passcode stub, then `AttributeError` on a
  `None` order). Claude changed the stubs to return empty values and added an
  `isinstance` assertion, so each test failed on an assertion before being
  shown for approval.

## 2026-12-07 — Phase 3: cart with HTMX quantity editing

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 3`
2. `Yes`: approved the three TDD behaviours (adding the same product merges
   into one line; quantity capped at stock and below 1 removes the line;
   Decimal cart subtotal).
3. `Yes`: approved the RED deduplication test.
4. `go ahead`: moved on to the second behaviour.
5. `go ahead`: approved the RED quantity-cap test, including clamping
   rather than rejecting.
6. `yes`: moved on to the third behaviour.
7. `go ahead`: approved the RED subtotal test.
8. `yes`: build the rest of Phase 3.
9. `What is ben's password? Also, if I hit add to cart twice, it does add to
   my cart both times but the line on the item card in the catalog does not
   update to say 2.`
10. `Can we make it to where it is a plus minus button in line with the add
    to cart button? Otherwise it does work, however it sends me back to the
    top of the page every time I press add to cart so I have to scroll back
    down`
11. Chose "HTMX on cards (Recommended)" when Claude asked how to handle the
    catalog control, given CLAUDE.md's HTMX limit.
12. `works, everything checks out`: verify the acceptance criteria.
13. `yes add both, then commit and push`: accepted both CLAUDE.md additions.

### Summary
- **Outcome:** Built Phase 3. A new `cart` app with `CartItem` (unique per
  user and product, quantity at least 1) and a tested service layer:
  `add_to_cart` merges lines, caps at stock and refuses archived or sold-out
  products; `set_quantity` clamps to stock and removes lines below 1;
  `cart_subtotal` sums in Decimal. The `/cart/` page shows lines, line totals,
  a subtotal and warnings for lines checkout will reject, and quantity changes
  and removals swap the cart in place with HTMX while both navbar badges
  update. The catalog cards and product page have an "Add to cart" button
  that becomes an HTMX − qty + control once the item is in your cart, so the
  page no longer jumps. Anonymous visitors are sent to login and back to the
  product. The seed gives alice a cart. Three behaviours were built with TDD;
  76 tests pass and Ruff is clean. All six Phase 3 criteria are ticked.
  CLAUDE.md now allows HTMX for the catalog cart control and gained a Cart
  rule.
- **Deviations:** I asked for two features the plan didn't include: an
  in-cart count on catalog cards, then a − / + control with no page jump.
  Claude asked before using HTMX on the catalog, since CLAUDE.md limited it,
  and I picked its recommended option. Claude made a few choices on its own:
  over-stock quantities are clamped rather than rejected (approved at the
  RED step), the Checkout button is a disabled placeholder until Phase 4, and
  the plan's architecture section still describes the narrower HTMX use
  because only checkboxes may be edited there.
- **Sideways:** The first catalog fix (an "N in your cart" label) still
  reloaded the page and sent me back to the top, which led to the HTMX
  control. Claude first put the phone Cart link inside the menu dropdown and
  moved it out before showing me. One shell command was blocked by a
  transient permission-check error, so Claude read the files with its file
  tools instead.

---

## 2026-12-07 — Phase 2: public catalog with search and category filter

### Prompts
1. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 2`
2. `Yes go ahead`: approved the two TDD behaviours (availability badge
   thresholds; reusable catalog search).
3. `looks right, go ahead`: approved the RED badge-threshold test.
4. `yes, go ahead`: moved on to the second behaviour.
5. `looks right, go ahead`: approved the RED search test.
6. `yes, go ahead`: build the rest of Phase 2.
7. `Resend your message and try again`: Claude's reply had stopped after
   saying it would write the seed data, without doing it.
8. `everything on the checklist works, go ahead`: verify the acceptance
   criteria.
9. `Yes and update PROMPTS, commit, and push`: accepted the CLAUDE.md
   additions.

### Summary
- **Outcome:** Built Phase 2. A new `catalog` app with Category and Product
  (stock and price can't go negative, categories are `PROTECT`ed, archiving
  uses `is_active`). The public catalog now lives at `/`: a responsive grid
  with photo or "No photo" placeholder, price, a green/amber/red availability
  badge, keyword search, a category dropdown and a Clear button. Product
  detail pages show price, description, category and availability; sold-out
  items keep a disabled "Add to cart". Search is a reusable
  `catalog.services.search_products`, and badges come from
  `Product.availability` using the shared `LOW_STOCK_THRESHOLD`. The seed adds
  Textbooks, Buff Apparel and Devices with 7 products (one at 3, one at 0).
  Two behaviours were built with TDD; 34 tests pass and Ruff is clean. All
  seven Phase 2 criteria are ticked. CLAUDE.md gained a Routes rule and a
  pointer to the low-stock constant.
- **Deviations:** None from Claude's recommendations. Claude made a few
  choices on its own: the `home` route was replaced by
  `catalog:product_list` everywhere, archived products' detail pages return
  404, unknown category filters are ignored rather than erroring, and the
  in-stock "Add to cart" button is a placeholder until Phase 3.
- **Sideways:** One of Claude's replies stalled after announcing the seed work
  and had to be resent. The first seed version created a stray category for
  every new product; the new seed test caught it and it was fixed. A headless
  phone-width screenshot looked cut off, but that was the browser's minimum
  window width, confirmed with a 520px shot.

---

## 2026-12-07 — CLAUDE.md and Phase 1: project skeleton and accounts

### Prompts
1. `Help me write CLAUDE.md. Please only write key project requirements and
   architechture. Keep it short, simple, and to the point. We don't want this
   file to be verbose. Don't include things that can easily be found with a
   quick read of the codebase.`
2. `commit it`
3. `push it`
4. `clear`: meant the `/clear` command; Claude said to type it with the slash.
5. `/implement @prd/buff-shop.md @plans/buff-shop.md Implement phase 1`
6. `yes, go ahead`: approved the two TDD behaviours (staff-only `/admin/`;
   registration refuses a taken email and logs the new user in).
7. `looks right, go ahead`: approved the RED test for staff-only `/admin/`.
8. `yes, go ahead`: moved on to the second behaviour.
9. `looks right, go ahead`: approved the RED registration test, including
   Claude's case-insensitive email check.
10. `yes, go ahead`: build the rest of Phase 1.
11. `I was able to register with alice@buffshop.example`
12. `Can you clear the record with my typo in it please?`
13. `Give me pretend data to fill in to test that I cannot regster with
    alice@buffshop.example. For some reason the register keeps blocking my
    passwords even though they are unique`
14. `I used your data and got this error:` (pasted Django's four password rules)
15. `everything on the checklist works. However, now that is says to fix the
    highlighted fields, nothing is highliighted. The error appears, but that is
    it. Can we fix that?`
16. `go ahead`: verify the acceptance criteria.
17. `Yes and updates PROMPTS, commit, and push`: accepted the CLAUDE.md
    additions.

### Summary
- **Outcome:** Wrote a short CLAUDE.md (requirements, architecture, key rules,
  out of scope) and pushed it. Then built Phase 1: Django 6.1 with uv,
  `.env`-based settings, Tailwind + DaisyUI with a maroon-and-gold theme,
  HTMX, Ruff and pytest. Custom User with unique email, registration (refuses
  taken emails in any letter case, weak or mismatched passwords; logs the user
  in), login/logout, a responsive layout with a phone menu, a staff-only
  `/admin/` placeholder, Django's admin moved to `/django-admin/`, and a
  rerunnable `seed` command (admin, alice, ben). Two behaviours were built
  with TDD; 21 tests pass and Ruff is clean. All seven Phase 1 criteria are
  ticked. CLAUDE.md gained run commands, the `StaffRequiredMixin` rule, the
  seed location, and the theme-colour warning.
- **Deviations:** None from Claude's recommendations. Claude made a few
  choices on its own: email matching is case-insensitive (approved at the RED
  step), the seed command lives in the `dashboard` app, the demo admin is also
  a superuser so it can use `/django-admin/`, and tests use a fast password
  hasher.
- **Sideways:** My "duplicate email got through" report was a typo
  (`buffahop`); Claude found it in the database and deleted that account on
  request. The password rules always shown under the field looked like errors,
  and the password boxes empty after a failed submit, so Claude added an error
  summary and labelled the rules. The red highlighting then didn't show,
  because the custom DaisyUI theme had no `error` colour (or border width);
  Claude added the missing theme values and confirmed with headless
  screenshots, which also exposed dark-on-maroon navbar text, now fixed.
  Earlier, DaisyUI's `tailwind-cli-extra` route turned out to be deprecated,
  so the build was switched to the official CLI with the DaisyUI plugin.
  Claude also slipped "email and names required" into the TDD green step,
  disclosed it, and covered it with normal tests.

---

## 2026-12-07 — Implementation plan from the PRD

### Prompts
1. `/prd-to-plan`. Asked Claude to break `prd/buff-shop.md` into a phased
   implementation plan of vertical slices.
2. `I'd like to seed data as we go through the project. The bulk of it can be
   done in 14 if we need to, but I'll need some seeded data to test features
   as we go. We can use factory-boy if that will make it easier. Also, yes
   please combine phases 2-3 and 4-5.`
3. `That is fine`: accepted the two additions Claude flagged.
4. `Thank you, Claude! Please updates PROMPTS.md`

### Summary
- **Outcome:** Wrote `plans/buff-shop.md`. It has 12 phases covering all 71
  user stories, and a header of architectural decisions: five apps, URL
  layout, models, auth rules, and a seed command. No application code has
  been written yet. The next step is Phase 1, the project skeleton and
  accounts.
- **Deviations:** Claude first proposed 14 phases with all seed data in the
  last phase. I changed that so the seed command grows phase by phase, using
  factory_boy factories that the tests share, and is finished to the full PRD
  spec in the final phase. I also asked to merge catalog browse with
  search/filter, and the basic cart with HTMX quantity editing. Claude added
  two things the PRD doesn't spell out, and I accepted both: staff can't
  disable their own account, and the QR code is built in Phase 5 but can't be
  scanned until the pickup page exists in Phase 8.
- **Sideways:** Nothing major. The PRD wasn't in the conversation after
  `/clear`, so Claude found it in `prd/` without asking. The repo has no
  Django code yet, so Phase 1 includes setting up the project.

---

## 2026-12-07 — Design grilling session and PRD for Buff Shop

### Prompts
1. `/grill-me @project-idea.md`. Asked Claude to interview me about every
   part of the plan, one question at a time, assuming I'm a beginner, with
   options and a recommendation for each.
2. `a`: Q1, AI chatbot scope → leave it out for now; add it later if time allows.
3. `a`: Q2, admin dashboard → our own dashboard at `/admin/...`; Django's
   built-in admin moves to a hidden address.
4. `a`: Q3, roles → Django's `is_staff` flag, on a custom User model.
5. `a`: Q4, cart storage → a `CartItem` table linked straight to the user.
6. `a`: Q5, stock deduction → only at checkout, in one all-or-nothing
   transaction with conditional updates.
7. `a`: Q6, cancellation → admins only, before pickup; stock is restored
   automatically; a cancelled order is final.
8. `a`: Q7, status flow → forward only; `Picked Up` is reachable only through
   code verification while the order is `Ready for Pick Up`.
9. `a`: Q8, passcode → 8 characters from an easy-to-read alphabet, made with
   `secrets`, unique, and not sensitive to case or dashes.
10. `a`: Q9, QR scanning → the QR holds a link to the admin pickup page,
    scanned with the tablet's camera app.
11. `a`: Q10, categories → a `Category` table admins manage; a category that
    still has products can't be deleted.
12. `a`: Q11, product images → optional upload, with a placeholder when
    there's none.
13. `a`: Q12, reminders → an alert bar on every admin page, refreshed by HTMX
    every ~30s; "new" means still `Placed`.
14. `a`: Q13, stock display → three badges; sold-out items stay visible with
    "Add to cart" turned off.
15. `a`: Q14, product deletion → archive with `is_active`; a true delete only
    for products that were never ordered.
16. `Let's go with your rec`: Q15, user testing → an automated end-to-end
    journey test with Django's test client, plus a manual README checklist.
17. `a`: Q16, registration → username, unique email, first and last name, and
    password entered twice; no email verification.
18. `a, and your defaults are great`: Q17, deployment → local only but ready
    to deploy (`.env` + `.env.example`). Also accepted the defaults: search on
    name and description, `BS-0042` order numbers, Decimal USD prices, HTMX
    cart updates.
19. `/to-prd`. Asked Claude to turn the conversation into a PRD in `prd/`.
20. `Thank you, Claude! This is perfect. Please update PROMPTS.md`

### Summary
- **Outcome:** Settled 17 design decisions plus 4 defaults through a
  one-question-at-a-time interview. Wrote `prd/buff-shop.md` with the problem
  statement, solution, 71 user stories, implementation decisions, out-of-scope
  list and further notes. No application code has been written yet; the next
  step is `/prd-to-plan`.
- **Deviations:** None. I accepted Claude's recommended option on every
  question (Q15 included the suggested README checklist) and accepted the
  proposed defaults. Claude made two choices in the PRD on its own: the
  five-app layout (accounts, catalog, cart, orders, dashboard), marked as open
  to change during planning, and a management command for seed data.
- **Sideways:** Mostly smooth. The repo was nearly empty (CLAUDE.md and
  README.md were blank), so Claude checked the files first and then asked
  every question directly. The first attempt to write this log entry failed
  because PROMPTS.md uses Windows (CRLF) line endings; Claude appended it with
  matching line endings instead.
