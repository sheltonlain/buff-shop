"""Extra demo data for `seed --showcase`: a fuller store for video demos.

It is layered on top of the base seed in seed.py, which stays exactly what the PRD
specifies. Everything here is fixed (not random), so every showcase run looks the same.
Names are the keys: a plain `seed` rerun removes whatever this file added.
"""

from orders.models import Order

SHOWCASE_USERS = [
    # username, first, last
    ("chloe", "Chloe", "Nguyen"),
    ("diego", "Diego", "Ramirez"),
    ("emma", "Emma", "Wilson"),
    ("farah", "Farah", "Khan"),
    ("grace", "Grace", "Lee"),
    ("henry", "Henry", "Brooks"),
]

# Shows the "disabled account cannot log in" story; re-enable him from /admin/users/.
DISABLED_USERS = {"henry"}

SHOWCASE_PRODUCTS = {
    # category: [(name, price, stock, description), ...]
    # Stock is what is left on the shelf after the orders below.
    "Textbooks": [
        (
            "Organic Chemistry",
            "214.50",
            7,
            "Required text for CHEM 3311 and 3331. Comes with a molecular model set.",
        ),
        (
            "Principles of Microeconomics",
            "142.00",
            9,
            "Covers ECON 2010. Paperback, 8th edition.",
        ),
    ],
    "Buff Apparel": [
        (
            "Buff Sweatpants",
            "44.99",
            18,
            "Fleece joggers in heather grey with a small gold Buff logo on the leg.",
        ),
    ],
    "Devices": [
        (
            "Wireless Earbuds",
            "59.99",
            1,  # the last unit: buy it on camera and watch it sell out
            "Bluetooth earbuds with a charging case and up to 24 hours of battery.",
        ),
        (
            "Portable Power Bank",
            "34.99",
            11,  # never ordered, so staff can delete it
            "10,000 mAh power bank with USB-C and USB-A ports.",
        ),
    ],
    "School Supplies": [
        ("Buff Gel Pen", "2.99", 80, "Smooth black gel pen with the Buff logo on the barrel."),
        (
            "Spiral Notebook 3-Pack",
            "11.99",
            35,
            "Three college-ruled, 100-sheet notebooks in maroon, gold, and black.",
        ),
        (
            "Academic Planner 2026-27",
            "16.50",
            8,
            "Week-at-a-glance planner with the campus academic calendar printed inside.",
        ),
        (
            "Highlighter Set",
            "5.99",
            50,  # never ordered
            "Six chisel-tip highlighters in assorted colors.",
        ),
    ],
    "Dorm & Gifts": [
        ("Buff Ceramic Mug", "14.99", 20, "16 oz maroon mug with the gold Buff logo."),
        (
            "Buff Insulated Water Bottle",
            "27.99",
            0,  # sold out
            "Stainless steel bottle that keeps drinks cold for 24 hours.",
        ),
        ("Buff Lanyard", "6.99", 45, "Maroon lanyard with a detachable ID-card clip."),
        (
            "Buff Fleece Blanket",
            "39.99",
            9,  # never ordered
            "Soft 50 x 60 inch throw blanket in maroon and gold.",
        ),
    ],
    "Lab & Studio": [
        (
            "Lab Safety Goggles",
            "12.50",
            3,  # low stock
            "Anti-fog splash goggles that meet campus chemistry lab requirements.",
        ),
        ("Lab Coat", "32.00", 14, "White cotton-blend lab coat with three pockets."),
        (
            "Lab Notebook",
            "9.99",
            22,
            "Carbonless duplicate-page notebook for chemistry and biology labs.",
        ),
        (
            "Drafting & Drawing Kit",
            "48.00",
            7,  # never ordered
            "Compass, scales, triangles, and pencils for architecture and studio art courses.",
        ),
    ],
}

S = Order.Status

# Added after the base seed's five orders, oldest first, over the last 30 days.
# Picked so the top 5 best-sellers have no ties, a few orders are cancelled
# (left out of revenue), and the reminder bar has several Placed orders.
SHOWCASE_ORDERS = [
    # (username, status, days ago, [(product name, quantity), ...])
    ("chloe", S.PICKED_UP, 29, [("Calculus: Early Transcendentals", 1), ("Buff Gel Pen", 4)]),
    ("diego", S.PICKED_UP, 27, [("Buff Logo Tee", 2), ("Buff Ceramic Mug", 1)]),
    ("emma", S.PICKED_UP, 26, [("Buff Classic Hoodie", 1), ("Buff Lanyard", 1)]),
    (
        "henry",
        S.PICKED_UP,
        25,
        [("Organic Chemistry", 1), ("Lab Safety Goggles", 1), ("Lab Coat", 1)],
    ),
    ("farah", S.PICKED_UP, 23, [("Buff Gel Pen", 6), ("Spiral Notebook 3-Pack", 3)]),
    ("grace", S.PICKED_UP, 22, [("Buff Logo Tee", 1), ("Buff Classic Hoodie", 1)]),
    ("ben", S.PICKED_UP, 20, [("Principles of Microeconomics", 1), ("Buff Gel Pen", 2)]),
    ("chloe", S.CANCELLED, 19, [("Graphing Calculator", 1)]),
    ("diego", S.PICKED_UP, 18, [("Buff Ceramic Mug", 2), ("Buff Insulated Water Bottle", 1)]),
    ("emma", S.PICKED_UP, 17, [("Buff Logo Tee", 3)]),
    (
        "alice",
        S.PICKED_UP,
        15,
        [("Spiral Notebook 3-Pack", 1), ("Academic Planner 2026-27", 1)],
    ),
    ("farah", S.PICKED_UP, 14, [("Lab Coat", 1), ("Lab Notebook", 2)]),
    ("grace", S.CANCELLED, 13, [("Organic Chemistry", 1)]),
    ("chloe", S.PICKED_UP, 12, [("Buff Classic Hoodie", 2), ("Buff Sweatpants", 1)]),
    ("diego", S.PICKED_UP, 11, [("Buff Insulated Water Bottle", 2), ("Buff Lanyard", 2)]),
    ("emma", S.PICKED_UP, 10, [("Buff Gel Pen", 3), ("Lab Notebook", 1)]),
    ("farah", S.PICKED_UP, 8, [("Buff Logo Tee", 2), ("Buff Ceramic Mug", 1)]),
    (
        "grace",
        S.PICKED_UP,
        7,
        [("Principles of Microeconomics", 1), ("Academic Planner 2026-27", 1)],
    ),
    ("ben", S.PICKED_UP, 5, [("Buff Sweatpants", 1), ("Buff Logo Tee", 1)]),
    (
        "chloe",
        S.PICKED_UP,
        4,
        [
            ("Calculus: Early Transcendentals", 1),
            ("Spiral Notebook 3-Pack", 1),
            ("Buff Classic Hoodie", 1),
        ],
    ),
    ("diego", S.CANCELLED, 4, [("Buff Sweatpants", 2)]),
    ("emma", S.READY, 2, [("Buff Classic Hoodie", 2), ("Buff Ceramic Mug", 1)]),
    ("farah", S.PREPARING, 1, [("Lab Safety Goggles", 1), ("Lab Coat", 1)]),
    ("grace", S.PLACED, 0, [("Buff Gel Pen", 2), ("Lab Notebook", 1)]),
    ("chloe", S.PLACED, 0, [("Organic Chemistry", 1), ("Buff Ceramic Mug", 1)]),
    (
        "diego",
        S.PLACED,
        0,
        [("Buff Logo Tee", 1), ("Buff Insulated Water Bottle", 1), ("Buff Classic Hoodie", 1)],
    ),
]
