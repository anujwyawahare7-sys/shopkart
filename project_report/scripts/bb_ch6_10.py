"""Chapters 6-10."""
from pathlib import Path

import docx_helpers as H
from bb_common import N, ROOT, bl, chapter, fig, h2, h3, p, placeholder, ref, shot, tab
from diagrams import TABLES

# ------------------------------------------------------------------ Chapter 6
DESC = {
    "users": {
        "id": "Unique user identifier", "email": "Login e-mail address", "password_hash": "bcrypt hash of the password",
        "full_name": "User's full name", "phone": "10-digit mobile number", "role": "customer, seller or admin",
        "store_name": "Store name (sellers)", "address_line": "Profile address", "city": "City", "state": "State",
        "pincode": "6-digit PIN code", "wallet_balance": "Current wallet balance (\u2265 0)",
        "is_active": "Account enabled flag", "created_at": "Creation time", "updated_at": "Last update time"},
    "addresses": {
        "id": "Unique address identifier", "user_id": "Owner (users.id)", "label": "Label such as Home or Office",
        "full_name": "Recipient name", "phone": "Recipient mobile number", "address_line": "House, street, area",
        "city": "City", "state": "State", "pincode": "6-digit PIN code", "is_default": "Default address flag",
        "created_at / updated_at": "Audit timestamps"},
    "wallet_transactions": {
        "id": "Unique transaction identifier", "user_id": "Wallet owner (users.id)", "type": "credit or debit",
        "amount": "Transaction amount", "balance_after": "Balance after the transaction",
        "description": "Human-readable description", "reference": "Related order, return or payment reference",
        "created_at": "Transaction time"},
    "notifications": {
        "id": "Unique notification identifier", "user_id": "Recipient (users.id)",
        "type": "order, wallet, product or system", "title": "Short title", "message": "Notification text",
        "link": "In-app link to the related page", "is_read": "Read flag", "created_at": "Creation time"},
    "wishlist_items": {
        "id": "Unique identifier", "user_id": "Customer (users.id)", "product_id": "Saved product (products.id)",
        "created_at": "Time added"},
    "cart_items": {
        "id": "Unique identifier", "user_id": "Customer (users.id)", "product_id": "Product (products.id)",
        "quantity": "Quantity (> 0)", "created_at / updated_at": "Audit timestamps"},
    "products": {
        "id": "Unique product identifier", "seller_id": "Owning seller (users.id)", "name": "Product name",
        "description": "Product description", "category": "One of nine categories", "price": "Unit price (> 0)",
        "stock": "Units available (\u2265 0)", "image_url": "Uploaded image path or external URL",
        "is_active": "Visible in store (false = hidden / soft-deleted)", "is_blocked": "Blocked by administrator",
        "rating_avg": "Average review rating", "rating_count": "Number of reviews",
        "created_at / updated_at": "Audit timestamps"},
    "reviews": {
        "id": "Unique review identifier", "product_id": "Reviewed product (products.id)",
        "user_id": "Reviewer (users.id)", "rating": "Star rating between 1 and 5", "title": "Review title",
        "comment": "Review text", "created_at / updated_at": "Audit timestamps"},
    "coupons": {
        "id": "Unique coupon identifier", "code": "Coupon code (upper case)", "description": "Coupon description",
        "discount_type": "percent or flat", "value": "Percentage or flat amount (> 0)",
        "max_discount": "Cap for percentage discounts", "min_order_amount": "Minimum cart subtotal",
        "expires_at": "Expiry time", "usage_limit": "Total uses allowed", "per_user_limit": "Uses allowed per customer",
        "used_count": "Times used (\u2265 0)", "is_active": "Enabled flag", "created_at / updated_at": "Audit timestamps"},
    "orders": {
        "id": "Order number", "buyer_id": "Customer (users.id)", "status": "placed, processing, completed, cancelled",
        "total_amount": "Amount payable after discount", "refunded_amount": "Total refunded so far",
        "shipping_name": "Recipient name", "shipping_phone": "Recipient mobile",
        "shipping_address": "Full delivery address", "payment_method": "wallet, upi, card, netbanking, cod",
        "payment_status": "pending, paid, partially_refunded, refunded, cancelled",
        "payment_summary": "Masked payment description", "payment_reference": "Gateway reference (pay_...)",
        "coupon_code": "Applied coupon", "discount_amount": "Coupon discount", "created_at / updated_at": "Audit timestamps"},
    "order_items": {
        "id": "Unique item identifier", "order_id": "Parent order (orders.id)",
        "product_id": "Product (products.id); set NULL if product removed", "seller_id": "Fulfilling seller (users.id)",
        "product_name": "Snapshot of product name", "product_image_url": "Snapshot of image",
        "unit_price": "Snapshot of unit price", "quantity": "Quantity (> 0)", "subtotal": "unit_price \u00d7 quantity",
        "discount": "Share of coupon discount", "status": "placed, shipped, delivered, cancelled, returned",
        "delivered_at": "Delivery time (starts return window)", "updated_at": "Last update time"},
    "order_events": {
        "id": "Unique event identifier", "order_id": "Order (orders.id)", "order_item_id": "Related item, if any",
        "status": "Event type (placed, shipped, delivered, ...)", "message": "Timeline text", "created_at": "Event time"},
    "return_requests": {
        "id": "Unique return identifier", "order_item_id": "Returned item (unique)", "order_id": "Order (orders.id)",
        "buyer_id": "Customer (users.id)", "seller_id": "Seller (users.id)",
        "reason": "damaged, wrong_item, not_as_described, quality, no_longer_needed, other",
        "comment": "Buyer's comment", "status": "requested, approved, rejected", "seller_note": "Reason for rejection",
        "refund_amount": "Amount refundable (item net amount)", "resolved_at": "Decision time",
        "created_at / updated_at": "Audit timestamps"},
}
NULLABLE = {
    ("users", c) for c in ("phone", "store_name", "address_line", "city", "state", "pincode")
} | {("products", "image_url"), ("orders", "payment_summary"), ("orders", "payment_reference"),
     ("orders", "coupon_code"), ("order_items", "product_id"), ("order_items", "product_image_url"),
     ("order_items", "delivered_at"), ("wallet_transactions", "reference"), ("notifications", "link"),
     ("reviews", "title"), ("coupons", "max_discount"), ("coupons", "expires_at"), ("coupons", "usage_limit"),
     ("order_events", "order_item_id"), ("return_requests", "seller_note"), ("return_requests", "resolved_at")}
TABLE_PURPOSE = {
    "users": "Stores all accounts (customers, sellers and administrators) and their wallet balance.",
    "addresses": "Saved delivery addresses of customers (maximum 10 per user).",
    "wallet_transactions": "Ledger of every wallet credit and debit with running balance.",
    "notifications": "In-app notifications for users.",
    "wishlist_items": "Products saved by customers for later.",
    "cart_items": "Current shopping cart lines of customers.",
    "products": "Product catalogue maintained by sellers.",
    "reviews": "Ratings and reviews written by verified buyers.",
    "coupons": "Discount coupons created by the administrator.",
    "orders": "Customer orders with shipping, payment and refund information.",
    "order_items": "Individual lines of an order, each fulfilled by one seller.",
    "order_events": "Timeline entries of an order.",
    "return_requests": "Return requests raised for delivered items.",
}
ORDER = ["users", "products", "cart_items", "wishlist_items", "addresses", "coupons", "orders", "order_items",
         "order_events", "return_requests", "reviews", "wallet_transactions", "notifications"]


def _dd_rows(t):
    rows = []
    for spec in TABLES[t]:
        parts = spec.split(" ")
        if spec.startswith("created_at / updated_at"):
            name, typ, keys = "created_at / updated_at", "DATETIME", []
        else:
            name, typ, keys = parts[0], parts[1], parts[2:]
        if typ == "ENUM":
            typ = "VARCHAR (enum)"
        cons = []
        if "PK" in keys:
            cons.append("PK")
        if "FK" in keys:
            cons.append("FK")
        if "UQ" in keys:
            cons.append("UNIQUE")
        if "PK" not in keys:
            cons.append("NULL" if (t, name) in NULLABLE else "NOT NULL")
        typ = typ.replace("(1-5)", "")
        rows.append([name, typ, ", ".join(cons), DESC[t].get(name, "")])
    return rows


def ch6(doc):
    chapter(doc, 6, "Database Design and Data Dictionary")
    h2(doc, "6.1 Database Overview")
    p(doc, "ShopKart uses an SQLite relational database accessed through SQLAlchemy 2.0. The schema consists of 13 "
           "tables. On every connection the application enables foreign key enforcement (PRAGMA foreign_keys=ON) "
           "and write-ahead logging (PRAGMA journal_mode=WAL), which allows readers to proceed while a write is in "
           "progress. All monetary values are stored as NUMERIC(12,2) and handled as Python Decimal values to "
           "avoid floating-point rounding errors. Timestamps are stored in UTC and displayed in Indian Standard "
           "Time.")
    tab(doc, 6, "Database tables", ["Table", "Purpose"], [[t, TABLE_PURPOSE[t]] for t in ORDER], widths=[1.7, 4.0])

    h2(doc, "6.2 Entity Relationship Diagram")
    cap = fig(doc, 6, "fig_er.png", "Entity relationship diagram")
    p(doc, f"{ref(cap)} shows the entities and the cardinality of their relationships. The central entity USER "
           "takes part in most relationships; its role determines whether it acts as a buyer, seller or "
           "administrator.")
    tab(doc, 6, "Relationships between entities", ["Relationship", "Cardinality", "Description"], [
        ["User - Product", "1 : N", "A seller lists many products"],
        ["User - Order", "1 : N", "A customer places many orders"],
        ["Order - OrderItem", "1 : N", "An order contains one or more items"],
        ["Product - OrderItem", "1 : N", "A product appears in many order items (SET NULL on delete)"],
        ["User (seller) - OrderItem", "1 : N", "Each item is fulfilled by one seller"],
        ["Order - OrderEvent", "1 : N", "An order has a timeline of events"],
        ["OrderItem - ReturnRequest", "1 : 0..1", "An item can have at most one return request"],
        ["User - CartItem - Product", "M : N", "Resolved by cart_items with unique (user, product)"],
        ["User - WishlistItem - Product", "M : N", "Resolved by wishlist_items with unique (user, product)"],
        ["User - Review - Product", "M : N", "One review per user per product"],
        ["User - Address", "1 : N", "Up to 10 addresses per customer"],
        ["User - WalletTransaction", "1 : N", "Ledger entries of a user's wallet"],
        ["User - Notification", "1 : N", "Notifications received by a user"],
        ["Coupon - Order", "1 : N", "Referenced by coupon code in orders"],
    ], widths=[1.9, 0.9, 2.9])

    h2(doc, "6.3 Database Relationship (Schema) Diagram")
    cap = fig(doc, 6, "fig_db_relationship.png", "Database relationship diagram (physical schema)")
    p(doc, f"{ref(cap)} shows the physical tables with their columns, primary keys and foreign keys.")

    h2(doc, "6.4 Normalisation")
    p(doc, "The schema is in Third Normal Form (3NF) for its operational data. Every table has a single-column "
           "surrogate primary key, all attributes are atomic (1NF), there are no partial dependencies on a "
           "composite key (2NF), and non-key attributes depend only on the key (3NF). Many-to-many relationships "
           "(cart, wishlist, reviews) are resolved through associative tables with composite unique constraints.")
    p(doc, "Two deliberate, documented denormalisations exist. First, order_items stores a snapshot of the product "
           "name, image and unit price at the time of purchase so that invoices and order history remain correct "
           "even if the seller later edits or removes the product. Second, products stores rating_avg and "
           "rating_count, which are recalculated whenever a review changes, so that listings can be sorted by "
           "rating without aggregating reviews on every request. Similarly users.wallet_balance is a running "
           "balance whose history is kept in wallet_transactions.")

    h2(doc, "6.5 Integrity Constraints")
    tab(doc, 6, "Check, unique and referential constraints", ["Table", "Constraint", "Rule"], [
        ["users", "CHECK", "wallet_balance >= 0"], ["users", "UNIQUE", "email"],
        ["products", "CHECK", "stock >= 0; price > 0"],
        ["cart_items", "CHECK / UNIQUE", "quantity > 0; (user_id, product_id)"],
        ["order_items", "CHECK", "quantity > 0"],
        ["reviews", "CHECK / UNIQUE", "rating BETWEEN 1 AND 5; (product_id, user_id)"],
        ["wishlist_items", "UNIQUE", "(user_id, product_id)"],
        ["coupons", "CHECK / UNIQUE", "value > 0; used_count >= 0; code"],
        ["return_requests", "UNIQUE", "order_item_id"],
        ["All child tables", "FOREIGN KEY", "ON DELETE CASCADE, except order_items.product_id which is ON DELETE "
                                            "SET NULL"],
    ], widths=[1.4, 1.3, 3.0])

    h2(doc, "6.6 Enumerated Values")
    tab(doc, 6, "Enumerations", ["Enumeration", "Values"], [
        ["UserRole", "customer, seller, admin"],
        ["PaymentMethod", "wallet, upi, card, netbanking, cod"],
        ["PaymentStatus", "pending, paid, partially_refunded, refunded, cancelled"],
        ["OrderStatus", "placed, processing, completed, cancelled"],
        ["ItemStatus", "placed, shipped, delivered, cancelled, returned"],
        ["ReturnStatus", "requested, approved, rejected"],
        ["DiscountType", "percent, flat"],
        ["TransactionType", "credit, debit"],
        ["NotificationType", "order, wallet, product, system"],
        ["Category", "Electronics, Fashion, Home & Kitchen, Books, Beauty, Sports, Toys, Grocery, Other"],
    ], widths=[1.6, 4.1])

    h2(doc, "6.7 Data Dictionary")
    p(doc, "The following tables describe every column of every table. PK denotes primary key, FK foreign key; "
           "NOT NULL columns are mandatory.")
    for t in ORDER:
        tab(doc, 6, f"Data dictionary - {t}", ["Field", "Data type", "Constraints", "Description"], _dd_rows(t),
            widths=[1.45, 1.25, 1.05, 2.0])

    h2(doc, "6.8 Transactions and Concurrency Control")
    bl(doc, [
        "Each API request uses its own database session; operations that change several tables (checkout, "
        "cancellation, return approval, wallet top-up, administrator cancellation) commit once at the end and roll "
        "back completely on any error.",
        "Stock, wallet balance and coupon usage are changed with conditional UPDATE statements "
        "(for example UPDATE products SET stock = stock - :q WHERE id = :id AND stock >= :q), so two concurrent "
        "requests cannot both consume the last unit or overdraw a wallet.",
        "Status changes of order items and return requests are applied only if the status is still the one "
        "that was read; otherwise the request fails with HTTP 409 and the user is asked to refresh.",
        "Refunded amounts are incremented on the database side to avoid lost updates.",
    ])


# ------------------------------------------------------------------ Chapter 7
AUTO_TESTS = [
    ("test_auth", "Authentication", [
        ("signup_login_and_role_check", "Sign-up gives \u20b910,000 welcome balance; login succeeds; wrong role 403; "
         "wrong password 401; duplicate e-mail (any case) 409"),
        ("seller_requires_store_name", "Seller sign-up without a store name returns 422"),
        ("role_protection", "Customer gets 403 on seller API, seller gets 403 on cart, anonymous gets 401"),
        ("profile_update_and_password_change", "Profile update succeeds; invalid PIN code 422; login works with the "
         "changed password"),
    ]),
    ("test_shop", "Catalogue, checkout and fulfilment", [
        ("product_listing_and_search", "Keyword search returns the product with seller name; '%' matches nothing "
         "(wildcards escaped)"),
        ("create_product_image_url_variants", "Empty image URL stored as none, path trimmed; over-long and "
         "javascript: URLs return 422"),
        ("checkout_reduces_stock_debits_wallet_and_notifies", "Cart limited by stock (409); checkout reduces stock, "
         "debits wallet, clears cart, notifies buyer and seller"),
        ("insufficient_balance_rolls_back", "402 leaves stock, wallet and orders unchanged; succeeds after top-up"),
        ("cancel_order_refunds_and_restores_stock", "Cancellation refunds wallet and restores stock; second "
         "cancellation 409"),
        ("seller_fulfilment_flow", "Deliver before ship 409; ship and deliver succeed; seller credited and "
         "notified"),
        ("seller_cancels_item_refunds_buyer", "Seller cancellation refunds buyer, cancels order, restores stock"),
        ("seller_cannot_edit_others_products", "Editing another seller's product returns 404"),
        ("soft_delete_hides_product", "Deleted product returns 404 publicly but stays in seller's list"),
        ("image_upload_validation", "Non-image bytes return 400; valid PNG returns 201 and is served"),
        ("notifications_mark_read", "Unread notifications exist; mark-all-read makes unread count zero"),
    ]),
    ("test_payments_admin", "Payments and administration", [
        ("card_checkout_does_not_touch_wallet", "Card checkout 201 with Visa summary; card number/CVV not exposed; "
         "wallet unchanged"),
        ("upi_and_netbanking_checkout", "UPI and net-banking checkouts return 201 with formatted summaries"),
        ("declined_card_rolls_back", "Declined card and fail@ UPI return 402; stock, cart and orders unchanged"),
        ("invalid_payment_details_rejected", "Bad Luhn, expiry, CVV, UPI ID, bank or method return 422"),
        ("cod_flow", "COD order placed; on delivery payment becomes paid and seller is credited"),
        ("cod_cancel_and_limit", "COD cancellation refunds nothing and restores stock; COD above limit 400"),
        ("card_refund_goes_to_card_not_wallet", "Card order refund recorded to the card; wallet unchanged"),
        ("topup_via_card_and_decline", "Card top-up credits wallet; declined card 402; COD top-up 422"),
        ("admin_signup_is_rejected", "Sign-up with role admin returns 422"),
        ("admin_endpoints_require_admin", "Customer/seller get 403 and anonymous gets 401 on admin endpoints"),
        ("admin_login_requires_admin_tab", "Admin logging in through the customer tab gets 403"),
        ("admin_stats_and_lists", "Statistics totals, payment counts and list filters are correct"),
        ("admin_deactivates_seller", "Deactivated seller cannot log in, products hidden; reactivation restores "
         "login"),
        ("admin_cannot_modify_admins", "Deactivating another administrator returns 403"),
        ("admin_blocks_product", "Blocked product hidden and not addable to cart; seller notified with reason; "
         "unblock restores"),
        ("admin_cancels_order_and_adjusts_wallet", "Admin cancel refunds and restocks; repeat 409; credit works; "
         "excess debit rejected"),
        ("admin_broadcast", "Broadcast to customers reaches only customers, not sellers"),
    ]),
    ("test_advanced", "Reviews, wishlist, addresses, coupons, returns, analytics", [
        ("reviews_require_delivery_and_update_rating", "Review needs delivery; one review per user; rating "
         "updated; delete clears it"),
        ("review_validation_and_sellers_cannot_review", "Rating 6 returns 422; seller 403; unknown product 404"),
        ("sort_by_rating", "Sort by rating lists the highest-rated product first"),
        ("wishlist", "Duplicate add is idempotent; inactive products hidden; removal clears ids"),
        ("address_book_defaults", "Default promotion and reassignment; invalid PIN 422; other user's address "
         "404"),
        ("address_limit", "Tenth address accepted; eleventh returns 400 'up to 10'"),
        ("coupon_checkout_and_refund", "Code normalised; quote equals checkout total; reuse refused; cancellation "
         "refund"),
        ("coupon_rules", "Below-minimum, exhausted, deactivated and expired coupons return exact messages"),
        ("coupon_admin_validation", "Invalid coupon definitions 422; duplicate code 409; non-admin 403"),
        ("flat_coupon_never_makes_order_free", "\u20b9100 flat coupon on \u20b950 item: buyer pays \u20b91.00"),
        ("timeline_and_return_approval", "Timeline recorded; early/duplicate returns refused; approval refunds and "
         "restocks"),
        ("return_rejection_and_window", "Rejected return stays delivered; return 8 days after delivery 409"),
        ("cod_return_refunds_to_wallet_and_needs_seller_balance", "Low seller balance blocks approval (409); COD "
         "refund goes to buyer wallet"),
        ("returns_are_scoped_to_seller", "Other seller sees no returns and gets 404; other buyer gets 404"),
        ("seller_analytics", "7-day units, orders, revenue, top product, low stock and rating; invalid range 422"),
    ]),
]

SYSTEM_TESTS = [
    ["ST-01", "Seller uploads product images through the product form", "Images stored and shown on product cards",
     "As expected"],
    ["ST-02", "Second seller signs up with store name and adds two products", "Products visible in catalogue",
     "As expected"],
    ["ST-03", "Customer saves Home and Office addresses, marks Home as default", "Both listed; Home marked "
     "Default", "As expected"],
    ["ST-04", "Customer adds \u20b92,000 to wallet via UPI", "Balance increased; transaction and notification shown",
     "As expected"],
    ["ST-05", "Wallet checkout with coupon WELCOME10 (two items)", "Discount applied; wallet debited; order placed",
     "As expected"],
    ["ST-06", "Card checkout (Visa test card)", "Paid via 'Visa \u2022\u2022\u2022\u2022 1111'; wallet unchanged",
     "As expected"],
    ["ST-07", "UPI checkout for a high-value item", "Order paid via UPI", "As expected"],
    ["ST-08", "COD checkout (two products)", "Order placed with payment pending", "As expected"],
    ["ST-09", "Net banking checkout (HDFC) then customer cancels", "Order cancelled; refund to original method",
     "As expected"],
    ["ST-10", "Second customer pays by Mastercard with FLAT150", "\u20b9150 discount applied", "As expected"],
    ["ST-11", "Seller ships and delivers items", "Timeline updated; seller wallet credited; buyer notified",
     "As expected"],
    ["ST-12", "Verified buyers write reviews", "Average rating and review count updated", "As expected"],
    ["ST-13", "Customer requests return (damaged); seller approves", "Item returned; \u20b9541.90 refunded to wallet",
     "As expected"],
    ["ST-14", "Second customer requests return (not as described)", "Appears as pending in seller returns",
     "As expected"],
    ["ST-15", "Administrator creates coupon FESTIVE20 and broadcasts announcement", "Coupon listed; all users "
     "notified", "As expected"],
    ["ST-16", "Administrator dashboard after the above activity", "Gross sales, refunds, discounts and COD "
     "pending shown", "As expected"],
    ["ST-17", "Search 'Electronics' category filter on home page", "Only matching products listed", "As expected"],
    ["ST-18", "Open an unknown URL", "Custom 'Page not found' page", "As expected"],
    ["ST-19", "Open the site at a mobile viewport (390 \u00d7 844)", "Layout adapts to the small screen", "As expected"],
]


def ch7(doc):
    chapter(doc, 7, "Software Testing and Test Cases")
    h2(doc, "7.1 Testing Strategy")
    p(doc, "Testing was carried out at two levels. **Automated API tests** written with pytest exercise every "
           "business rule through real HTTP requests to the FastAPI application using its TestClient. **System "
           "(end-to-end) tests** were performed on a running instance of the complete application (React front "
           "end, FastAPI back end and SQLite database) by carrying out realistic user journeys for all three "
           "roles and verifying the results in the user interface; the screenshots in Chapter 8 were captured "
           "from these runs.")
    bl(doc, [
        "**Unit/integration level:** service functions such as stock reservation, wallet debit, coupon calculation "
        "and refunds are verified indirectly through the API, together with validation and database constraints.",
        "**Black-box testing:** expected outputs are derived from the requirements (for example a declined card "
        "must return HTTP 402 and must not create an order).",
        "**Negative testing:** invalid inputs, wrong roles, exceeded limits and conflicting actions are checked.",
        "**Regression testing:** the full suite is run after every change.",
    ])

    h2(doc, "7.2 Test Environment")
    tab(doc, 7, "Test environment", ["Item", "Details"], [
        ["Operating system", "Windows (win32)"], ["Python", "3.12.10"], ["Test framework", "pytest 8.3.4"],
        ["HTTP client", "FastAPI TestClient (httpx 0.28.1)"],
        ["Database", "Temporary SQLite file, dropped and recreated before every test"],
        ["Configuration", "Rate limit raised to 1000/min for tests; welcome balance \u20b910,000; temporary upload "
                          "directory"],
        ["Command", "pytest -v (from the backend folder)"],
    ], widths=[1.6, 4.1])

    h2(doc, "7.3 Automated Test Cases")
    p(doc, "The automated suite contains 47 test cases in four files. Each test creates its own users and data, "
           "so tests are independent. The tables below list every test case with its purpose and result.")
    n = 0
    for file, area, tests in AUTO_TESTS:
        rows = []
        for name, desc in tests:
            n += 1
            rows.append([f"TC-{n:02d}", f"test_{name}", desc, "Pass"])
        tab(doc, 7, f"Automated test cases - {file}.py ({area})", ["ID", "Test function", "Scenario / expected "
                                                                                          "behaviour", "Result"],
            rows, widths=[0.55, 2.25, 2.35, 0.55])

    h2(doc, "7.4 Validation Test Cases")
    tab(doc, 7, "Input validation test cases", ["ID", "Input", "Expected result", "Result"], [
        ["VT-01", "Sign-up with an already registered e-mail in different letter case", "HTTP 409", "Pass"],
        ["VT-02", "Seller sign-up without store name", "HTTP 422", "Pass"],
        ["VT-03", "Sign-up with role admin", "HTTP 422", "Pass"],
        ["VT-04", "Profile PIN code '12'", "HTTP 422", "Pass"],
        ["VT-05", "Card number failing the Luhn check (4242 4242 4242 4241)", "HTTP 422", "Pass"],
        ["VT-06", "Card 4000 0000 0000 0002", "HTTP 402, message contains 'declined'", "Pass"],
        ["VT-07", "UPI ID beginning with fail@", "HTTP 402", "Pass"],
        ["VT-08", "COD order above \u20b950,000", "HTTP 400, message mentions Cash on Delivery", "Pass"],
        ["VT-09", "Upload of bytes that are not an image", "HTTP 400", "Pass"],
        ["VT-10", "Product image URL 'javascript:alert(1)'", "HTTP 422", "Pass"],
        ["VT-11", "Cart quantity greater than available stock", "HTTP 409", "Pass"],
        ["VT-12", "Review rating of 6", "HTTP 422", "Pass"],
        ["VT-13", "Return request 8 days after delivery", "HTTP 409, message mentions return window", "Pass"],
        ["VT-14", "Eleventh saved address", "HTTP 400, message 'up to 10'", "Pass"],
        ["VT-15", "Coupon on a cart below its minimum order", "HTTP 400, message mentions minimum order", "Pass"],
        ["VT-16", "Seller marks an item delivered before shipping", "HTTP 409", "Pass"],
    ], widths=[0.6, 2.2, 2.35, 0.55])
    p(doc, "These cases are exercised within the automated tests listed in Section 7.3 (test_auth, "
           "test_payments_admin, test_shop and test_advanced).", italic=True)

    h2(doc, "7.5 System Test Cases")
    p(doc, "The following end-to-end scenarios were executed on the running application with the demo accounts "
           "and verified through the user interface (see Chapter 8).")
    tab(doc, 7, "System (end-to-end) test cases", ["ID", "Scenario", "Expected result", "Actual"], SYSTEM_TESTS,
        widths=[0.55, 2.4, 2.1, 0.65])

    h2(doc, "7.6 Test Results")
    tab(doc, 7, "Summary of automated test results", ["Test file", "Test cases", "Passed", "Failed"], [
        ["test_auth.py", "4", "4", "0"], ["test_shop.py", "11", "11", "0"],
        ["test_payments_admin.py", "17", "17", "0"], ["test_advanced.py", "15", "15", "0"],
        ["**Total**", "**47**", "**47**", "**0**"],
    ], widths=[2.2, 1.1, 1.1, 1.1])
    p(doc, "All 47 automated test cases passed in 27.69 seconds. The only warning reported is a deprecation "
           "notice from a third-party testing library and does not affect the application. The console output of "
           "the test run is reproduced below.")
    out = (ROOT / "pytest_output.txt").read_text(encoding="utf-8").splitlines()
    keep = []
    for ln in out:
        if ln.startswith("platform "):
            keep.append(ln.split(" -- C:")[0])
        elif ln.startswith(("====", "collect", "configfile", "testpaths", "plugins")) or " PASSED" in ln:
            if "warnings summary" in ln:
                continue
            keep.append(ln)
    H.code_block(doc, "\n".join(keep))
    p(doc, "Figure-wise evidence of the system test cases is presented in Chapter 8.")


# ------------------------------------------------------------------ Chapter 8
def ch8(doc):
    chapter(doc, 8, "Results and Actual Website Screenshots")
    p(doc, "This chapter presents screenshots of the working application captured from a running instance loaded "
           "with demo data and the activity described in Section 7.5. Product images in the demo data are "
           "illustrative images uploaded through the seller's image upload feature. Dates shown in the screenshots "
           "are those of the machine on which the screenshots were taken.")

    h2(doc, "8.1 Public Pages")
    shot(doc, 8, "01_home.png", "Home page with search and category navigation")
    shot(doc, 8, "02_home_products.png", "Product listing with filters, sorting and wishlist buttons")
    shot(doc, 8, "03_search_filter.png", "Search results filtered by the Electronics category")
    shot(doc, 8, "04_product_detail.png", "Product detail page with rating and verified buyer reviews")
    shot(doc, 8, "05_login.png", "Customer / seller login page")
    shot(doc, 8, "06_signup.png", "Sign-up page with customer and seller options")
    shot(doc, 8, "07_admin_login.png", "Separate administrator login page")
    shot(doc, 8, "08_not_found.png", "Page not found (404) screen")

    h2(doc, "8.2 Customer Module")
    shot(doc, 8, "10_cart_checkout.png", "Cart and checkout with address, coupons and payment options")
    shot(doc, 8, "11_payment_card.png", "Card payment option with brand detection", max_h=5.0)
    shot(doc, 8, "12_payment_upi.png", "UPI payment option with UPI app shortcuts", max_h=5.0)
    shot(doc, 8, "12b_payment_netbanking.png", "Net banking payment option with bank selection", max_h=5.0)
    placeholder(doc, 8, "Simulated payment processing screen during checkout",
                "Capture the screen shown immediately after clicking 'Pay' / 'Place order' on the cart page.")
    shot(doc, 8, "13_orders.png", "My Orders page with order and payment status")
    shot(doc, 8, "14_order_detail_delivered.png", "Order detail with timeline, approved return and refund")
    shot(doc, 8, "15_order_detail_shipped.png", "Order detail of an order in processing (item shipped)")
    shot(doc, 8, "16_invoice.png", "Printable order invoice")
    shot(doc, 8, "17_wallet.png", "Customer wallet with top-up and transaction history")
    shot(doc, 8, "18_wishlist.png", "Wishlist page")
    shot(doc, 8, "19_notifications.png", "Notifications page")
    shot(doc, 8, "20_settings.png", "Settings page with profile, password change and address book")

    h2(doc, "8.3 Seller Module")
    shot(doc, 8, "30_seller_dashboard.png", "Seller dashboard with statistics and sales analytics")
    shot(doc, 8, "31_seller_products.png", "Seller product list with stock status")
    shot(doc, 8, "32_seller_product_new.png", "Add product form with image upload")
    shot(doc, 8, "33_seller_product_edit.png", "Edit product form")
    shot(doc, 8, "34_seller_orders.png", "Seller orders with fulfilment actions")
    shot(doc, 8, "35_seller_returns.png", "Seller return requests with approve / reject actions")
    shot(doc, 8, "36_seller_wallet.png", "Seller wallet showing earnings credited on delivery")

    h2(doc, "8.4 Administrator Module")
    shot(doc, 8, "40_admin_dashboard.png", "Administrator dashboard with platform statistics")
    shot(doc, 8, "41_admin_users.png", "Administrator user management")
    shot(doc, 8, "42_admin_products.png", "Administrator product moderation")
    shot(doc, 8, "43_admin_orders.png", "Administrator order management")
    shot(doc, 8, "44_admin_coupons.png", "Administrator coupon management")

    h2(doc, "8.5 Responsive Design, API Documentation and Deployment")
    shot(doc, 8, "50_mobile_home.png", "Home page on a mobile screen (390 \u00d7 844)", max_h=6.5)
    shot(doc, 8, "60_api_docs.png", "Interactive API documentation (Swagger UI) at /api/docs")
    placeholder(doc, 8, "Docker Compose deployment running",
                "Capture the terminal output of 'docker compose ps' (backend and frontend containers running) and "
                "the site opened at http://localhost.")

    h2(doc, "8.6 Discussion of Results")
    bl(doc, [
        "All three roles work end to end: customers placed orders with every payment method, sellers fulfilled "
        "items and handled returns, and the administrator monitored and managed the platform.",
        "Money movements were consistent: for example, the approved return of the yoga mat refunded \u20b9541.90 "
        "(item price minus its share of the WELCOME10 discount) to the customer's wallet, and the seller's "
        "earnings for the item were reversed.",
        "The administrator dashboard reflected the activity: gross sales of \u20b926,698.10, refunds of "
        "\u20b9740.90, coupon discounts of \u20b9350 and \u20b92,497 of cash on delivery still to be collected.",
        "Validation and security rules behaved as specified, as confirmed by the 47 passing automated tests.",
        "The layout adapts to mobile screens, and the API is self-documented through Swagger UI.",
    ])


# ------------------------------------------------------------------ Chapter 9
def ch9(doc):
    chapter(doc, 9, "Conclusion and Future Scope")
    h2(doc, "9.1 Conclusion")
    p(doc, "ShopKart successfully implements a multi-vendor e-commerce web application with separate, "
           "role-protected interfaces for customers, sellers and the administrator. The project meets its stated "
           "objectives: secure authentication with JWT and bcrypt; a searchable, filterable catalogue maintained by "
           "sellers with image upload; cart, wishlist and address book; checkout with wallet, UPI, card, net "
           "banking and cash on delivery through a simulated gateway; coupons; per-seller fulfilment with order "
           "timelines and invoices; cancellations and seven-day returns with automatic refunds to the correct "
           "destination; seller earnings and analytics; in-app notifications; and a complete administrator "
           "console.")
    p(doc, "Particular attention was paid to correctness of stock and money. Atomic conditional updates, "
           "transactional checkout, optimistic concurrency checks and database constraints ensure that stock "
           "cannot be oversold, wallets cannot become negative and refunds cannot be applied twice. The 47 "
           "automated tests, all passing, together with the end-to-end scenarios demonstrate that the system "
           "behaves as specified. The project provided practical experience of full-stack development, REST API "
           "design, relational database design, security practices, testing and containerised deployment.")

    h2(doc, "9.2 Limitations")
    bl(doc, [
        "Payments are simulated; no real money is transferred and no external gateway is integrated.",
        "SQLite allows only one writer at a time, which is adequate for a single server but limits horizontal "
        "scaling.",
        "The authentication rate limiter is held in memory per process and is not shared between multiple "
        "server instances.",
        "Notifications are in-app only and use periodic polling; there is no e-mail or SMS delivery.",
        "Schema changes are handled by a lightweight start-up routine rather than a full migration framework.",
        "The JWT is kept in browser local storage and there is no refresh-token mechanism.",
        "There is no courier integration; delivery status is updated manually by the seller.",
    ])

    h2(doc, "9.3 Future Scope")
    tab(doc, 9, "Planned enhancements (not implemented in the current version)", ["Enhancement", "Description"], [
        ["Platform commission", "Deduct a configurable commission per category or seller from earnings on "
                                "delivery and report platform revenue."],
        ["Seller payouts", "Allow sellers to withdraw wallet balance to a verified bank account with payout "
                           "requests and administrator approval."],
        ["Real payment gateway", "Integrate an RBI-authorised payment aggregator with webhooks for UPI, cards and "
                                 "net banking, and automated refunds."],
        ["AI features", "Personalised product recommendations, semantic search, review summarisation and a "
                        "customer support chatbot."],
        ["Customisation", "Store themes, banners and seller storefront pages; administrator-managed home page "
                          "content."],
        ["E-mail and SMS", "Order and OTP messages through e-mail and SMS providers; password reset by e-mail."],
        ["Scalable database", "Migrate to PostgreSQL with Alembic migrations and a shared cache/rate-limit store "
                              "such as Redis."],
        ["Logistics", "Courier integration with shipment tracking numbers and delivery estimates."],
        ["Product variants", "Sizes, colours and per-variant stock and pricing."],
        ["Mobile application", "Native or cross-platform mobile app using the existing REST API."],
        ["Real-time updates", "WebSocket-based notifications instead of polling."],
        ["Tax invoices", "GST computation and GST-compliant invoices."],
    ], widths=[1.7, 4.0])


# ------------------------------------------------------------------ Chapter 10
REFS = [
    "S. Ram\u00edrez, \u201cFastAPI Documentation,\u201d 2024. [Online]. Available: https://fastapi.tiangolo.com/",
    "Meta Open Source, \u201cReact \u2013 The library for web and native user interfaces,\u201d 2024. [Online]. "
    "Available: https://react.dev/",
    "M. Bayer, \u201cSQLAlchemy 2.0 Documentation,\u201d 2024. [Online]. Available: https://docs.sqlalchemy.org/en/20/",
    "Pydantic Services Inc., \u201cPydantic Documentation,\u201d 2024. [Online]. Available: https://docs.pydantic.dev/",
    "E. You et al., \u201cVite \u2013 Next Generation Frontend Tooling,\u201d 2024. [Online]. Available: https://vite.dev/",
    "SQLite Consortium, \u201cSQLite Documentation,\u201d 2024. [Online]. Available: https://www.sqlite.org/docs.html",
    "Docker Inc., \u201cDocker Documentation,\u201d 2024. [Online]. Available: https://docs.docker.com/",
    "H. P. Luhn, \u201cComputer for verifying numbers,\u201d U.S. Patent 2 950 048, Aug. 23, 1960.",
    "R. T. Fielding, \u201cArchitectural styles and the design of network-based software architectures,\u201d "
    "Ph.D. dissertation, Univ. of California, Irvine, CA, USA, 2000.",
    "M. Jones, J. Bradley and N. Sakimura, \u201cJSON Web Token (JWT),\u201d RFC 7519, IETF, May 2015.",
    "OWASP Foundation, \u201cOWASP Top 10: 2021,\u201d 2021. [Online]. Available: https://owasp.org/Top10/",
    "N. Provos and D. Mazi\u00e8res, \u201cA future-adaptable password scheme,\u201d in Proc. USENIX Annual "
    "Technical Conference, FREENIX Track, Monterey, CA, USA, 1999, pp. 81\u201391.",
    "I. Sommerville, *Software Engineering*, 10th ed. Boston, MA, USA: Pearson, 2016.",
    "K. C. Laudon and C. G. Traver, *E-commerce: Business, Technology, Society*. Pearson (latest edition).",
    "R. S. Pressman and B. R. Maxim, *Software Engineering: A Practitioner's Approach*, 8th ed. New York, NY, USA: "
    "McGraw-Hill, 2015.",
    "R. Elmasri and S. B. Navathe, *Fundamentals of Database Systems*, 7th ed. Boston, MA, USA: Pearson, 2016.",
    "National Payments Corporation of India, \u201cUnified Payments Interface (UPI) \u2013 Product Overview.\u201d "
    "[Online]. Available: https://www.npci.org.in/what-we-do/upi/product-overview",
    "F5 Inc., \u201cnginx documentation,\u201d 2024. [Online]. Available: https://nginx.org/en/docs/",
]

ENDPOINTS = [
    ("POST", "/api/auth/signup", "Public", "Register customer or seller"),
    ("POST", "/api/auth/login", "Public", "Login (JSON) and receive JWT"),
    ("POST", "/api/auth/token", "Public", "OAuth2 password form login (Swagger)"),
    ("GET", "/api/users/me", "Any user", "Current profile"),
    ("PATCH", "/api/users/me", "Any user", "Update profile"),
    ("POST", "/api/users/me/change-password", "Any user", "Change password"),
    ("GET", "/api/products/categories", "Public", "List categories"),
    ("GET", "/api/products", "Public", "Search / filter / sort / paginate products"),
    ("GET", "/api/products/{id}", "Public", "Product details"),
    ("GET", "/api/products/{id}/reviews", "Public", "List reviews"),
    ("GET", "/api/products/{id}/reviews/me", "Customer", "My review"),
    ("PUT", "/api/products/{id}/reviews/me", "Customer", "Create or update my review"),
    ("DELETE", "/api/products/{id}/reviews/me", "Customer", "Delete my review"),
    ("GET", "/api/seller/products", "Seller", "My products"),
    ("POST", "/api/seller/products", "Seller", "Create product"),
    ("GET", "/api/seller/products/{id}", "Seller", "My product"),
    ("PATCH", "/api/seller/products/{id}", "Seller", "Update product"),
    ("DELETE", "/api/seller/products/{id}", "Seller", "Soft delete product"),
    ("POST", "/api/seller/uploads/image", "Seller", "Upload product image"),
    ("GET", "/api/seller/orders", "Seller", "Items ordered from my store"),
    ("PATCH", "/api/seller/order-items/{id}/status", "Seller", "Ship / deliver / cancel item"),
    ("GET", "/api/seller/stats", "Seller", "Dashboard statistics"),
    ("GET", "/api/seller/analytics", "Seller", "Sales analytics (days)"),
    ("GET", "/api/seller/returns", "Seller", "Return requests"),
    ("POST", "/api/seller/returns/{id}/approve", "Seller", "Approve return"),
    ("POST", "/api/seller/returns/{id}/reject", "Seller", "Reject return with note"),
    ("GET", "/api/cart", "Customer", "View cart"),
    ("POST", "/api/cart/items", "Customer", "Add to cart"),
    ("PATCH", "/api/cart/items/{id}", "Customer", "Change quantity"),
    ("DELETE", "/api/cart/items/{id}", "Customer", "Remove item"),
    ("DELETE", "/api/cart", "Customer", "Clear cart"),
    ("GET", "/api/wishlist", "Customer", "View wishlist"),
    ("GET", "/api/wishlist/ids", "Customer", "Wishlisted product ids"),
    ("POST", "/api/wishlist", "Customer", "Add to wishlist"),
    ("DELETE", "/api/wishlist/{product_id}", "Customer", "Remove from wishlist"),
    ("GET", "/api/addresses", "Customer", "List addresses"),
    ("POST", "/api/addresses", "Customer", "Add address"),
    ("PUT", "/api/addresses/{id}", "Customer", "Update address"),
    ("DELETE", "/api/addresses/{id}", "Customer", "Delete address"),
    ("POST", "/api/addresses/{id}/default", "Customer", "Set default address"),
    ("GET", "/api/coupons", "Customer", "Live coupons"),
    ("POST", "/api/coupons/apply", "Customer", "Quote coupon for cart"),
    ("POST", "/api/orders/checkout", "Customer", "Place order"),
    ("GET", "/api/orders", "Customer", "My orders"),
    ("GET", "/api/orders/{id}", "Customer", "Order details"),
    ("POST", "/api/orders/{id}/cancel", "Customer", "Cancel order"),
    ("POST", "/api/orders/{oid}/items/{iid}/return", "Customer", "Request return"),
    ("GET", "/api/wallet", "Any user", "Balance and transactions"),
    ("POST", "/api/wallet/topup", "Customer", "Add money"),
    ("GET", "/api/notifications", "Any user", "List notifications"),
    ("GET", "/api/notifications/unread-count", "Any user", "Unread count"),
    ("POST", "/api/notifications/{id}/read", "Any user", "Mark as read"),
    ("POST", "/api/notifications/read-all", "Any user", "Mark all as read"),
    ("GET", "/api/admin/stats", "Admin", "Platform statistics"),
    ("GET", "/api/admin/users", "Admin", "List users"),
    ("PATCH", "/api/admin/users/{id}", "Admin", "Activate / deactivate user"),
    ("POST", "/api/admin/users/{id}/wallet", "Admin", "Credit / debit wallet"),
    ("GET", "/api/admin/products", "Admin", "List products"),
    ("PATCH", "/api/admin/products/{id}", "Admin", "Block / unblock product"),
    ("GET", "/api/admin/orders", "Admin", "List orders"),
    ("GET", "/api/admin/orders/{id}", "Admin", "Order details"),
    ("POST", "/api/admin/orders/{id}/cancel", "Admin", "Cancel undelivered items"),
    ("GET", "/api/admin/coupons", "Admin", "List coupons"),
    ("POST", "/api/admin/coupons", "Admin", "Create coupon"),
    ("PATCH", "/api/admin/coupons/{id}", "Admin", "Activate / deactivate coupon"),
    ("POST", "/api/admin/broadcast", "Admin", "Broadcast announcement"),
    ("GET", "/api/health", "Public", "Health check"),
]


def ch10(doc):
    chapter(doc, 10, "References and Appendices")
    h2(doc, "10.1 References")
    for i, r in enumerate(REFS, 1):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = H.Inches(0.45)
        q.paragraph_format.first_line_indent = H.Inches(-0.45)
        q.paragraph_format.space_after = H.Pt(3)
        q.alignment = 0
        H.add_rich(q, f"[{i}]\t")
        parts = r.split("*")
        for k, part in enumerate(parts):
            if part:
                run = q.add_run(part)
                run.italic = k % 2 == 1

    h2(doc, "10.2 Appendix A: API Endpoint Reference")
    tab(doc, 10, "List of API endpoints", ["#", "Method", "Path", "Access", "Purpose"],
        [[str(i), m, pth, a, d] for i, (m, pth, a, d) in enumerate(ENDPOINTS, 1)],
        widths=[0.35, 0.65, 2.45, 0.8, 1.5])

    h2(doc, "10.3 Appendix B: Installation and Setup")
    h3(doc, "B.1 Quick start on Windows")
    bl(doc, [
        "Install Python 3.12 (3.10 to 3.13 work) with 'Add python.exe to PATH', and Node.js LTS (18 or later).",
        "Copy the project folder without backend\\.venv and frontend\\node_modules.",
        "Double-click start.bat. On first run it installs dependencies, creates the SQLite database with demo data "
        "if it does not exist, starts both servers and opens http://localhost:5173.",
    ])
    h3(doc, "B.2 Manual setup")
    H.code_block(doc, """cd backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env            (optional)
python -m app.seed                (optional demo data)
uvicorn app.main:app --reload     (API docs: http://localhost:8000/api/docs)
pytest -q                         (run tests)

cd frontend
npm install
npm run dev                       (open http://localhost:5173)""")
    h3(doc, "B.3 Docker deployment")
    H.code_block(doc, """cp .env.example .env          # set SECRET_KEY (at least 32 characters)
docker compose up -d --build   # site served on http://localhost (HTTP_PORT)""")
    h3(doc, "B.4 Creating an administrator")
    H.code_block(doc, "python -m app.create_admin --email <admin e-mail> --name \"<full name>\"")
    p(doc, "In Docker, ADMIN_EMAIL and ADMIN_PASSWORD may be set for the first start and removed afterwards.")

    h2(doc, "10.4 Appendix C: Configuration Parameters")
    tab(doc, 10, "Main configuration parameters", ["Variable", "Default", "Meaning"], [
        ["SECRET_KEY", "(must be set in production)", "JWT signing key; weak keys refused in production"],
        ["DATABASE_URL", "sqlite:///ecommerce.db", "Database location (only SQLite is supported)"],
        ["ENVIRONMENT", "development", "development or production"],
        ["CORS_ORIGINS", "http://localhost:5173, http://127.0.0.1:5173", "Allowed front-end origins"],
        ["INITIAL_WALLET_BALANCE", "10000", "Welcome bonus for new customers (\u20b9)"],
        ["MAX_TOPUP_AMOUNT", "100000", "Maximum wallet top-up per transaction (\u20b9)"],
        ["COD_MAX_AMOUNT", "50000", "Maximum order value for cash on delivery (\u20b9)"],
        ["MAX_UPLOAD_SIZE_MB", "5", "Maximum image size"],
        ["AUTH_RATE_LIMIT_PER_MINUTE", "20", "Login/sign-up attempts per IP per minute"],
        ["ACCESS_TOKEN_EXPIRE_MINUTES", "1440", "JWT validity"],
        ["UPLOAD_DIR", "uploads", "Image storage directory"],
        ["SEED_DEMO_DATA, ADMIN_EMAIL, ADMIN_PASSWORD, WEB_CONCURRENCY, HTTP_PORT", "-",
         "Docker Compose deployment options"],
    ], widths=[2.1, 1.6, 2.0])

    h2(doc, "10.5 Appendix D: Demo Accounts and Sandbox Payment Values")
    tab(doc, 10, "Demo accounts (password Password@123)", ["Role", "E-mail", "Name / store"], [
        ["Administrator", "admin@demo.com", "Login at /admin/login"],
        ["Seller", "seller@demo.com", "Ravi Kumar - Ravi's Bazaar"],
        ["Customer", "customer@demo.com", "Priya Sharma"],
    ], widths=[1.4, 2.0, 2.3])
    tab(doc, 10, "Sandbox payment values", ["Method", "Value", "Result"], [
        ["Card", "Any Luhn-valid number, e.g. 4111 1111 1111 1111 or 4242 4242 4242 4242", "Approved"],
        ["Card", "4000 0000 0000 0002", "Declined by issuing bank"],
        ["Card", "4000 0000 0000 9995", "Declined: insufficient funds"],
        ["UPI", "Any valid ID, e.g. name@okaxis", "Approved"],
        ["UPI", "ID beginning with fail@", "Declined"],
        ["Net banking", "SBI, HDFC, ICICI, Axis, Kotak, PNB, Bank of Baroda, Yes Bank", "Approved"],
    ], widths=[1.1, 3.1, 1.5])
    tab(doc, 10, "Demo coupons", ["Code", "Rule"], [
        ["WELCOME10", "10% off up to \u20b9200 on orders of \u20b9499 or more"],
        ["FLAT150", "\u20b9150 off on orders of \u20b91,499 or more"],
        ["FESTIVE20", "20% off up to \u20b9500 on orders of \u20b9999 or more (created by the administrator)"],
    ], widths=[1.4, 4.3])
