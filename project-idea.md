We need to create a web application called Buff Shop, a campus bookstore looking to transition from in-person-only sales to an online ordering platform. Read the following interview transcript of raw business requirements from the store owner:

"Right now, students have to walk into the shop just to see if we have a textbook, hoodie, or lab kit in stock, and we track everything on spreadsheets.  I need a web application where customers can create an account, log in, and browse or search our catalog by title or category. We don’t want anonymous guest checkouts; every customer must be logged in to add items to their shopping cart and place an order. Customers won’t pay online; instead, they will pay in person when they pick up their order at the store. For the online checkout, the system just needs to verify that the items are in stock, deduct them from our inventory, and generate an order confirmation. Customers also need a page where they can view their past orders and check whether an order’s status is ‘Placed’, ‘Preparing’, ‘Ready for Pick Up’, ‘Picked Up’ or ‘Cancelled’.  To prevent mix-ups when customers come to the store to collect their items, the system should also generate a pickup verification method, such as a unique passcode or a QR code, for each order. As an optional bonus, I'd love to have a simple AI assistant on the site that lets customers search for products and look up their order status using their order number.
On my end, I need a separate Admin Dashboard that regular customers can’t access. My staff and I need to add new books or merchandise, update prices, and restock inventory quantities. We also need to view all incoming customer orders, update their status as we prepare them, and verify the customer’s passcode or QR code to mark the order as ‘Picked Up’. Also, give me a way to view registered users and enable or disable their accounts if there’s an issue. Finally, I want a simple analytics view on my dashboard showing total revenue, total number of orders, the top 5 best-selling items, and a quick alert list for any items running low on stock (say, fewer than 5 left). Show a reminder message when there is a new placed order or low inventory.
Finally, I want the platform to be user-friendly, easy to use, and secure, and if we add a chatbot, it must stay strictly focused on Buff Shop questions rather than answering unrelated queries."

Read the following requirements that I have established:

FRs:
The system shall allow users to create an account and login and out with a username and password.
The system shall allow users to browse the catalog and see which products are in stock or have low stock.
The system shall allow users to add items to their cart and checkout online.
The system shall display order status in the user’s account and generate a QR code and unique passcode that can be used to pick up their order.
The system shall allow admins to add items to the inventory and update quantities.

NFRs:
The web application will run seamlessly across devices including phone, desktop, and tablet.
Order pickup passcodes will be randomly generated to prevent unauthorized users from guessing a code and picking up an order.
Stock counts will be automatically updated as orders are placed to keep data accurate.

User Stories I established:

FR-1: As a student, I want to create an account so that I can purchase items online. As a user, I want to login with a username and password so my information is protected.

FR-2: As a user, I want to search for items in the catalog by name and sort them by category so that I can easily find what I am looking for. As a user, I want to see which items are in stock so I know what is available to me for purchase.

FR-3: As a user, I want to add items to my cart that will be saved for me when I login so I can easily resume shopping. As a user, I want to place my order online to cut down on time spent in the store.

FR-4: As a user, I want to see my order’s status so I will know when it is ready to be picked up. As a user, I want to receive a unique password or QR code so I can quickly pick up my items and know that they are safe until I arrive.

FR-5: As an admin, I want to add products to the store so that customers will know what is available and they can make online purchases. As an admin, I want to update product quantities to make sure that online quantities always match physical quantities.

NFR-1: As a user, I want to easily access the site from any of my devices. As an admin, I want to easily access the site from the store’s desktop or tablet to make inventory updates smooth.

NFR-2: As a user, I want my pickup code to be random so that nobody can guess it and pick up my order. As an employee, I want to easily scan a QR code or type in a passcode to generate order details and mark it as picked up.

NFR-3: As an admin, I want the stock quantities to automatically adjust to make inventory management easier. As a user, I want the system to prevent me from ordering out of stock items or ordering more items than are available.

Tech Stack:

- Python, Django, SQLite
- Package/environment manager: **uv**
- Tailwind CSS + DaisyUI via django-tailwind-cli
- HTMX + django-htmx for partial page updates
- Ruff (lint + format), pytest + pytest-django + factory_boy (tests)

Core Requirements:
Architecture & Routing: The application must use multi-page routing (with each core function located on its own distinct route, such as /cart or /orders) rather than being built as a single-page application (SPA). 
Authentication & Access Control:
User registration and login.
Strict role separation: unauthenticated users cannot purchase; Customer accounts cannot access /admin routes. Disabled user accounts (is_active = False) must be blocked from logging in.
Customer Portal: 
Catalog: Browse available products, filter by category, or search by keyword.
Shopping Cart: Add/remove items, adjust quantities (up to available stock), and view subtotal.
Simulated Order Submission: Convert the cart into a permanent Order, record OrderItem snapshots (capturing the price at the time of purchase), and decrement product stock quantity.
Order History and Tracking: View past orders with current status (Placed, Preparing, Ready for Pick Up, or Picked Up) and itemized receipts.
Admin Dashboard:
Inventory CRUD: Create new products, edit existing product details/prices, and adjust stock levels.
Order Management: View all customer orders, filter by status, and update order status.
User Management: View registered users and toggle their active/disabled status.
Order & Inventory Analytics: Display summary cards or simple tables/charts for:
Total Revenue (from non-cancelled orders) and Total Order Count.
Top 5 Best-Selling Products (by quantity sold).
Low-Stock Alert List (products where stock quantity < 5).

Generate fake data to simulate:
1 Admin account and 2 Customer accounts
At least 6 Buff Shop products across 3 categories (e.g., Textbooks, Buff Apparel, Devices), with 2 items intentionally set below 5 stock to demonstrate the low-stock alert.
5 historical orders in varying statuses (‘Placed’, ‘Preparing’, ‘Ready for Pick Up’, ‘Picked Up’, and ‘Cancelled’) so the Admin dashboard can display them.
Testing: 
Include unit tests for your core checkout and inventory code logic 
User testing that simulates a process of order completion performed by a customer
