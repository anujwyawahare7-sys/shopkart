"""Chapter 5: technology stack and implementation."""
import docx_helpers as H
from bb_common import bl, chapter, h2, h3, module, p, steps, tab


def ch5(doc):
    chapter(doc, 5, "Technology Stack and System Implementation")
    h2(doc, "5.1 Technology Stack")
    tab(doc, 5, "Technology stack", ["Layer", "Technology (version)", "Purpose"], [
        ["Front end", "React 18.3.1", "Component-based user interface"],
        ["", "React Router DOM 6.28", "Client-side routing and protected routes"],
        ["", "Vite 6", "Development server with API proxy and production build"],
        ["", "HTML5, CSS3 (plain CSS), JavaScript (ES modules)", "Layout, responsive styling and behaviour"],
        ["Back end", "Python 3.12", "Programming language"],
        ["", "FastAPI 0.115.6", "REST API framework with automatic OpenAPI documentation"],
        ["", "Uvicorn 0.34.0", "ASGI web server"],
        ["", "Pydantic 2.10.4, pydantic-settings 2.7.1", "Request/response validation and configuration"],
        ["", "SQLAlchemy 2.0.36", "Object-relational mapper and SQL expression language"],
        ["", "PyJWT 2.10.1", "JSON Web Token creation and verification (HS256)"],
        ["", "bcrypt 4.2.1", "Password hashing"],
        ["", "python-multipart", "Multipart form parsing for image upload"],
        ["Database", "SQLite 3", "Embedded relational database (WAL mode, foreign keys enabled)"],
        ["Testing", "pytest 8.3.4, httpx 0.28.1 (FastAPI TestClient)", "Automated API tests"],
        ["Deployment", "Docker, Docker Compose, Nginx 1.27 (alpine), python:3.12-slim, node:22-alpine",
         "Containerised production deployment"],
        ["Tools", "Git, npm, pip, virtual environment (venv)", "Version control and dependency management"],
    ], widths=[1.0, 2.5, 2.2])

    h2(doc, "5.2 Justification of Technology Choices")
    bl(doc, [
        "**FastAPI** validates every request against typed schemas, produces clear error messages and generates "
        "interactive Swagger documentation automatically, which reduces boilerplate and documents the API.",
        "**SQLAlchemy 2.0** provides both an ORM for ordinary CRUD and a SQL expression language for atomic "
        "conditional UPDATE statements, which are essential for stock and wallet consistency.",
        "**SQLite** requires no separate server, stores the whole database in a single file that is easy to back "
        "up, supports transactions and check constraints, and is sufficient for a single-server deployment.",
        "**React** with context providers gives a responsive single-page experience in which the cart count, "
        "wishlist, wallet balance and notifications update without page reloads.",
        "**Vite** offers instant development start-up and a proxy that forwards /api calls to the back end, "
        "avoiding cross-origin issues during development.",
        "**Docker and Nginx** package the system into reproducible images and serve static files efficiently in "
        "production.",
    ])

    h2(doc, "5.3 Project Structure")
    H.code_block(doc, "\n".join([
        "project-root/",
        "|-- backend/",
        "|   |-- app/",
        "|   |   |-- main.py, config.py, database.py, models.py, schemas.py",
        "|   |   |-- security.py, deps.py, services.py, payments.py",
        "|   |   |-- migrations.py, seed.py, create_admin.py",
        "|   |   `-- routers/  (auth, users, products, reviews, seller, cart, wishlist,",
        "|   |                  addresses, coupons, orders, wallet, notifications, admin)",
        "|   |-- tests/  (conftest.py, test_auth.py, test_shop.py,",
        "|   |            test_payments_admin.py, test_advanced.py)",
        "|   |-- Dockerfile, start.sh, requirements.txt, requirements-dev.txt, pytest.ini",
        "|-- frontend/",
        "|   |-- src/",
        "|   |   |-- api/client.js, utils/format.js, App.jsx, main.jsx",
        "|   |   |-- context/  (AuthContext, CartContext, WishlistContext, ToastContext)",
        "|   |   |-- components/  (Navbar, ProductCard, PaymentOptions, ...)",
        "|   |   `-- pages/  (customer pages, seller/, admin/)",
        "|   |-- Dockerfile, nginx.conf, vite.config.js, package.json",
        "|-- docker-compose.yml, start.bat, .env.example, README.md",
    ]))

    h2(doc, "5.4 Module Description")
    p(doc, "This section describes each functional module of ShopKart in terms of its purpose, working process, "
           "inputs, processing, outputs and database interaction. Where a module listed in the project plan is not "
           "part of the current version, this is stated explicitly.")

    module(doc, "5.4.1", "Authentication and Authorisation Module",
           "To register customers and sellers, authenticate all users and restrict every operation to the correct "
           "role.",
           ["The user opens the sign-up page, chooses Customer or Seller and enters name, e-mail, password, "
            "optional mobile number and (for sellers) store name.",
            "The server validates the data, rejects duplicate e-mails and any attempt to register as "
            "administrator, hashes the password with bcrypt and creates the user. A new customer receives the "
            "configured welcome wallet balance (\u20b910,000 by default) recorded as a wallet transaction, and a "
            "welcome notification is created.",
            "On login the server verifies the password hash and active status and returns a signed JWT together "
            "with the user profile. Customer/seller login rejects administrator accounts, which must use the "
            "separate administrator login page.",
            "The front end stores the token in local storage and sends it as a Bearer token on every request; "
            "ProtectedRoute components redirect users without the required role.",
            "Each protected endpoint resolves the current user from the token and checks the role."],
           ["E-mail, password (8-72 characters), full name, role, store name, phone"],
           ["Pydantic validation, bcrypt hashing and verification, JWT (HS256, 24-hour expiry) signing and "
            "decoding, sliding-window rate limit of 20 attempts per minute per IP"],
           ["Access token and user profile; HTTP 401/403/409/429 errors with clear messages"],
           ["Inserts into users and wallet_transactions on sign-up; reads users on login and on every "
            "authenticated request"])

    module(doc, "5.4.2", "Customer Module",
           "To provide the complete shopping experience for buyers.",
           ["Browse and search products, view details and reviews.",
            "Add products to the cart or wishlist, manage saved addresses and profile settings.",
            "Apply a coupon and place an order with the chosen payment method.",
            "Track orders through the timeline, download or print invoices, cancel or request returns.",
            "Add money to the wallet, read notifications and review delivered products."],
           ["Search terms, filters, cart quantities, addresses, payment details, coupon codes, return reasons, "
            "review ratings and comments"],
           ["Handled by the cart, wishlist, addresses, coupons, orders, wallet, reviews and notifications routers"],
           ["Product listings, cart totals, order confirmations, timelines, invoices, wallet statements, "
            "notifications"],
           ["Reads and writes cart_items, wishlist_items, addresses, orders, order_items, order_events, "
            "return_requests, reviews, wallet_transactions and notifications"])

    module(doc, "5.4.3", "Seller Module",
           "To let vendors run their own store inside the marketplace.",
           ["The seller signs up with a store name and logs in to the seller dashboard.",
            "The dashboard shows statistics (products, low-stock count, units sold, revenue, pending items, wallet "
            "balance, pending returns) and analytics charts.",
            "The seller adds and edits products and uploads images, and can hide or remove products.",
            "The seller views items ordered from the store, marks them shipped and delivered, or cancels placed "
            "items.",
            "The seller approves or rejects return requests and sees earnings in the wallet."],
           ["Product details, images, status updates, return decisions with notes"],
           ["Ownership checks on every product, item and return; allowed status transitions; optimistic "
            "concurrency on updates"],
           ["Product lists, order item lists with buyer shipping details, analytics, notifications"],
           ["products, order_items, orders, order_events, return_requests, users (wallet), wallet_transactions, "
            "notifications, reviews (for ratings)"])

    module(doc, "5.4.4", "Administrator Module",
           "To allow the platform operator to monitor and control the marketplace.",
           ["The administrator logs in through /admin/login (accounts are created with a command-line tool or "
            "Docker environment variables, never through sign-up).",
            "The dashboard shows counts of users, sellers, products, orders, gross sales, refunds, coupon "
            "discounts and COD amounts to be collected.",
            "The Users page lists, searches and filters users; the administrator can activate or deactivate "
            "customers and sellers (deactivating a seller hides the seller's products) and credit or debit a "
            "user's wallet with a reason.",
            "The Products page lists products by status (live, hidden, blocked) and blocks or unblocks products "
            "with a reason that is sent to the seller.",
            "The Orders page filters orders by status and payment method/status and can cancel all undelivered "
            "items of an order with automatic refund.",
            "The Coupons page creates percentage or flat coupons and activates or deactivates them; announcements "
            "can be broadcast to all users, customers only or sellers only."],
           ["Search terms, filters, activation flags, wallet adjustments, block reasons, coupon definitions, "
            "announcement title and message"],
           ["Paginated queries with escaped search terms; protection against modifying administrator accounts; "
            "transactional cancellations and wallet adjustments"],
           ["Statistics, paginated tables, notifications to affected users"],
           ["Reads all tables for statistics; updates users, products, orders, order_items, coupons; inserts "
            "wallet_transactions and notifications"])

    module(doc, "5.4.5", "Product Management and Image Upload Module",
           "To maintain the product catalogue.",
           ["The seller fills the product form: name, description, category (one of nine), price, stock, image "
            "and visibility.",
            "An image chosen from the computer is uploaded to /api/seller/uploads/image; alternatively an image "
            "URL can be entered.",
            "The server stores the product against the seller. Deleting a product is a soft delete that hides it "
            "but preserves order history."],
           ["Name (2-200 characters), description (up to 5000), category, price (> 0), stock (0-100000), image "
            "file (JPG, PNG, GIF or WebP, maximum 5 MB) or URL"],
           ["The uploaded file's signature is inspected to determine its real type, the size limit is enforced, "
            "and the file is saved with a random UUID name under the uploads directory served at /uploads"],
           ["Product record and public image URL"],
           ["Inserts and updates products; image files stored on disk (Docker volume uploads)"])

    module(doc, "5.4.6", "Search, Filtering, Sorting and Pagination Module",
           "To help customers find products quickly.",
           ["The home page shows a search box, category chips, price range, in-stock toggle and sort selector.",
            "The client calls GET /api/products with the chosen parameters; results are paginated."],
           ["q (keyword), category, min_price, max_price, in_stock, seller_id, sort (newest, price_asc, "
            "price_desc, name, rating), page, page_size (maximum 100)"],
           ["Case-insensitive LIKE matching on product name and description with escaped wildcards; only active "
            "and unblocked products are returned (products of a deactivated seller are hidden automatically)"],
           ["A page of products with total count and number of pages"],
           ["Reads products joined with users (seller)"])

    module(doc, "5.4.7", "Cart and Wishlist Module",
           "To let customers collect products before purchase and save products for later.",
           ["Adding an existing product to the cart increases its quantity; quantities can be updated or the item "
            "removed; the cart can be cleared.",
            "The cart shows line totals, subtotal, available coupons and payment options.",
            "The heart icon on a product card adds or removes the product from the wishlist; the wishlist page "
            "lists saved products with an option to move them to the cart."],
           ["Product id, quantity (1-100 per item)"],
           ["Quantity is checked against available stock and product availability; unique constraints prevent "
            "duplicate rows"],
           ["Cart with totals; wishlist items and the set of wishlisted ids used to colour heart icons"],
           ["cart_items (unique user and product), wishlist_items (unique user and product)"])

    module(doc, "5.4.8", "Checkout and Payment Module",
           "To convert the cart into an order and collect payment.",
           ["The customer selects or enters a shipping address and optionally applies a coupon.",
            "The customer chooses ShopKart Wallet, UPI, Credit/Debit Card, Net Banking or Cash on Delivery and "
            "enters the corresponding details.",
            "The server validates the cart, coupon and COD limit (\u20b950,000), reserves stock for every line "
            "atomically and redeems the coupon.",
            "The order and its items are created with snapshots of product name, price and image; the coupon "
            "discount is split across lines in proportion to their value.",
            "Payment is taken: the wallet is debited atomically, or the simulated gateway approves or declines "
            "UPI/card/net banking; COD orders remain payment-pending.",
            "The cart is cleared, a timeline event is added and the buyer and each seller are notified. Any error "
            "rolls back the entire transaction."],
           ["Shipping name, 10-digit mobile number, address; payment method and details (UPI ID; card number, "
            "expiry, CVV, name on card; bank code); optional coupon code"],
           ["Luhn check and brand detection (Visa, Mastercard, RuPay, Amex) for cards, expiry validation, UPI ID "
            "pattern; sandbox values: card 4000 0000 0000 0002 is declined, 4000 0000 0000 9995 fails with "
            "insufficient funds, UPI IDs starting with fail@ are declined; a payment reference of the form "
            "pay_XXXXXXXXXXXXXX is generated"],
           ["Order confirmation with payment summary (for example 'Visa \u2022\u2022\u2022\u2022 1111') and "
            "reference; HTTP 402 for declined payment or insufficient wallet balance; HTTP 409 for insufficient "
            "stock"],
           ["Updates products (stock), coupons (used_count), users (wallet); inserts orders, order_items, "
            "order_events, wallet_transactions, notifications; deletes cart_items"])

    module(doc, "5.4.9", "Order Management and Tracking Module",
           "To let customers and sellers follow each order from placement to completion.",
           ["The Orders page lists the customer's orders with status and payment badges.",
            "The order detail page shows each item with its seller and status, the payment and refund summary, "
            "and a timeline of events (placed, shipped, delivered, cancelled, return requested, returned).",
            "A printable invoice page is available for each order.",
            "The customer can cancel the whole order while no item has shipped."],
           ["Order id; cancellation request"],
           ["The order status is recomputed from item statuses (placed, processing, completed, cancelled); payment "
            "status is derived from refunded amount (paid, partially refunded, refunded) and stays pending for COD "
            "until completion"],
           ["Order list, order detail with timeline, invoice"],
           ["orders, order_items, order_events, return_requests"])

    module(doc, "5.4.10", "Cancellation, Returns and Refunds Module",
           "To handle cancellations and returns fairly and to refund money to the correct destination.",
           ["Cancelled items are marked cancelled using a conditional update, stock is restored and, for prepaid "
            "orders, the item's net amount is refunded.",
            "A delivered item can be returned within 7 days of delivery by selecting a reason and optional comment; "
            "only one return request is allowed per item.",
            "The seller approves or rejects the request. On approval the item becomes returned, the seller's "
            "earnings for that item are reversed from the seller wallet, stock is restored and the buyer is "
            "refunded. On rejection the seller's note is shown to the buyer."],
           ["Order/item ids, return reason, comment, seller decision and note"],
           ["Refund destination: wallet orders and COD returns are refunded to the ShopKart wallet; card, UPI and "
            "net-banking refunds are recorded against the original method with the message that they reflect in "
            "5-7 business days. Approval fails with a clear message if the seller wallet cannot cover the "
            "reversal."],
           ["Updated item and order status, refund amount, timeline events and notifications"],
           ["order_items, orders (refunded_amount, payment_status), return_requests, products (stock), users "
            "(wallets), wallet_transactions, order_events, notifications"])

    module(doc, "5.4.11", "Wallet Module",
           "To provide a stored-value balance for payments, refunds and seller earnings.",
           ["Every new customer account receives a welcome bonus (configurable, \u20b910,000 by default).",
            "The Wallet page shows the balance and transaction history with running balance.",
            "Customers add money through UPI, card or net banking (maximum \u20b91,00,000 per top-up)."],
           ["Top-up amount and payment details"],
           ["Atomic conditional debit prevents negative balances; every change is recorded with balance_after"],
           ["Balance and transaction list"],
           ["users.wallet_balance, wallet_transactions"])

    module(doc, "5.4.12", "Commission Module",
           "To deduct a platform commission from each sale.",
           None, None, None, None, None,
           status="Not implemented in the current version - future scope. The platform currently charges no "
                  "commission: the seller receives the full item subtotal on delivery, and the platform absorbs "
                  "coupon discounts.")

    module(doc, "5.4.13", "Seller Earnings and Payouts Module",
           "To credit sellers for fulfilled sales.",
           ["When a seller marks an item delivered, the item subtotal (price \u00d7 quantity, before coupon) is "
            "credited to the seller's wallet with a wallet transaction and a 'Payment received' notification.",
            "If a return of that item is approved, the same amount is debited from the seller's wallet.",
            "Seller dashboard statistics and analytics show revenue, units and orders."],
           ["Delivery status update; return approval"],
           ["Credit and debit via the wallet service within the same transaction as the status change"],
           ["Seller wallet balance and statement"],
           ["users.wallet_balance, wallet_transactions"],
           status="Seller earnings are implemented. Payout or withdrawal of the wallet balance to a bank account "
                  "is not implemented in the current version - future scope.")

    module(doc, "5.4.14", "Reviews and Ratings Module",
           "To let verified buyers share feedback.",
           ["The product page lists reviews with pagination and the average rating.",
            "A customer who has a delivered order item for the product can write one review (1-5 stars, optional "
            "title and comment), edit it or delete it. Sellers cannot review products."],
           ["Rating, title (up to 120 characters), comment (up to 2000 characters)"],
           ["Verification of a delivered purchase; the product's rating_avg and rating_count are recalculated "
            "after every change"],
           ["Review list, updated product rating; products can be sorted by rating"],
           ["reviews (unique product and user, rating between 1 and 5), products"])

    module(doc, "5.4.15", "Coupons and Discounts Module",
           "To support promotional discounts.",
           ["The administrator creates coupons with type (percent or flat), value, optional maximum discount, "
            "minimum order amount, optional expiry date, optional total usage limit and per-user limit.",
            "Customers see live coupons in the cart and apply a code; the quoted discount is shown before payment.",
            "At checkout the coupon usage count is incremented atomically."],
           ["Coupon code and cart subtotal"],
           ["Checks: active, not expired, usage limit not reached, minimum order met, per-user limit not reached. "
            "Percentage discounts are capped by the maximum discount; the buyer always pays at least \u20b91."],
           ["Discount amount or a friendly error message (for example 'Add items worth \u20b9X more')"],
           ["coupons, orders (coupon_code, discount_amount), order_items (discount)"])

    module(doc, "5.4.16", "Notifications and Announcements Module",
           "To inform users of important events.",
           ["The server creates notifications for order, wallet, product and system events.",
            "The navigation bar polls the unread count every 15 seconds and shows a badge; the bell opens recent "
            "notifications and the Notifications page lists all with links.",
            "Users can mark one or all notifications as read; the administrator can broadcast announcements."],
           ["Events generated by other modules; broadcast title, message and audience"],
           ["Bulk insert for broadcasts to active non-admin users"],
           ["Notification list and unread count"],
           ["notifications"])

    module(doc, "5.4.17", "Profile, Settings and Address Book Module",
           "To manage personal details and delivery addresses.",
           ["The Settings page updates name, mobile number, address and (for sellers) store name, and changes the "
            "password after verifying the current one.",
            "Customers save up to 10 labelled addresses (for example Home, Office), edit or delete them and choose "
            "a default that is pre-selected at checkout."],
           ["Profile fields, current and new password, address fields with 6-digit PIN code"],
           ["Validation of Indian mobile numbers and PIN codes; only one default address per user"],
           ["Updated profile and address list"],
           ["users, addresses"])

    module(doc, "5.4.18", "Seller Analytics Module",
           "To give sellers insight into sales performance.",
           ["The seller dashboard requests analytics for 7, 30 or 90 days.",
            "The server groups the seller's non-cancelled, non-returned items by Indian Standard Time calendar "
            "day and returns revenue, units and orders per day, top five products, low-stock products (stock of "
            "5 or less), pending returns and average rating."],
           ["Number of days"],
           ["Aggregation in Python over the seller's order items for the period"],
           ["Charts and tables on the seller dashboard"],
           ["order_items, orders, products, reviews, return_requests"])

    module(doc, "5.4.19", "AI Features Module",
           "To provide intelligent features such as personalised recommendations, smart search or chat support.",
           None, None, None, None, None,
           status="Not implemented in the current version - future scope. Product discovery currently uses "
                  "keyword search, filters and sorting (including sort by rating).")

    module(doc, "5.4.20", "Customisation Module",
           "To allow sellers or the administrator to customise store appearance (themes, banners, layouts).",
           None, None, None, None, None,
           status="Not implemented in the current version - future scope. The application uses a single fixed "
                  "theme; sellers can customise only their store name and product content.")

    module(doc, "5.4.21", "Security and Database Management Module",
           "To protect data and keep it consistent.",
           ["On start-up the application creates missing tables and adds any missing columns to an existing "
            "database (lightweight migration), and enables SQLite foreign keys and WAL mode.",
            "Demo data can be loaded with python -m app.seed; administrator accounts are created with "
            "python -m app.create_admin.",
            "All money-changing operations run inside transactions and use conditional UPDATE statements.",
            "Security measures described in Section 4.9 are applied to every request."],
           ["Environment configuration (.env): SECRET_KEY, DATABASE_URL, CORS_ORIGINS, limits"],
           ["Schema upgrade, constraint enforcement, rollback on error, global exception handler that hides "
            "internal details"],
           ["Consistent database, health check at /api/health"],
           ["All tables"])

    module(doc, "5.4.22", "Other Distinctive Features",
           "Additional capabilities implemented in the current version.",
           None,
           None, None,
           ["Multi-seller orders with per-seller fulfilment and per-item timeline.",
            "Snapshot of product name, price and image on order items so that later product edits do not change "
            "past orders.",
            "Printable invoice page for every order.",
            "Proportional allocation of coupon discounts across items so partial refunds are exact.",
            "Admin wallet adjustments with mandatory reason and user notification.",
            "Interactive API documentation (Swagger UI) at /api/docs.",
            "Responsive design for mobile browsers.",
            "One-click Windows start script (start.bat) and Docker Compose deployment."],
           None)

    h2(doc, "5.5 Key Implementation Details")
    h3(doc, "5.5.1 Atomic Stock Reservation")
    p(doc, "To prevent overselling when several customers buy the last units of a product at the same time, stock "
           "is decremented with a single conditional UPDATE statement. If the statement affects no row, the stock "
           "was insufficient and the whole checkout is rolled back.")
    H.code_block(doc, """def reserve_stock(db: Session, product_id: int, quantity: int) -> bool:
    \"\"\"Atomically decrement stock if enough is available.\"\"\"
    result = db.execute(
        update(Product)
        .where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.is_blocked.is_(False),
            Product.stock >= quantity,
        )
        .values(stock=Product.stock - quantity)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1""")
    h3(doc, "5.5.2 Atomic Wallet Debit")
    p(doc, "The wallet is debited in the same way, so the balance can never become negative even under concurrent "
           "requests; a database check constraint provides a second line of defence.")
    H.code_block(doc, """def debit_wallet(db, user_id, amount, description, reference=None):
    \"\"\"Atomically debit the wallet. Returns None if balance is insufficient.\"\"\"
    result = db.execute(
        update(User)
        .where(User.id == user_id, User.wallet_balance >= amount)
        .values(wallet_balance=User.wallet_balance - amount)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        return None
    return _record(db, user_id, TransactionType.DEBIT, amount, description, reference)""")
    h3(doc, "5.5.3 Coupon Discount Calculation")
    H.code_block(doc, """def coupon_discount(coupon: Coupon, subtotal: Decimal) -> Decimal:
    if coupon.discount_type == DiscountType.PERCENT:
        discount = (subtotal * coupon.value / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        if coupon.max_discount is not None:
            discount = min(discount, coupon.max_discount)
    else:
        discount = coupon.value
    # The buyer always pays at least Rs. 1.
    return max(Decimal("0.00"), min(discount, subtotal - Decimal("1.00")))""")
    h3(doc, "5.5.4 Card Number Validation (Luhn Algorithm)")
    H.code_block(doc, """def luhn_valid(number: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0""")
    h3(doc, "5.5.5 Seller Item Status Transitions")
    p(doc, "Sellers can only move an item along permitted transitions. The update is applied only if the status "
           "has not changed since it was read (optimistic concurrency); otherwise HTTP 409 is returned.")
    H.code_block(doc, """ALLOWED_TRANSITIONS = {
    ItemStatus.PLACED: {ItemStatus.SHIPPED, ItemStatus.CANCELLED},
    ItemStatus.SHIPPED: {ItemStatus.DELIVERED},
    ItemStatus.DELIVERED: set(),
    ItemStatus.CANCELLED: set(),
    ItemStatus.RETURNED: set(),
}""")
    h3(doc, "5.5.6 Front-end Implementation")
    bl(doc, [
        "**Routing:** App.jsx defines public routes (/, /products/:id, /login, /signup, /admin/login), customer "
        "routes (/cart, /orders, /orders/:id, /orders/:id/invoice, /wishlist, /wallet, /notifications, /settings), "
        "seller routes (/seller, /seller/products, /seller/products/new, /seller/products/:id/edit, "
        "/seller/orders, /seller/returns) and administrator routes (/admin and its sub-pages), wrapped in "
        "ProtectedRoute components that check the role.",
        "**State management:** AuthContext holds the current user and token (stored in local storage under the "
        "key shopkart_token); CartContext and WishlistContext keep the cart count and wishlisted product ids in "
        "sync across pages; ToastContext shows success and error messages.",
        "**API client:** a small fetch wrapper adds the Authorization header, serialises JSON, supports file "
        "uploads and converts server error details into readable messages.",
        "**Payment UI:** the PaymentOptions component renders the five payment methods with UPI app shortcuts, "
        "card brand detection, bank selection and a collapsible list of sandbox test values.",
        "**Responsive design:** plain CSS with flexible grids adapts the layout to mobile screens.",
    ])
