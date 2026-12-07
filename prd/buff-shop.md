# PRD: Buff Shop Online Ordering Platform

## Problem Statement

Buff Shop is a campus bookstore that sells only in person. Students must walk into the shop just to find out whether a textbook, hoodie, or lab kit is in stock, and staff track inventory on spreadsheets. There is no way for a student to reserve and buy items ahead of time, no way to know when an order is ready, and no reliable way for staff to confirm that the person collecting an order is the person who placed it. The owner also has no quick view of revenue, best-selling items, or products that are running low, and has no means of disabling a problem account.

## Solution

A multi-page Django web application with two separate areas:

- **Customer storefront.** Students register, log in, browse and search the catalog, see live stock availability, keep a cart that persists across devices and logins, and check out online. They pay in person at pickup. Each order gets a random pickup passcode and a QR code. Customers can view their past orders, itemized receipts, and current order status.
- **Admin dashboard (staff only).** Staff manage products, categories, and stock, and move orders through a fixed status flow. They verify a customer's passcode or QR code to complete a pickup, enable or disable user accounts, and see analytics: total revenue, total order count, top 5 best-sellers, and low-stock alerts. An auto-refreshing reminder bar flags new orders and low inventory.

The application runs locally, is responsive on phone, tablet, and desktop, and is built so it can be deployed later without rework.

## User Stories

### Accounts and access

1. As a student, I want to register with a username, email, first and last name, and password, so that I can buy items online.
2. As a student, I want to enter my password twice when I register, so that a typo does not lock me out of my new account.
3. As a student, I want the system to reject weak passwords, so that my account is hard to break into.
4. As a student, I want each email address to be usable by only one account, so that my contact details are not confused with someone else's.
5. As a user, I want to log in with my username and password, so that my information and orders are protected.
6. As a user, I want to log out, so that nobody else on a shared device can use my account.
7. As a visitor who is not logged in, I want to browse and search the catalog, so that I can see what the shop carries before I create an account.
8. As a visitor who is not logged in, I want to be sent to the login page when I try to add to cart or check out, so that I understand an account is required to purchase.
9. As the owner, I want customers to be blocked from every admin page, so that only staff can change inventory, orders, and accounts.
10. As the owner, I want disabled accounts to be unable to log in, so that I can stop a problem account from placing orders.

### Catalog

11. As a customer, I want to browse all available products, so that I can see what the shop sells without visiting.
12. As a customer, I want to filter products by category, so that I can quickly narrow down to textbooks, apparel, or devices.
13. As a customer, I want to search products by keyword across name and description, ignoring upper and lower case, so that I can find a specific item fast.
14. As a customer, I want to combine a keyword search with a category filter, so that I can narrow results further.
15. As a customer, I want each product to show an "In stock", "Only N left!", or "Out of stock" badge, so that I know what I can buy before going to the store.
16. As a customer, I want sold-out products to stay visible with "Add to cart" turned off, so that I know the shop carries them and can check back later.
17. As a customer, I want to see a product photo when one exists, and a tidy placeholder when it does not, so that the catalog is easy to scan.
18. As a customer, I want to see a product's details page with its price, description, category, and availability, so that I can decide whether to buy it.

### Cart

19. As a customer, I want to add a product to my cart, so that I can buy several items in one order.
20. As a customer, I want adding a product already in my cart to increase its quantity instead of creating a duplicate line, so that my cart stays tidy.
21. As a customer, I want to change item quantities in my cart without the page reloading, so that adjusting my order is quick.
22. As a customer, I want to be unable to set a cart quantity above the available stock, so that I don't try to order more than exists.
23. As a customer, I want to remove items from my cart, so that I only buy what I need.
24. As a customer, I want to see line totals and a cart subtotal, so that I know what I will pay at pickup.
25. As a customer, I want my cart saved to my account, so that I can resume shopping after logging in again or from a different device.

### Checkout

26. As a customer, I want to place my order online without paying online, so that I can reserve my items and pay at pickup.
27. As a customer, I want checkout to confirm every item is still in stock at that moment, so that I never receive an order the store can't fill.
28. As a customer, I want the whole order rejected, with the item that fell short named, if any item no longer has enough stock, so that I am never left with a partial order I didn't agree to.
29. As a customer, I want checkout to reject items that the shop has archived since I added them, so that I don't order something that is no longer sold.
30. As a customer, I want an order confirmation page with my order number, items, total, pickup passcode, and QR code after checkout, so that I have everything I need for pickup.
31. As a customer, I want my cart emptied after a successful checkout, so that I start fresh for my next order.
32. As a customer, I want two people buying the last unit at the same moment to never both succeed, so that stock never goes negative and orders are honored.

### Order history and pickup

33. As a customer, I want a page listing my past orders with their current status, so that I know when an order is ready to pick up.
34. As a customer, I want to open an itemized receipt for any of my orders, showing the prices I paid at the time, so that I have an accurate record even if prices change later.
35. As a customer, I want to see order numbers in a readable format such as BS-0042, so that I can refer to my order easily.
36. As a customer, I want to be unable to view anyone else's orders, so that my purchases stay private.
37. As a customer, I want my order page to show my pickup passcode and QR code, so that I can show either one at the counter.
38. As a customer, I want my pickup passcode to be random and hard to guess, so that nobody else can collect my order.
39. As a customer, I want my passcode to avoid look-alike characters such as 0/O and 1/I/L, so that I can read it aloud or type it without mistakes.

### Admin: inventory

40. As an admin, I want to create new products with a name, description, category, price, stock quantity, and optional image, so that customers can see and buy them.
41. As an admin, I want to edit product details and prices, so that the catalog stays accurate.
42. As an admin, I want to restock or adjust stock quantities, so that online counts match what is on the shelves.
43. As an admin, I want to archive a discontinued product so it disappears from the catalog while its order history stays intact, so that retiring items never breaks receipts or analytics.
44. As an admin, I want to un-archive a product, so that seasonal merchandise can return without being re-entered.
45. As an admin, I want to permanently delete a product only if it has never been ordered, so that I can clean up mistakes without corrupting history.
46. As an admin, I want to filter the product list by active or archived, so that I can find any product quickly.
47. As an admin, I want to create and rename categories, so that I can organize the catalog without a developer.
48. As an admin, I want to be prevented from deleting a category that still has products, so that no product is left without a category.

### Admin: orders and pickup

49. As an admin, I want to view all customer orders, so that I can see what needs preparing.
50. As an admin, I want to filter orders by status, so that I can focus on the orders that need action.
51. As an admin, I want to advance an order one step at a time (Placed → Preparing → Ready for Pick Up), with only the next valid step offered, so that orders follow the store's process and can't skip steps.
52. As an admin, I want orders that are Picked Up or Cancelled to be final, so that completed orders can't be changed by mistake.
53. As an admin, I want to cancel an order at any point before pickup and have its items returned to stock automatically, so that inventory stays accurate.
54. As an employee, I want to type a customer's passcode, ignoring case and dashes, to look up their order, so that I can verify pickups quickly.
55. As an employee, I want to scan the customer's QR code with the store tablet's camera and land on the verification page with the code already filled in, so that pickups are fast.
56. As an employee, I want the verification page to show the order's items and the customer's full name, so that I can confirm I am handing the right items to the right person.
57. As an employee, I want an order to become Picked Up only through code verification and only while it is Ready for Pick Up, so that nobody can collect an order without the correct code.
58. As an employee, I want a clear error for a wrong code or an order that isn't ready, so that I know not to hand over items.

### Admin: users

59. As an admin, I want to view all registered users, so that I know who has accounts.
60. As an admin, I want to disable or re-enable a user's account, so that I can deal with problem accounts.

### Admin: analytics and reminders

61. As the owner, I want to see total revenue from non-cancelled orders, so that I know how the online store is performing.
62. As the owner, I want to see the total number of orders, so that I can track demand.
63. As the owner, I want to see the top 5 best-selling products by quantity sold, so that I know what to keep stocked.
64. As the owner, I want a list of products with fewer than 5 in stock, so that I can restock before they sell out.
65. As an employee, I want a reminder bar on every admin page showing how many orders are waiting in Placed and how many products are low on stock, with links to each list, so that I never miss new work.
66. As an employee, I want that reminder bar to refresh itself about every 30 seconds, so that a tablet left on one page still shows new orders.
67. As an employee, I want a reminder to disappear once I've handled it (by starting to prepare the order or restocking), so that the bar only shows outstanding work.

### Cross-cutting

68. As a user, I want the site to work well on my phone, tablet, and desktop, so that I can shop or manage the store from any device.
69. As an admin, I want the dashboard to share the storefront's look and work well on the store tablet, so that it is easy to use at the counter.
70. As a grader or new developer, I want sample data with one admin, two customers, six or more products in three categories (two of them low on stock), and five orders, one in each status, so that every feature can be demonstrated immediately.
71. As a grader or new developer, I want a README with setup steps, demo logins, and a manual test checklist, so that I can run and evaluate the app myself.

## Implementation Decisions

### Architecture

- A multi-page Django application, not a single-page app. Each core function has its own route, for example the catalog, cart, checkout, order history, and admin sections.
- Stack: Python, Django, SQLite, uv for packages and environments, Tailwind CSS with DaisyUI via django-tailwind-cli, HTMX with django-htmx for partial updates, Ruff for linting and formatting, and pytest with pytest-django and factory_boy for tests.
- The code is split into Django apps by domain: accounts (users and registration), catalog (categories and products), cart, orders (checkout, orders, and pickup codes), and dashboard (admin pages, analytics, and reminders). The exact split may be refined during planning.
- Core business rules (checkout, cancellation and restock, status changes, passcode generation and verification, analytics) live in a service or model layer separate from views, so they can be unit tested on their own.

### Authentication and access control

- A custom User model, based on Django's AbstractUser, is created before the first migration.
- The admin role is Django's built-in `is_staff` flag. There are no custom role fields and no Groups.
- Every admin-dashboard page requires a logged-in staff user. Anyone else is refused: anonymous users are redirected to log in, and logged-in customers get a Forbidden response.
- Disabled accounts (`is_active = False`) are blocked by Django's standard login.
- Login uses username and password. Registration collects a username, a unique email, first and last name, and the password twice, and applies Django's built-in password validators. No email verification.
- Cart, checkout, and order pages require login. The catalog is public.

### Routing

- The custom admin dashboard lives under `/admin/` (analytics home, products, categories, orders, users, pickup verification).
- Django's built-in admin moves to a separate, non-obvious path such as `/django-admin/` and is kept only as a developer tool.

### Data model

- **Category:** name, unique. It cannot be deleted while products reference it.
- **Product:** name, description, category, price (Decimal, USD), stock quantity (never negative), optional image, `is_active` flag for archiving, and timestamps.
  - Availability is derived from stock: "In stock" at 5 or more, "Low stock / Only N left" at 1–4, "Out of stock" at 0. The single low-stock threshold of 5 is shared by customer badges and admin alerts.
  - Archived products are hidden from the catalog and search and are rejected at checkout.
  - A product can be hard-deleted only if no order item references it. Otherwise the database protects it.
- **CartItem:** user, product, quantity. Each user/product pair is unique. There is no separate Cart model.
- **Order:** customer, status, pickup passcode (unique), total, timestamps. Statuses: Placed, Preparing, Ready for Pick Up, Picked Up, Cancelled. The customer-facing order number is shown as `BS-` plus the zero-padded ID.
- **OrderItem:** order, product reference, and a snapshot of the product name and unit price at purchase time, plus quantity. Receipts and revenue use the snapshot values.
- Product images use Django's media file handling with Pillow. Products without an image show a placeholder, and seed data uses no image files.

### Checkout

- Stock is never reserved by adding to the cart. It is deducted only at checkout.
- Checkout runs in one database transaction. For each cart line, stock is decremented with a conditional update that succeeds only if enough stock remains. If any line fails, or a product is archived, the whole transaction is rolled back and the customer sees which item was the problem.
- On success, checkout creates the Order and its OrderItem snapshots, generates the pickup passcode, calculates the total, empties the cart, and redirects to the order confirmation page.
- Cart quantity inputs are capped at current stock. Checkout re-checks stock regardless.

### Order status rules

- Allowed transitions are strictly forward: Placed → Preparing → Ready for Pick Up → Picked Up.
- Cancelled can be reached from Placed, Preparing, or Ready for Pick Up, by staff only. Customers cannot cancel.
- Picked Up and Cancelled are final.
- Cancelling returns every item's quantity to stock in the same transaction as the status change.
- Picked Up can be set only by the pickup-verification flow, and only for orders in Ready for Pick Up. The order list never offers a direct "Picked Up" button.
- Every transition is checked on the server. The interface only offers valid next steps, but the server rejects any invalid request.

### Pickup passcode and QR code

- The passcode is 8 characters from an alphabet of uppercase letters and digits without look-alike characters (0, O, 1, I, L). It is generated with Python's `secrets` module and enforced unique in the database.
- It is displayed with a separator (for example `K7P3-QX9M`). Verification ignores case, dashes, and whitespace.
- The QR code is generated on the server with the Python `qrcode` library. It encodes the absolute URL of the admin pickup-verification page with the code as a query parameter.
- The pickup-verification page accepts a code from the query string (QR scan) or a form field (typed). It shows the matching order's number, customer full name, items, and status, and lets staff confirm pickup when the order is Ready for Pick Up. If a customer scans their own QR code, they reach the admin-only page and are refused.

### Admin dashboard features

- Product list with an active/archived filter, create and edit forms (including image upload and stock adjustment), archive/un-archive, and a hard delete that is offered only when allowed.
- Category list with create, rename, and protected delete.
- Order list with a status filter, an order detail page, next-step and cancel actions, and the pickup-verification page.
- User list with an enable/disable toggle for each account.
- Analytics home: total revenue (sum of non-cancelled order totals), total order count, top 5 products by quantity sold from non-cancelled orders, and the low-stock list (active products with stock under 5).
- Reminder bar included on every admin page. It shows the count of orders in Placed and the count of low-stock products, links to the filtered lists, and refreshes itself every ~30 seconds through an HTMX polling partial. "New" means "still Placed", so no per-user read tracking is stored.

### UI and interactions

- Tailwind and DaisyUI give a responsive layout across phone, tablet, and desktop, shared by the storefront and the dashboard.
- HTMX is used for cart quantity changes and removals (updating the line and subtotal in place) and for the admin reminder bar. Everything else is ordinary page loads and form posts.
- Catalog search is a case-insensitive match on name and description, combined with an optional category filter, and covers active products only.

### Configuration and running

- The app runs locally and is ready to deploy. `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` come from environment variables loaded from a `.env` file. A committed `.env.example` documents them, and `.env` is git-ignored.
- For a demo with a real phone or tablet scanning a QR code, the dev server can run on the local network address.
- A management command creates the seed data: 1 admin, 2 customers, at least 6 products across Textbooks, Buff Apparel, and Devices (2 with stock below 5), and 5 historical orders, one in each status. The orders have consistent snapshots and stock.

### Testing

- Unit tests (pytest, pytest-django, factory_boy) cover the core checkout and inventory logic: successful checkout with stock deduction and snapshots; insufficient stock; buying exactly the last unit; rollback of a multi-item order when one item fails; archived items rejected; cart deduplication and quantity caps; cancellation restoring stock; allowed and blocked status transitions; passcode format, uniqueness, and case- and dash-insensitive matching; pickup rejected for a wrong code or an order that isn't ready; availability badge thresholds; analytics calculations; and access control (anonymous, customer, staff, disabled user).
- One end-to-end journey test with Django's test client: a customer registers or logs in, searches, adds to cart, adjusts quantity, checks out, and views the order and passcode; then a staff user advances the order to Ready for Pick Up and verifies the passcode, and the order ends as Picked Up with stock correctly reduced.
- A manual test checklist of about 10 steps in the README, using the seed accounts, so a person can walk through the same journey in a real browser.

## Out of Scope

- The AI assistant / chatbot. It may become a separate final phase if time allows.
- Online payment of any kind. Customers pay in person at pickup.
- Guest checkout.
- Customer-initiated order cancellation.
- Reserving stock when items are added to the cart, and cart expiry.
- Email sending of any kind: verification, order confirmations, or notifications.
- Real-time push notifications (WebSockets or Django Channels).
- A camera-based QR scanner built into the web page, and dedicated barcode-scanner hardware.
- Fine-grained staff permissions or multiple admin roles (such as owner vs. staff).
- Hosting or deploying to a public server.
- Browser-automation tests (for example Playwright).
- Taxes, discounts, coupons, and multiple currencies.

## Further Notes

- The two "low stock" definitions in the requirements (customer badge and admin alert) deliberately share one threshold (fewer than 5), so customers and staff always see the same thing.
- Order item snapshots of name and price are a Core Requirement. They also keep receipts and analytics correct after products are renamed, repriced, or archived.
- Order numbers are predictable (`BS-0042`). That is acceptable because customers can open only their own orders and pickup is gated by the random passcode, not the order number.
- Uploaded media is served by Django only in development. That is consistent with the local-only decision, but it would need handling before any public deployment.
- The pickup-verification logic and the catalog search are written as reusable functions, so a future chatbot phase could reuse them without changing their behavior.
- PROMPTS.md must get a session log appended only when the user explicitly asks for it, per that file's rules.
