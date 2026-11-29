"""Chapters 1-4."""
from bb_common import N, bl, chapter, fig, h2, h3, p, ref, steps, tab


# ------------------------------------------------------------------ Chapter 1
def ch1(doc):
    chapter(doc, 1, "Introduction")
    h2(doc, "1.1 Background")
    p(doc, "Electronic commerce has changed the way goods are bought and sold. Instead of visiting physical shops, "
           "customers browse catalogues, compare prices, read reviews and pay online from any device. In India "
           "the growth of affordable smartphones, low-cost mobile data and the Unified Payments Interface (UPI) has "
           "brought online shopping to a very large population, and small businesses increasingly depend on online "
           "marketplaces to reach buyers beyond their locality.")
    p(doc, "A **multi-vendor marketplace** is an e-commerce model in which many independent sellers list their "
           "products on a single platform operated by a marketplace owner. The platform provides the storefront, "
           "customer accounts, payments and order tracking, while each seller manages its own catalogue, stock and "
           "fulfilment. Such systems are considerably more complex than a single-shop website because a single "
           "customer order may contain products from several sellers, each of whom ships, cancels or accepts "
           "returns independently, and money must be moved correctly between customers, sellers and the platform.")
    p(doc, "This project, **ShopKart**, is a full-stack multi-vendor e-commerce web application developed as the "
           "final year project for the degree of Bachelor of Engineering in Computer Engineering. It provides "
           "separate experiences for customers, sellers and the platform administrator, and implements the "
           "complete order life cycle from product listing to delivery, cancellation, return and refund.")

    h2(doc, "1.2 Problem Statement")
    p(doc, "Small sellers who want to sell online need a platform where they can list products, receive orders and "
           "get paid without building their own website, while customers expect a familiar, trustworthy shopping "
           "experience with multiple payment options, transparent order tracking and easy returns. The platform "
           "operator in turn needs tools to monitor sales, control sellers and products, run promotions and resolve "
           "problems. The problem addressed by this project is therefore:")
    p(doc, "*To design and implement a secure, role-based, multi-vendor e-commerce web application that supports "
           "product cataloguing, searching, cart and checkout with multiple payment methods, per-seller order "
           "fulfilment, cancellations, returns and refunds, seller earnings, and platform administration, while "
           "preserving the consistency of stock, money and order data.*", italic=True)

    h2(doc, "1.3 Objectives")
    bl(doc, [
        "To provide secure registration and login for customers and sellers, and a separate login for the "
        "administrator, using token-based authentication and role-based authorisation.",
        "To allow sellers to create, update, hide and delete products with images, prices, stock and categories.",
        "To allow customers to search, filter, sort and paginate the product catalogue and view product details "
        "with ratings and reviews.",
        "To implement a shopping cart, wishlist and saved address book for customers.",
        "To implement checkout with a wallet, UPI, card, net banking and cash on delivery through a simulated "
        "payment gateway, with discount coupons.",
        "To split each order into seller-specific items that sellers can ship, deliver or cancel independently, "
        "with an order timeline visible to the customer.",
        "To support cancellations and returns within a fixed return window with automatic refunds to the "
        "appropriate payment instrument.",
        "To credit seller earnings to the seller wallet on delivery and provide sales analytics to sellers.",
        "To provide an administrator console for platform statistics and management of users, products, orders, "
        "coupons and announcements.",
        "To keep data consistent through database constraints, transactions and atomic updates, and to verify "
        "behaviour through automated tests.",
    ])

    h2(doc, "1.4 Scope of the Project")
    p(doc, "The scope of the current version of ShopKart is summarised below. Features that are not part of the "
           "current implementation are explicitly listed so that the delivered system is clearly distinguished "
           "from planned enhancements.")
    tab(doc, 1, "Scope of the current version", ["Area", "In the current version", "Not in the current version"], [
        ["Users and roles", "Customer, seller and administrator roles; profile and password management",
         "Social login, two-factor authentication"],
        ["Catalogue", "Product CRUD by sellers, image upload, nine categories, search, filters, sorting, "
                      "pagination, ratings and reviews", "Product variants (size/colour), bulk import"],
        ["Shopping", "Cart, wishlist, address book, coupons, invoices", "Gift cards, saved-for-later list"],
        ["Payments", "Wallet, UPI, card, net banking and COD via a simulated gateway",
         "Integration with a real payment gateway"],
        ["Orders", "Multi-seller orders, per-item fulfilment, timeline, cancellation, returns, refunds",
         "Courier / logistics integration"],
        ["Sellers", "Dashboard, analytics, returns handling, earnings credited to wallet on delivery",
         "Platform commission, payout/withdrawal to bank"],
        ["Administration", "Statistics, user/product/order/coupon management, broadcasts, wallet adjustment",
         "Content management, configurable themes"],
        ["Intelligence", "-", "AI-based recommendations, chatbots or search"],
        ["Notifications", "In-app notifications with unread count", "E-mail and SMS notifications"],
    ], widths=[1.3, 2.4, 2.0])

    h2(doc, "1.5 Organisation of the Report")
    bl(doc, [
        "**Chapter 1** introduces the project, the problem statement, objectives and scope.",
        "**Chapter 2** reviews literature on e-commerce models, existing platforms, digital payments and the web "
        "technologies relevant to the project.",
        "**Chapter 3** analyses the system and specifies functional, non-functional, hardware and software "
        "requirements with use case and data flow diagrams.",
        "**Chapter 4** describes the architecture and design using UML and deployment diagrams.",
        "**Chapter 5** explains the technology stack and the implementation of each module.",
        "**Chapter 6** presents the database design, relationships, constraints and data dictionary.",
        "**Chapter 7** describes the testing strategy and the test cases with their results.",
        "**Chapter 8** presents the results with screenshots of the working application.",
        "**Chapter 9** concludes the report and discusses limitations and future scope.",
        "**Chapter 10** lists the references and appendices.",
    ])


# ------------------------------------------------------------------ Chapter 2
def ch2(doc):
    chapter(doc, 2, "Literature Review")
    h2(doc, "2.1 Evolution of Electronic Commerce")
    p(doc, "Electronic commerce refers to the buying and selling of goods and services over electronic networks, "
           "primarily the Internet. Laudon and Traver [14] describe its evolution from early electronic data "
           "interchange between businesses, through the first web storefronts of the 1990s, to today's social, "
           "mobile and local commerce. Key characteristics that distinguish e-commerce from traditional commerce "
           "include ubiquity, global reach, universal standards, information richness, interactivity and "
           "personalisation.")
    p(doc, "E-commerce systems are commonly classified by the parties involved: business-to-consumer (B2C), "
           "business-to-business (B2B), consumer-to-consumer (C2C) and marketplace models. In the **marketplace** "
           "model the platform owner does not necessarily hold inventory; instead, third-party sellers list "
           "products and the platform provides discovery, payments, trust and dispute handling. ShopKart follows "
           "this marketplace model.")

    h2(doc, "2.2 Study of Existing Marketplace Platforms")
    p(doc, "Large Indian and international marketplaces offer a common set of capabilities that shape customer "
           "expectations. A qualitative study of publicly visible features of popular platforms shows the "
           "following recurring patterns:")
    bl(doc, [
        "**Catalogue discovery:** keyword search, category navigation, price filters, sorting by relevance, price "
        "or rating, and product pages with images, descriptions and customer reviews.",
        "**Cart and checkout:** a persistent cart, saved addresses, coupon codes and multiple payment methods "
        "including UPI, cards, net banking, wallets and cash on delivery.",
        "**Order tracking:** an order history with a status timeline, invoices, cancellation before shipment and "
        "returns within a fixed window.",
        "**Seller tools:** a separate seller portal for listing products, managing stock, processing orders and "
        "handling returns, together with sales reports.",
        "**Administration:** internal tools to moderate sellers and listings, manage promotions and handle "
        "customer issues.",
    ])
    p(doc, "Hosted store builders allow a single merchant to create an online shop quickly, but they focus on one "
           "seller per store and do not provide the multi-seller order splitting that a marketplace requires. "
           "Commercial marketplaces, on the other hand, are proprietary, and their internal design is not available "
           "for study. This motivates building a complete, self-contained marketplace whose design and code can be "
           "studied end to end.")

    h2(doc, "2.3 Digital Payments in India")
    p(doc, "The Unified Payments Interface (UPI), operated by the National Payments Corporation of India (NPCI), "
           "enables instant bank-to-bank transfers using a virtual payment address of the form name@bank [17]. "
           "Alongside UPI, customers use debit and credit cards from networks such as Visa, Mastercard, RuPay and "
           "American Express, internet banking, prepaid wallets and cash on delivery. A credible Indian e-commerce "
           "system must therefore support several payment instruments and must refund money to the instrument that "
           "was originally used.")
    p(doc, "Card numbers include a check digit computed with the Luhn algorithm [8], which allows simple "
           "typing errors to be detected before a transaction is submitted. Payment card data is highly sensitive; "
           "applications should never store the full card number or the CVV. ShopKart validates card numbers with "
           "the Luhn algorithm and stores only the card brand and the last four digits.")

    h2(doc, "2.4 Web Application Architecture")
    p(doc, "Fielding's Representational State Transfer (REST) architectural style [9] describes a client-server "
           "system in which resources are identified by URLs and manipulated through a uniform interface of HTTP "
           "methods with stateless requests. Modern web applications commonly separate a **single-page application** "
           "(SPA) front end, which renders the user interface in the browser, from a **REST API** back end that "
           "exposes data as JSON. This separation lets the user interface and the server evolve independently and "
           "allows the same API to serve other clients in future.")
    p(doc, "FastAPI [1] is a modern Python web framework built on the ASGI standard that uses Python type hints and "
           "Pydantic [4] models to validate requests and automatically generate OpenAPI documentation. React [2] "
           "is a component-based JavaScript library for building user interfaces, and Vite [5] is a build tool "
           "that provides a fast development server and optimised production bundles. SQLAlchemy [3] is a widely "
           "used Python SQL toolkit and object-relational mapper (ORM), and SQLite [6] is a self-contained, "
           "serverless, transactional SQL database engine.")

    h2(doc, "2.5 Authentication and Security")
    p(doc, "Stateless APIs commonly authenticate requests with **JSON Web Tokens** (JWT), defined in RFC 7519 [10]. "
           "A JWT is a compact, signed token containing claims such as the user identifier and expiry time; the "
           "server verifies the signature on every request without keeping session state. Passwords must never be "
           "stored in plain text. The **bcrypt** algorithm proposed by Provos and Mazi\u00e8res [12] is an adaptive "
           "password hashing function with a built-in salt and configurable cost factor that makes brute-force "
           "attacks expensive.")
    p(doc, "The OWASP Top 10 [11] lists the most critical web application security risks, including broken access "
           "control, cryptographic failures, injection, insecure design and security misconfiguration. The design "
           "of ShopKart addresses these through role-based authorisation on every endpoint, bcrypt hashing, "
           "parameterised queries through the ORM, input validation with Pydantic, upload validation, security "
           "headers and refusal to start in production with a weak secret key.")

    h2(doc, "2.6 Software Engineering Practices")
    p(doc, "Standard software engineering texts [13], [15] emphasise requirement analysis, modular design, UML "
           "modelling and systematic testing. Database design principles described by Elmasri and Navathe [16] "
           "-- entity-relationship modelling, normalisation and integrity constraints -- form the basis of the "
           "database design in this project. Automated testing at the API level, in which each test exercises a "
           "complete request against a fresh database, provides fast feedback on business rules such as stock "
           "reservation, refunds and access control.")

    h2(doc, "2.7 Summary and Research Gap")
    p(doc, "The literature shows that a usable marketplace must combine catalogue discovery, multi-method "
           "payments, per-seller fulfilment, returns and refunds, and administrative control, while protecting "
           "user data and keeping financial records consistent. Commercial platforms provide these features but "
           "are closed systems, and single-store builders do not address multi-seller orders. ShopKart addresses "
           "this gap by providing an open, documented and tested implementation of a multi-vendor marketplace that "
           "demonstrates these concepts using modern, widely adopted technologies.")


# ------------------------------------------------------------------ Chapter 3
def ch3(doc):
    chapter(doc, 3, "System Analysis and Requirements")
    h2(doc, "3.1 Analysis of the Existing System")
    p(doc, "Small sellers commonly sell through physical shops, phone or messaging applications, or by listing on "
           "large third-party marketplaces. Selling through messaging applications involves manual tracking of "
           "orders, payments and stock, with no catalogue search, no order history and no structured returns. "
           "The limitations of such manual or ad-hoc approaches are:")
    bl(doc, [
        "No central catalogue that customers can search, filter and compare.",
        "Manual stock tracking, leading to overselling when several customers order at once.",
        "No consistent record of payments, refunds or seller earnings.",
        "No order tracking or invoice for the customer.",
        "No mechanism for the operator to moderate sellers or products, run promotions or resolve disputes.",
    ])

    h2(doc, "3.2 Proposed System")
    p(doc, "ShopKart is a web-based multi-vendor marketplace with three roles. **Customers** browse products, "
           "manage a cart, wishlist and addresses, pay through several methods, track orders, cancel or return "
           "items and write reviews. **Sellers** run their own store within the platform: they list products, "
           "fulfil their part of each order, handle returns and view analytics. The **administrator** oversees the "
           "platform. All business rules are enforced by the server so that stock, money and order state remain "
           "consistent even when many users act at the same time.")
    p(doc, "The main advantages of the proposed system are a single searchable catalogue across sellers, "
           "automatic stock reservation, automatic refunds to the correct instrument, transparent order timelines, "
           "per-seller fulfilment and a complete audit trail of wallet transactions.")

    h2(doc, "3.3 Feasibility Study")
    h3(doc, "3.3.1 Technical Feasibility")
    p(doc, "The system uses mature open-source technologies (Python, FastAPI, SQLAlchemy, SQLite, React, Vite, "
           "Nginx and Docker) that run on ordinary laptops and common cloud hosts. No specialised hardware is "
           "required. The project is therefore technically feasible.")
    h3(doc, "3.3.2 Economic Feasibility")
    p(doc, "All frameworks and tools used are free and open source, and SQLite does not require a separate database "
           "server. Payments are simulated, so no gateway fees are incurred during development and demonstration. "
           "The only costs for a public deployment would be hosting and a domain name.")
    h3(doc, "3.3.3 Operational Feasibility")
    p(doc, "The user interface follows familiar e-commerce conventions (product grid, cart, checkout, order history) "
           "and works on desktop and mobile browsers. The administrator console uses simple tables with search "
           "and filters. Users therefore require no special training.")

    h2(doc, "3.4 Actors")
    tab(doc, 3, "Actors of the system", ["Actor", "Description"], [
        ["Guest", "An unauthenticated visitor who can browse, search and view products and reviews, and sign up."],
        ["Customer", "A registered buyer who manages a cart, wishlist, addresses and wallet, places and tracks "
                     "orders, cancels or returns items and reviews delivered products."],
        ["Seller", "A registered vendor with a store name who manages products, fulfils order items, handles return "
                   "requests and views analytics and wallet earnings."],
        ["Administrator", "The platform operator who manages users, products, orders, coupons and announcements. "
                          "Administrator accounts cannot be created through public sign-up."],
        ["Payment gateway (simulated)", "An internal component that validates payment details and approves or "
                                        "declines UPI, card and net-banking payments."],
    ], widths=[1.5, 4.2])

    h2(doc, "3.5 Functional Requirements")
    fr = [
        ["FR-01", "Authentication", "Users shall sign up as customer or seller (seller requires store name) and log "
                                    "in with e-mail and password; administrators log in through a separate page."],
        ["FR-02", "Authorisation", "Every protected operation shall be restricted to the appropriate role."],
        ["FR-03", "Profile", "Users shall view and update their profile and change their password."],
        ["FR-04", "Product management", "Sellers shall create, view, update, hide and delete their own products and "
                                        "upload product images."],
        ["FR-05", "Catalogue", "Anyone shall list products with keyword search, category, price range and in-stock "
                               "filters, sorting and pagination, and view product details."],
        ["FR-06", "Reviews", "Customers who have received a product shall add, edit or delete one review per "
                             "product; product rating shall be recalculated."],
        ["FR-07", "Cart", "Customers shall add, update, remove and clear cart items, limited by available stock."],
        ["FR-08", "Wishlist", "Customers shall add products to and remove them from a wishlist."],
        ["FR-09", "Address book", "Customers shall store up to 10 addresses with one default address."],
        ["FR-10", "Coupons", "Customers shall view live coupons and apply a coupon at checkout subject to its rules."],
        ["FR-11", "Checkout & payment", "Customers shall place an order paying by wallet, UPI, card, net banking or "
                                        "COD; stock shall be reserved atomically."],
        ["FR-12", "Order tracking", "Customers shall view orders with item status, timeline and invoice."],
        ["FR-13", "Cancellation", "Customers shall cancel an order before any item is shipped; sellers shall cancel "
                                  "their placed items; the administrator shall cancel undelivered items. Stock "
                                  "shall be restored and prepaid money refunded."],
        ["FR-14", "Returns", "Customers shall request return of delivered items within 7 days; sellers shall approve "
                             "or reject; approved returns shall be refunded."],
        ["FR-15", "Fulfilment", "Sellers shall mark their items shipped, delivered or cancelled following allowed "
                                "transitions."],
        ["FR-16", "Seller earnings", "On delivery, the item amount shall be credited to the seller's wallet."],
        ["FR-17", "Seller analytics", "Sellers shall view statistics and sales analytics for 7, 30 or 90 days."],
        ["FR-18", "Wallet", "Users shall view wallet balance and history; customers shall add money via the "
                            "simulated gateway."],
        ["FR-19", "Notifications", "Users shall receive in-app notifications for order, wallet, product and system "
                                   "events and mark them read."],
        ["FR-20", "Administration", "The administrator shall view statistics; activate/deactivate users; adjust "
                                    "wallets; block products; cancel orders; manage coupons; broadcast messages."],
    ]
    tab(doc, 3, "Functional requirements", ["ID", "Requirement", "Description"], fr, widths=[0.6, 1.3, 3.8])

    h2(doc, "3.6 Non-Functional Requirements")
    tab(doc, 3, "Non-functional requirements", ["Category", "Requirement"], [
        ["Security", "Passwords hashed with bcrypt; JWT (HS256) with 24-hour expiry; role checks on every endpoint; "
                     "login and sign-up rate-limited to 20 requests per minute per IP; card numbers and CVVs never "
                     "stored; uploaded images validated by content; security headers on every response."],
        ["Consistency", "Stock, wallet and coupon usage updated with atomic conditional SQL updates; checkout and "
                        "refunds executed in a single transaction; database check constraints prevent negative "
                        "stock or balance."],
        ["Performance", "Paginated listings (maximum 100 items per page); database indexes on foreign keys; "
                        "SQLite in WAL mode for concurrent reads; static assets cached by Nginx."],
        ["Usability", "Responsive layout for desktop and mobile; friendly error messages; amounts formatted in "
                      "Indian Rupees."],
        ["Maintainability", "Modular routers, shared service layer, typed request/response schemas and automated "
                            "tests."],
        ["Portability", "Runs on Windows, Linux or macOS with Python and Node.js, or as Docker containers."],
        ["Documentation", "Interactive OpenAPI (Swagger) documentation generated automatically at /api/docs."],
    ], widths=[1.3, 4.4])

    h2(doc, "3.7 Hardware and Software Requirements")
    tab(doc, 3, "Software requirements", ["Component", "Requirement"], [
        ["Operating system", "Windows 10/11, Linux or macOS"],
        ["Back-end runtime", "Python 3.12 (3.10 to 3.13 supported)"],
        ["Front-end tooling", "Node.js LTS (18 or later) with npm"],
        ["Database", "SQLite 3 (bundled with Python)"],
        ["Browser", "Any modern browser (Chrome, Edge, Firefox, Safari)"],
        ["Optional deployment", "Docker with Docker Compose"],
        ["Development tools", "Code editor, Git, pytest"],
    ], widths=[1.8, 3.9])
    tab(doc, 3, "Hardware requirements", ["Component", "Recommended minimum"], [
        ["Processor", "Dual-core 64-bit processor"],
        ["Memory", "4 GB RAM (8 GB recommended for development)"],
        ["Storage", "2 GB free disk space for dependencies, database and uploads"],
        ["Network", "Internet connection for installing dependencies; LAN or Internet for clients"],
        ["Client device", "Desktop, laptop or smartphone with a modern browser"],
    ], widths=[1.8, 3.9])

    h2(doc, "3.8 Use Case Diagram")
    cap = N.fig(3, "Use case diagram of ShopKart")
    p(doc, f"{ref(cap)} shows the actors and their principal use cases. Guests can browse, search and view "
           "products and register. Customers, sellers and the administrator authenticate before using their "
           "role-specific functions.")
    from docx_helpers import image
    from bb_common import FIG
    image(doc, str(FIG / "fig_use_case.png"), cap)

    h2(doc, "3.9 Data Flow Diagrams")
    p(doc, "Data flow diagrams model how information moves between external entities, processes and data stores. "
           "The context-level (Level 0) DFD treats the system as a single process, and the Level 1 DFD decomposes "
           "it into its major processes.")
    c0 = fig(doc, 3, "fig_dfd_level0.png", "DFD Level 0 (context diagram)")
    p(doc, f"In {ref(c0)}, customers send registration, search, cart, order, payment, return and review data and "
           "receive product listings, order confirmations, invoices and notifications. Sellers send product and "
           "fulfilment data and receive orders, return requests, analytics and earnings. The administrator sends "
           "management commands and receives statistics and reports. The simulated payment gateway receives "
           "payment requests and returns approval or decline results.")
    c1 = fig(doc, 3, "fig_dfd_level1.png", "DFD Level 1")
    p(doc, f"{ref(c1)} decomposes the system into processes for authentication, catalogue management, cart and "
           "wishlist, checkout and payment, order fulfilment, returns and refunds, wallet, notifications and "
           "administration, together with the data stores they read and update.")


# ------------------------------------------------------------------ Chapter 4
def ch4(doc):
    chapter(doc, 4, "System Design and Architecture")
    h2(doc, "4.1 System Architecture")
    p(doc, "ShopKart follows a three-tier client-server architecture: a presentation tier (React single-page "
           "application running in the browser), an application tier (FastAPI REST API) and a data tier (SQLite "
           "database and an uploads directory for product images). The tiers communicate over HTTP using JSON, and "
           "the API is stateless: every request carries a JWT in the Authorization header.")
    cap = fig(doc, 4, "fig_architecture.png", "System architecture of ShopKart")
    p(doc, f"As shown in {ref(cap)}, in development the Vite development server proxies /api and /uploads "
           "requests to Uvicorn; in production Nginx serves the compiled front end and reverse-proxies the same "
           "paths to the API container. Inside the API, routers validate requests with Pydantic schemas, use "
           "dependencies for authentication and database sessions, and delegate shared business rules to a "
           "service layer that works with SQLAlchemy models.")

    h2(doc, "4.2 Component Design")
    cap = fig(doc, 4, "fig_component.png", "Component diagram")
    p(doc, f"{ref(cap)} shows the main software components. The back-end package is organised as follows:")
    tab(doc, 4, "Back-end modules", ["Module", "Responsibility"], [
        ["main.py", "Creates the FastAPI application, CORS and security-header middleware, exception handlers, "
                    "router registration, health check and /uploads static mount."],
        ["config.py", "Typed settings loaded from environment variables (.env) with production safety checks."],
        ["database.py", "SQLAlchemy engine and session factory; enables SQLite foreign keys and WAL mode."],
        ["models.py", "ORM models for the 13 tables and the enumerations used by the system."],
        ["schemas.py", "Pydantic request and response models with validation rules."],
        ["security.py", "bcrypt password hashing and JWT creation and verification."],
        ["deps.py", "Dependencies for database sessions, current user, role checks and rate limiting."],
        ["services.py", "Shared business logic: stock reservation, wallet credit/debit, cancellation and refunds, "
                        "order status, coupons, notifications and order events."],
        ["payments.py", "Simulated payment gateway with Luhn validation, card brand detection and sandbox declines."],
        ["routers/", "13 routers: auth, users, products, reviews, seller, cart, wishlist, addresses, coupons, "
                     "orders, wallet, notifications, admin."],
        ["migrations.py", "Adds missing columns to existing databases at start-up."],
        ["seed.py, create_admin.py", "Demo data loader and command-line administrator creation."],
    ], widths=[1.6, 4.1])
    tab(doc, 4, "Front-end modules", ["Folder", "Contents"], [
        ["api/client.js", "Fetch wrapper that adds the JWT, parses JSON and normalises error messages."],
        ["context/", "AuthContext (user and token), CartContext (cart count), WishlistContext (wishlisted ids), "
                     "ToastContext (pop-up messages)."],
        ["components/", "Navbar, ProtectedRoute, ProductCard, ProductImage, ProductReviews, StarRating, "
                        "WishlistButton, PaymentOptions, AddressBook, NotificationBell, SellerAnalytics, Loader, "
                        "AuthShell, RotatingWord."],
        ["pages/", "Home, ProductDetail, Cart, Orders, OrderDetail, Invoice, Wallet, Wishlist, Notifications, "
                   "Settings, Login, Signup, NotFound."],
        ["pages/seller/", "SellerDashboard, SellerProducts, ProductForm, SellerOrders, SellerReturns."],
        ["pages/admin/", "AdminDashboard, AdminUsers, AdminProducts, AdminOrders, AdminCoupons, Pager."],
        ["utils/format.js", "Currency (INR) and date formatting helpers."],
    ], widths=[1.6, 4.1])

    h2(doc, "4.3 Class Diagram")
    cap = fig(doc, 4, "fig_class.png", "Class diagram of the domain model")
    p(doc, f"{ref(cap)} shows the principal domain classes and their associations. A User may act as a customer, "
           "seller or administrator according to its role. A seller owns many Products. A customer owns cart "
           "items, wishlist items, addresses, reviews, wallet transactions and orders. An Order consists of "
           "OrderItems, each belonging to one seller, and has a timeline of OrderEvents. A delivered OrderItem may "
           "have at most one ReturnRequest.")

    h2(doc, "4.4 Sequence Diagram: Checkout")
    cap = fig(doc, 4, "fig_sequence_checkout.png", "Sequence diagram for checkout")
    p(doc, f"{ref(cap)} shows the checkout interaction. The client posts the shipping details, payment details and "
           "optional coupon. The server reads the cart, validates availability and the coupon, reserves stock for "
           "each line with an atomic conditional update, redeems the coupon, creates the order and its items, "
           "charges the selected payment method, clears the cart, records an order event and notifies the buyer "
           "and each seller. Any failure (insufficient stock, declined payment, insufficient wallet balance) rolls "
           "back the whole transaction so that no partial order is left behind.")

    h2(doc, "4.5 Activity Diagram: Order Life Cycle")
    cap = fig(doc, 4, "fig_activity_order.png", "Activity diagram of the order life cycle")
    p(doc, f"{ref(cap)} shows the activities from browsing and checkout through seller fulfilment, delivery, "
           "optional return request and seller decision, including the refund paths.")

    h2(doc, "4.6 State Diagram: Order Item")
    cap = fig(doc, 4, "fig_state_item.png", "State diagram of an order item")
    p(doc, f"Each order item moves through the states shown in {ref(cap)}. A placed item can be shipped by "
           "the seller or cancelled by the customer, the seller or the administrator; a shipped item can be "
           "delivered by the seller or cancelled by the administrator; a delivered item becomes returned when the "
           "seller approves a return request raised within seven days of delivery. The overall order status (placed, processing, completed or cancelled) is "
           "derived from the statuses of its items.")

    h2(doc, "4.7 Deployment Diagram")
    cap = fig(doc, 4, "fig_deployment.png", "Deployment diagram (Docker)")
    p(doc, f"{ref(cap)} shows the containerised deployment defined in docker-compose.yml. The web container runs "
           "Nginx 1.27 and serves the compiled React application, applies caching, gzip compression and security "
           "headers, and proxies /api/ and /uploads/ to the API container. The API container runs Uvicorn with "
           "FastAPI as a non-root user and exposes a health check. Two named volumes, data and uploads, persist "
           "the SQLite database file and uploaded images.")

    h2(doc, "4.8 API Design")
    p(doc, "All endpoints are grouped under the /api prefix and follow REST conventions: GET for retrieval, POST for "
           "creation and actions, PUT/PATCH for updates and DELETE for removal. Responses are JSON; errors use the "
           "form {\"detail\": message} with appropriate HTTP status codes (400 validation or rule violation, 401 "
           "unauthenticated, 402 payment declined, 403 forbidden, 404 not found, 409 conflict, 422 schema "
           "validation, 429 rate limited). The complete list of 66 endpoints is given in Appendix A.")
    tab(doc, 4, "API routers", ["Router (prefix)", "Endpoints", "Main users"], [
        ["/api/auth", "3", "Public"], ["/api/users", "3", "All authenticated users"],
        ["/api/products", "3", "Public"], ["/api/products/{id}/reviews", "4", "Public / customer"],
        ["/api/seller", "13", "Seller"], ["/api/cart", "5", "Customer"], ["/api/wishlist", "4", "Customer"],
        ["/api/addresses", "5", "Customer"], ["/api/coupons", "2", "Customer"], ["/api/orders", "5", "Customer"],
        ["/api/wallet", "2", "Authenticated / customer"], ["/api/notifications", "4", "All authenticated users"],
        ["/api/admin", "13", "Administrator"], ["Total", "66", ""],
    ], widths=[2.2, 1.0, 2.5])

    h2(doc, "4.9 Security Design")
    bl(doc, [
        "**Authentication:** passwords are hashed with bcrypt; a JWT signed with HS256 and valid for 1440 minutes "
        "is issued at login and stored by the client.",
        "**Authorisation:** FastAPI dependencies (CurrentCustomer, CurrentSeller, CurrentAdmin) reject requests "
        "from the wrong role with HTTP 403; deactivated users are rejected with HTTP 401. Sellers can access only "
        "their own products, order items and returns.",
        "**Administrator protection:** administrator accounts cannot be created through sign-up, customer/seller "
        "login rejects administrator accounts, and administrators cannot deactivate or modify other administrators.",
        "**Rate limiting:** an in-memory sliding-window limiter allows 20 authentication attempts per minute per "
        "client IP and returns HTTP 429 when exceeded.",
        "**Input validation:** Pydantic schemas validate types, lengths and patterns (10-digit Indian mobile "
        "number, 6-digit PIN code, UPI ID format, card expiry and CVV); search terms are escaped for LIKE queries.",
        "**Upload validation:** images are limited to 5 MB, checked by their file signature (JPEG, PNG, GIF, WebP) "
        "and saved under random names.",
        "**Payment data:** card numbers and CVVs are used only in memory for validation; orders store a masked "
        "summary (brand and last four digits). Validation errors never echo submitted values.",
        "**Transport and headers:** CORS is restricted to configured origins; responses carry "
        "X-Content-Type-Options, X-Frame-Options and Referrer-Policy headers.",
        "**Configuration:** in production the server refuses to start with a weak or default secret key.",
    ])
