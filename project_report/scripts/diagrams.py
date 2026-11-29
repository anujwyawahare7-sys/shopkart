"""Generate all system/UML diagrams for the project report as PNG files."""

from draw import (
    BLUE,
    BLUE_EDGE,
    GREEN,
    GREEN_EDGE,
    GREY,
    GREY_EDGE,
    INK,
    ORANGE,
    ORANGE_EDGE,
    PURPLE,
    PURPLE_EDGE,
    Diagram,
    bottom,
    center,
    edge_point,
    left,
    right,
    top,
)


# ---------------------------------------------------------------- architecture
def architecture():
    d = Diagram(10, 9.4)
    d.text(5, 9.15, "ShopKart - Three-Tier System Architecture", fs=12, bold=True)

    # Presentation tier
    d.box(0.3, 6.75, 9.4, 2.05, "", fc=BLUE, ec=BLUE_EDGE, lw=1.4)
    d.text(0.45, 8.62, "PRESENTATION TIER  (Web browser)", fs=9, bold=True, ha="left", color=BLUE_EDGE)
    d.box(0.55, 7.0, 8.9, 1.4, "", fc="white", ec=BLUE_EDGE)
    d.text(5.0, 8.22, "React 18 Single Page Application (built with Vite 6, routed with React Router 6)", fs=8.5, bold=True)
    for i, (label) in enumerate([
        "Customer pages\nHome, Product, Cart,\nOrders, Wallet, Wishlist",
        "Seller pages\nDashboard, Products,\nOrders, Returns",
        "Admin pages\nDashboard, Users,\nProducts, Orders, Coupons",
        "Context stores\nAuth, Cart,\nWishlist, Toast",
        "API client\nfetch + JWT bearer\n(api/client.js)",
    ]):
        d.box(0.7 + i * 1.75, 7.12, 1.6, 0.92, label, fc=BLUE, ec=BLUE_EDGE, fs=7)

    # Web tier
    d.box(0.3, 5.55, 9.4, 0.85, "", fc=GREEN, ec=GREEN_EDGE, lw=1.4)
    d.text(0.45, 6.25, "WEB TIER", fs=9, bold=True, ha="left", color=GREEN_EDGE)
    d.box(1.6, 5.65, 7.9, 0.5,
          "Nginx 1.27: serves static build  |  reverse proxy /api and /uploads  |  gzip  |  security headers",
          fc="white", ec=GREEN_EDGE, fs=8)

    # Application tier
    d.box(0.3, 1.95, 9.4, 3.25, "", fc=ORANGE, ec=ORANGE_EDGE, lw=1.4)
    d.text(0.45, 5.05, "APPLICATION TIER  (FastAPI on Uvicorn, Python 3.12)", fs=9, bold=True, ha="left", color=ORANGE_EDGE)
    for i, label in enumerate(["CORS middleware", "Security headers\nmiddleware", "Validation error\nhandler", "Auth rate limiter\n(20 req/min/IP)"]):
        d.box(0.55 + i * 2.3, 4.2, 2.1, 0.6, label, fc="white", ec=ORANGE_EDGE, fs=7.5)
    d.box(0.55, 3.45, 8.9, 0.6,
          "13 API routers: auth, users, products, reviews, wishlist, addresses, cart, coupons, orders, wallet, seller, admin, notifications",
          fc="white", ec=ORANGE_EDGE, fs=7.5)
    for i, label in enumerate([
        "Dependencies\nJWT decode, role guard\n(customer/seller/admin)",
        "Pydantic schemas\nrequest validation &\nresponse models",
        "Business services\nwallet, stock, coupons,\norder status, notices",
        "Payment simulator\nUPI, card (Luhn),\nnet banking",
    ]):
        d.box(0.55 + i * 2.3, 2.1, 2.1, 1.15, label, fc="white", ec=ORANGE_EDGE, fs=7.3)

    # Data tier
    d.box(0.3, 0.15, 9.4, 1.45, "", fc=GREY, ec=GREY_EDGE, lw=1.4)
    d.text(0.45, 1.45, "DATA TIER", fs=9, bold=True, ha="left", color=GREY_EDGE)
    orm = d.box(0.7, 0.35, 2.8, 0.85, "SQLAlchemy 2.0 ORM\n(13 mapped models)", fc="white", ec=GREY_EDGE, fs=8)
    db = d.cylinder(5.4, 0.78, 2.3, 1.0, "SQLite database\necommerce.db (WAL)", fc="white")
    fs_ = d.box(7.3, 0.35, 2.1, 0.85, "File storage\nuploads/ (images)", fc="white", ec=GREY_EDGE, fs=8)
    d.arrow(right(orm), (4.25, 0.78), style="<|-|>")

    # Inter-tier arrows
    d.arrow((5.0, 6.75), (5.0, 6.4), "HTTP / JSON", style="<|-|>", t=0.5, off=(0.75, 0), z=8, label_bg=None)
    d.arrow((5.0, 5.55), (5.0, 5.2), "proxied /api, /uploads", style="<|-|>", t=0.5, off=(1.1, 0), z=8,
            label_bg=None)
    d.arrow((2.1, 1.95), (2.1, 1.6), "ORM queries", style="<|-|>", off=(0.7, 0), z=8, label_bg=None)
    d.arrow((8.35, 1.95), (8.35, 1.6), "image files", style="<|-|>", off=(0.65, 0), z=8, label_bg=None)
    return d.save("fig_architecture")


# ---------------------------------------------------------------- use case
def use_case():
    d = Diagram(11.2, 11.0)
    d.text(5.6, 10.8, "Use Case Diagram - ShopKart", fs=12, bold=True)
    d.box(1.75, 0.25, 7.7, 8.85, "", fc="#fbfcff", ec=INK, lw=1.3, rounded=False, z=0)
    d.text(5.6, 0.45, "ShopKart E-Commerce System", fs=9.5, bold=True)

    shared = [(3.1, 8.2, "Register / Login"), (5.6, 8.2, "Update profile\n& password"), (8.1, 8.2, "View\nnotifications")]
    shared_shapes = [d.ellipse(x, y, 2.2, 0.62, t, fc="#fff8e1") for x, y, t in shared]

    cust = ["Browse, search &\nfilter products", "View product\n& reviews", "Manage cart", "Manage wishlist",
            "Apply coupon", "Checkout & pay", "Track order /\nprint invoice", "Cancel order", "Request return",
            "Write review", "Wallet & top-up", "Manage address book"]
    cust_shapes = []
    for i, t in enumerate(cust):
        cust_shapes.append(d.ellipse(3.55, 7.3 - i * 0.6, 2.75, 0.5, t, fc=BLUE, fs=7.8))
    seller = ["Manage products", "Upload product image", "Ship / deliver /\ncancel items", "Approve / reject\nreturns",
              "View sales analytics", "View earnings (wallet)"]
    admin = ["View dashboard\nstatistics", "Activate / deactivate\nusers, adjust wallet", "Block / unblock\nproducts",
             "Search & cancel\norders", "Create / toggle\ncoupons", "Broadcast\nannouncement"]
    seller_shapes = [d.ellipse(7.65, 7.3 - i * 0.6, 2.75, 0.5, t, fc=GREEN, fs=7.8) for i, t in enumerate(seller)]
    admin_shapes = [d.ellipse(7.65, 3.6 - i * 0.6, 2.75, 0.5, t, fc=PURPLE, fs=7.8) for i, t in enumerate(admin)]

    d.actor(0.8, 4.2, "Customer")
    d.actor(10.4, 5.85, "Seller")
    d.actor(10.4, 2.1, "Admin")
    d.actor(5.6, 10.05, "Registered user")

    for s in cust_shapes:
        d.line((1.05, 4.3), left(s))
    for s in seller_shapes:
        d.line((10.15, 5.95), right(s))
    for s in admin_shapes:
        d.line((10.15, 2.2), right(s))
    for s in shared_shapes:
        d.line((5.6, 9.55), edge_point(s, (5.6, 9.55), "ellipse"))

    # generalisation: each role is a registered user
    d.path([(0.8, 4.85), (0.8, 10.05), (5.25, 10.05)], style="-|>", ms=16)
    d.path([(10.4, 6.5), (10.4, 10.05), (5.95, 10.05)], style="-|>", ms=16)
    d.line((10.4, 2.75), (10.75, 2.75))
    d.line((10.75, 2.75), (10.75, 10.05))
    d.line((10.75, 10.05), (10.4, 10.05))
    d.text(1.1, 9.85, "generalisation", fs=7, italic=True, ha="left")

    # extend relationships
    d.arrow((3.55 + 0.05, 7.3 - 4 * 0.6 - 0.25), (3.55 + 0.05, 7.3 - 5 * 0.6 + 0.25), ls="--", style="-|>", ms=8)
    d.text(4.1, 7.3 - 4.5 * 0.6, "«extend»", fs=6.5, italic=True, bg="#fbfcff")
    d.arrow((7.65, 7.3 - 1 * 0.6 + 0.25), (7.65, 7.3 - 0 * 0.6 - 0.25), ls="--", style="-|>", ms=8)
    d.text(8.15, 7.3 - 0.5 * 0.6, "«extend»", fs=6.5, italic=True, bg="#fbfcff")
    return d.save("fig_use_case")


# ---------------------------------------------------------------- DFD level 0
def dfd0():
    d = Diagram(10, 7.2)
    d.text(5, 6.95, "Data Flow Diagram - Level 0 (Context Diagram)", fs=12, bold=True)
    p = d.circle(5, 3.3, 1.35, "0.0\nShopKart\nE-Commerce\nSystem", fc=ORANGE, ec=ORANGE_EDGE, fs=10, bold=True)
    cu = d.box(0.2, 2.9, 1.7, 0.8, "CUSTOMER", fc=BLUE, ec=BLUE_EDGE, bold=True, rounded=False)
    se = d.box(8.1, 2.9, 1.7, 0.8, "SELLER", fc=GREEN, ec=GREEN_EDGE, bold=True, rounded=False)
    ad = d.box(4.15, 5.65, 1.7, 0.8, "ADMIN", fc=PURPLE, ec=PURPLE_EDGE, bold=True, rounded=False)

    d.arrow((1.9, 3.55), (3.72, 3.75),
            "registration & login, search\nqueries, cart items, shipping\n& payment details, coupons,\nreviews, return requests",
            fs=6.8, t=0.5, off=(0, 0.75))
    d.arrow((3.72, 2.85), (1.9, 3.05),
            "product listings, order\nconfirmation, invoice,\ntracking timeline, refunds,\nnotifications",
            fs=6.8, t=0.5, off=(0, -0.78))
    d.arrow((8.1, 3.55), (6.28, 3.75),
            "product details & images,\nstock & price updates,\nitem status (ship/deliver),\nreturn decisions",
            fs=6.8, t=0.5, off=(0, 0.75))
    d.arrow((6.28, 2.85), (8.1, 3.05),
            "new-order alerts, sales\nanalytics, earnings credited\nto wallet, return requests",
            fs=6.8, t=0.5, off=(0, -0.72))
    d.arrow((4.75, 5.65), (4.75, 4.6),
            "user / product moderation,\ncoupons, order cancellation,\nwallet adjustment, broadcasts",
            fs=6.8, t=0.5, off=(-1.55, 0))
    d.arrow((5.25, 4.6), (5.25, 5.65), "dashboard statistics,\nuser / product / order lists",
            fs=6.8, t=0.5, off=(1.35, 0))
    return d.save("fig_dfd_level0")


# ---------------------------------------------------------------- DFD level 1
def dfd1():
    d = Diagram(12.2, 11.6)
    d.text(6.1, 11.35, "Data Flow Diagram - Level 1", fs=12, bold=True)
    sx, sw, sh = 5.0, 2.25, 0.46
    stores = {}
    names = [("D1", "Users"), ("D2", "Products"), ("D3", "Cart & Wishlist"), ("D4", "Coupons"),
             ("D5", "Orders, Items, Events"), ("D6", "Wallet Transactions"), ("D7", "Reviews"),
             ("D8", "Return Requests"), ("D9", "Notifications")]
    for i, (ident, label) in enumerate(names):
        y = 10.3 - i * 1.18
        stores[ident] = d.store(sx, y, sw, sh, ident, label, fs=7.8)

    def sl(ident, dy=0.0):
        x, y, w, h = stores[ident]
        return (x, y + h / 2 + dy)

    def sr(ident, dy=0.0):
        x, y, w, h = stores[ident]
        return (x + w, y + h / 2 + dy)

    r = 0.66
    lp = {
        "1.0": (3.1, 10.5, "1.0\nAuthenticate\n& register"),
        "2.0": (3.1, 8.5, "2.0\nBrowse, search\n& filter"),
        "3.0": (3.1, 6.6, "3.0\nManage cart\n& wishlist"),
        "4.0": (3.1, 4.5, "4.0\nCheckout &\npayment"),
        "5.0": (3.1, 2.0, "5.0\nReview &\nreturn request"),
    }
    rp = {
        "6.0": (9.1, 9.4, "6.0\nManage\nproducts"),
        "7.0": (9.1, 5.9, "7.0\nFulfil items &\nresolve returns"),
        "8.0": (9.1, 2.3, "8.0\nAdminister\nplatform"),
    }
    P = {}
    for k, (x, y, t) in {**lp, **rp}.items():
        P[k] = d.circle(x, y, r, t, fc=ORANGE, ec=ORANGE_EDGE, fs=7.3)

    def pr(k):
        return (P[k][0] + 2 * r, P[k][1] + r)

    def pl(k):
        return (P[k][0], P[k][1] + r)

    def ptoward(k, pt):
        return edge_point(P[k], pt, "ellipse")

    both, read, write = "<|-|>", "<|-", "-|>"

    def link(k, ident, style, dy=0.0, side="L"):
        target = sl(ident, dy) if side == "L" else sr(ident, dy)
        src = ptoward(k, target)
        d.arrow(src, target, style=style, ms=9, lw=0.9)

    link("1.0", "D1", both)
    link("2.0", "D2", read, -0.08)
    link("2.0", "D7", read, 0.1)
    link("3.0", "D3", both)
    link("3.0", "D2", read, 0.08)
    link("4.0", "D3", read, -0.1)
    link("4.0", "D2", both, -0.16)
    link("4.0", "D4", both)
    link("4.0", "D5", write, 0.1)
    link("4.0", "D6", write, 0.1)
    link("4.0", "D9", write, 0.1)
    link("5.0", "D5", read, -0.12)
    link("5.0", "D7", write, -0.1)
    link("5.0", "D8", write)

    link("6.0", "D2", both, 0.0, "R")
    link("7.0", "D5", both, 0.0, "R")
    link("7.0", "D8", both, 0.08, "R")
    link("7.0", "D6", write, 0.0, "R")
    link("7.0", "D2", write, -0.12, "R")
    link("7.0", "D9", write, 0.12, "R")
    link("8.0", "D1", both, -0.12, "R")
    link("8.0", "D2", both, 0.14, "R")
    link("8.0", "D4", both, -0.1, "R")
    link("8.0", "D5", both, -0.1, "R")
    link("8.0", "D9", write, -0.12, "R")

    cu = d.box(0.1, 5.9, 1.35, 0.75, "CUSTOMER", fc=BLUE, ec=BLUE_EDGE, bold=True, rounded=False, fs=8.5)
    se = d.box(10.75, 7.3, 1.35, 0.75, "SELLER", fc=GREEN, ec=GREEN_EDGE, bold=True, rounded=False, fs=8.5)
    ad = d.box(10.75, 1.9, 1.35, 0.75, "ADMIN", fc=PURPLE, ec=PURPLE_EDGE, bold=True, rounded=False, fs=8.5)
    for k, lbl in [("1.0", "credentials"), ("2.0", "search, filters"), ("3.0", "items"), ("4.0", "address,\npayment"),
                   ("5.0", "rating,\nreason")]:
        src = right(cu)
        dst = ptoward(k, src)
        d.arrow(src, dst, style="<|-|>", ms=9, lw=0.9, label=lbl, fs=6.5, t=0.55)
    for k, lbl in [("6.0", "product data,\nimages"), ("7.0", "status updates,\nreturn decisions")]:
        src = left(se)
        d.arrow(src, ptoward(k, src), style="<|-|>", ms=9, lw=0.9, label=lbl, fs=6.5, t=0.5)
    src = left(ad)
    d.arrow(src, ptoward("8.0", src), style="<|-|>", ms=9, lw=0.9, label="moderation,\ncoupons, broadcasts", fs=6.5, t=0.5,
            off=(0, 0.3))
    d.text(6.1, 0.15, "Arrow heads show direction of data flow (double-headed = read and write).", fs=7, italic=True)
    return d.save("fig_dfd_level1")


# ---------------------------------------------------------------- ER diagram
def er():
    d = Diagram(15.2, 10.0)
    d.text(7.3, 9.75, "Entity Relationship Diagram - ShopKart", fs=12, bold=True)
    ew, eh = 2.0, 0.6
    E = {}

    def ent(name, cx, cy):
        E[name] = d.cbox(cx, cy, ew, eh, name, fc=BLUE, ec=BLUE_EDGE, bold=True, fs=8.5, rounded=False, z=4)

    ent("USER", 4.8, 5.6)
    ent("PRODUCT", 10.0, 5.6)
    ent("REVIEW", 7.4, 8.9)
    ent("ADDRESS", 1.1, 8.8)
    ent("NOTIFICATION", 1.1, 4.6)
    ent("COUPON", 1.1, 2.9)
    ent("ORDER_EVENT", 1.1, 0.7)
    ent("ORDER", 4.8, 2.4)
    ent("ORDER_ITEM", 10.0, 2.4)
    ent("RETURN_REQUEST", 14.0, 2.4)
    E["WALLET_TRANSACTION"] = d.cbox(1.1, 6.8, ew, eh, "WALLET_TRANSACTION", fc=BLUE, ec=BLUE_EDGE, bold=True, fs=7.6,
                                     rounded=False, z=4)

    def rel(a, b, label, ca, cb, pos=None):
        pa, pb = center(E[a]), center(E[b])
        mid = pos or ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        dm = d.diamond(mid[0], mid[1], 1.25, 0.62, label, fc=ORANGE, ec=ORANGE_EDGE, fs=7, z=4)
        for ent_name, card in ((a, ca), (b, cb)):
            c = center(E[ent_name])
            d.line(mid, c, lw=1.1, z=1)
            ep = edge_point(E[ent_name], mid)
            vx, vy = mid[0] - ep[0], mid[1] - ep[1]
            n = (vx ** 2 + vy ** 2) ** 0.5 or 1
            lx, ly = ep[0] + vx / n * 0.22 - vy / n * 0.13, ep[1] + vy / n * 0.22 + vx / n * 0.13
            d.text(lx, ly, card, fs=8, bold=True, color="#b00020", z=7)

    rel("USER", "PRODUCT", "sells", "1", "N")
    rel("USER", "PRODUCT", "adds to\ncart", "M", "N", pos=(7.4, 7.0))
    rel("USER", "PRODUCT", "wishlists", "M", "N", pos=(7.4, 4.2))
    rel("USER", "REVIEW", "writes", "1", "N", pos=(5.35, 7.75))
    rel("PRODUCT", "REVIEW", "receives", "1", "N", pos=(9.45, 7.75))
    rel("USER", "ADDRESS", "saves", "1", "N")
    rel("USER", "WALLET_TRANSACTION", "has", "1", "N")
    rel("USER", "NOTIFICATION", "receives", "1", "N")
    rel("USER", "ORDER", "places", "1", "N")
    rel("ORDER", "ORDER_ITEM", "contains", "1", "N")
    rel("PRODUCT", "ORDER_ITEM", "ordered\nas", "1", "N")
    rel("ORDER", "COUPON", "uses", "N", "1")
    rel("ORDER", "ORDER_EVENT", "tracked\nby", "1", "N")
    rel("ORDER_ITEM", "RETURN_REQUEST", "returned\nvia", "1", "0..1")
    d.text(7.3, 0.25, "USER also links to ORDER_ITEM (as seller) and RETURN_REQUEST (as buyer and seller); "
                      "see the database relationship diagram.", fs=7, italic=True)
    return d.save("fig_er")


# ---------------------------------------------------------------- DB relationship (physical schema)
TABLES = {
    "users": ["id INTEGER PK", "email VARCHAR(255) UQ", "password_hash VARCHAR(255)", "full_name VARCHAR(120)",
              "phone VARCHAR(20)", "role ENUM", "store_name VARCHAR(120)", "address_line VARCHAR(255)",
              "city VARCHAR(80)", "state VARCHAR(80)", "pincode VARCHAR(10)", "wallet_balance NUMERIC(12,2)",
              "is_active BOOLEAN", "created_at DATETIME", "updated_at DATETIME"],
    "addresses": ["id INTEGER PK", "user_id INTEGER FK", "label VARCHAR(30)", "full_name VARCHAR(120)",
                  "phone VARCHAR(20)", "address_line VARCHAR(255)", "city VARCHAR(80)", "state VARCHAR(80)",
                  "pincode VARCHAR(10)", "is_default BOOLEAN", "created_at / updated_at"],
    "wallet_transactions": ["id INTEGER PK", "user_id INTEGER FK", "type ENUM", "amount NUMERIC(12,2)",
                            "balance_after NUMERIC(12,2)", "description VARCHAR(255)", "reference VARCHAR(100)",
                            "created_at DATETIME"],
    "notifications": ["id INTEGER PK", "user_id INTEGER FK", "type ENUM", "title VARCHAR(150)",
                      "message VARCHAR(500)", "link VARCHAR(255)", "is_read BOOLEAN", "created_at DATETIME"],
    "wishlist_items": ["id INTEGER PK", "user_id INTEGER FK", "product_id INTEGER FK", "created_at DATETIME"],
    "cart_items": ["id INTEGER PK", "user_id INTEGER FK", "product_id INTEGER FK", "quantity INTEGER",
                   "created_at / updated_at"],
    "products": ["id INTEGER PK", "seller_id INTEGER FK", "name VARCHAR(200)", "description TEXT",
                 "category VARCHAR(50)", "price NUMERIC(12,2)", "stock INTEGER", "image_url VARCHAR(500)",
                 "is_active BOOLEAN", "is_blocked BOOLEAN", "rating_avg NUMERIC(3,2)", "rating_count INTEGER",
                 "created_at / updated_at"],
    "reviews": ["id INTEGER PK", "product_id INTEGER FK", "user_id INTEGER FK", "rating INTEGER (1-5)",
                "title VARCHAR(120)", "comment TEXT", "created_at / updated_at"],
    "coupons": ["id INTEGER PK", "code VARCHAR(30) UQ", "description VARCHAR(200)", "discount_type ENUM",
                "value NUMERIC(12,2)", "max_discount NUMERIC(12,2)", "min_order_amount NUMERIC(12,2)",
                "expires_at DATETIME", "usage_limit INTEGER", "per_user_limit INTEGER", "used_count INTEGER",
                "is_active BOOLEAN", "created_at / updated_at"],
    "orders": ["id INTEGER PK", "buyer_id INTEGER FK", "status ENUM", "total_amount NUMERIC(12,2)",
               "refunded_amount NUMERIC(12,2)", "shipping_name VARCHAR(120)", "shipping_phone VARCHAR(20)",
               "shipping_address VARCHAR(500)", "payment_method ENUM", "payment_status ENUM",
               "payment_summary VARCHAR(120)", "payment_reference VARCHAR(40)", "coupon_code VARCHAR(30)",
               "discount_amount NUMERIC(12,2)", "created_at / updated_at"],
    "order_items": ["id INTEGER PK", "order_id INTEGER FK", "product_id INTEGER FK", "seller_id INTEGER FK",
                    "product_name VARCHAR(200)", "product_image_url VARCHAR(500)", "unit_price NUMERIC(12,2)",
                    "quantity INTEGER", "subtotal NUMERIC(12,2)", "discount NUMERIC(12,2)", "status ENUM",
                    "delivered_at DATETIME", "updated_at DATETIME"],
    "order_events": ["id INTEGER PK", "order_id INTEGER FK", "order_item_id INTEGER FK", "status VARCHAR(30)",
                     "message VARCHAR(300)", "created_at DATETIME"],
    "return_requests": ["id INTEGER PK", "order_item_id INTEGER FK UQ", "order_id INTEGER FK",
                        "buyer_id INTEGER FK", "seller_id INTEGER FK", "reason VARCHAR(40)", "comment VARCHAR(500)",
                        "status ENUM", "seller_note VARCHAR(300)", "refund_amount NUMERIC(12,2)",
                        "resolved_at DATETIME", "created_at / updated_at"],
}

FKS = [
    ("addresses", "user_id", "users"),
    ("wallet_transactions", "user_id", "users"),
    ("notifications", "user_id", "users"),
    ("wishlist_items", "user_id", "users"),
    ("wishlist_items", "product_id", "products"),
    ("cart_items", "user_id", "users"),
    ("cart_items", "product_id", "products"),
    ("products", "seller_id", "users"),
    ("reviews", "product_id", "products"),
    ("reviews", "user_id", "users"),
    ("orders", "buyer_id", "users"),
    ("order_items", "order_id", "orders"),
    ("order_items", "product_id", "products"),
    ("order_items", "seller_id", "users"),
    ("order_events", "order_id", "orders"),
    ("order_events", "order_item_id", "order_items"),
    ("return_requests", "order_item_id", "order_items"),
    ("return_requests", "order_id", "orders"),
    ("return_requests", "buyer_id", "users"),
    ("return_requests", "seller_id", "users"),
]


def db_relationship():
    W, H = 16.5, 13.2
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Database Relationship Diagram (physical schema, SQLite)", fs=12, bold=True)
    col_x = [0.25, 4.25, 8.65, 13.1]
    tw = [3.0, 3.0, 2.85, 3.0]
    layout = [
        ["addresses", "wallet_transactions", "notifications", "wishlist_items"],
        ["users", "cart_items", "coupons"],
        ["products", "reviews"],
        ["orders", "order_items", "order_events", "return_requests"],
    ]
    rh, hh, gap = 0.19, 0.3, 0.32
    pos = {}  # table -> (col, x, y_top, w)
    rows = {}
    top_y = H - 1.5
    for ci, tables in enumerate(layout):
        y = top_y
        for t in tables:
            cols = TABLES[t]
            h = hh + rh * len(cols)
            x, w = col_x[ci], tw[ci]
            d.box(x, y - h, w, h, "", fc="white", ec=BLUE_EDGE, rounded=False, lw=1.1, z=4)
            d.box(x, y - hh, w, hh, t, fc=BLUE_EDGE, ec=BLUE_EDGE, rounded=False, fs=8, bold=True, color="white", z=4)
            for ri, c in enumerate(cols):
                cy = y - hh - rh * (ri + 0.5)
                name = c.split(" ")[0]
                rows[(t, name)] = cy
                bold = " PK" in c
                fk = " FK" in c
                d.text(x + 0.08, cy, c, fs=6.4, ha="left", bold=bold, color="#8a1c1c" if fk else INK, z=6)
            pos[t] = (ci, x, y, w)
            y -= h + gap

    # gutters between columns
    gut = [(col_x[i] + tw[i], col_x[i + 1]) for i in range(3)]
    lane_y = top_y + 0.12
    used = {}

    def gx(g):
        a, b = gut[g]
        k = used.get(g, 0)
        used[g] = k + 1
        return a + 0.12 + k * 0.1

    lanes = [0]
    colors = ["#2c4f86", "#b26a00", "#2e7d32", "#5e35b1", "#8a1c1c", "#00796b", "#6d4c41"]
    for i, (src, col, dst) in enumerate(FKS):
        color = colors[i % len(colors)]
        sc, sx, _, sw = pos[src]
        dc, dx, _, dw = pos[dst]
        ys = rows[(src, col)]
        yd = rows[(dst, "id")]
        if sc == dc:
            g = sc if sc < 3 else 2
            if sc == 3:
                # same last column: use the left gutter (the area right of it is outside the figure)
                x = gx(2)
                pts = [(sx, ys), (x, ys), (x, yd), (dx, yd)]
            else:
                x = gx(g)
                pts = [(sx + sw, ys), (x, ys), (x, yd), (dx + dw, yd)]
        elif abs(sc - dc) == 1:
            g = min(sc, dc)
            x = gx(g)
            se = sx + sw if sc < dc else sx
            de = dx if sc < dc else dx + dw
            pts = [(se, ys), (x, ys), (x, yd), (de, yd)]
        else:
            # route over the top lane
            if sc < dc:
                g1, g2 = sc, dc - 1
                se, de = sx + sw, dx
            else:
                g1, g2 = sc - 1, dc
                se, de = sx, dx + dw
            x1, x2 = gx(g1), gx(g2)
            ly = lane_y + lanes[0] * 0.12
            lanes[0] += 1
            pts = [(se, ys), (x1, ys), (x1, ly), (x2, ly), (x2, yd), (de, yd)]
        d.path(pts, color=color, lw=0.9, ms=8, z=2)
        # cardinality marks
        d.text(pts[0][0] + (0.07 if pts[1][0] > pts[0][0] else -0.07), ys + 0.09, "N", fs=6, color=color, bold=True, z=7)
        d.text(pts[-1][0] + (0.07 if pts[-2][0] > pts[-1][0] else -0.07), yd + 0.09, "1", fs=6, color=color, bold=True,
               z=7)
    d.text(W / 2, 0.25, "PK = primary key, FK = foreign key (shown in red), UQ = unique. Arrows run from the foreign key "
                        "(N side) to the referenced primary key (1 side). orders.coupon_code stores the code of the "
                        "redeemed coupon.", fs=7, italic=True)
    return d.save("fig_db_relationship", dpi=200)


# ---------------------------------------------------------------- class diagram
def uml_class(d, x, y_top, w, name, attrs, ops, fc=BLUE, ec=BLUE_EDGE, stereo=None, fs=6.8):
    lh = 0.17
    head = 0.34 if not stereo else 0.48
    ah = lh * max(1, len(attrs)) + 0.08
    oh = lh * max(1, len(ops)) + 0.08 if ops is not None else 0
    total = head + ah + oh
    yb = y_top - total
    d.box(x, yb, w, total, "", fc="white", ec=ec, rounded=False, z=4)
    d.box(x, y_top - head, w, head, "", fc=fc, ec=ec, rounded=False, z=4)
    if stereo:
        d.text(x + w / 2, y_top - 0.14, stereo, fs=6.5, italic=True, z=6)
        d.text(x + w / 2, y_top - 0.34, name, fs=8, bold=True, z=6)
    else:
        d.text(x + w / 2, y_top - head / 2, name, fs=8, bold=True, z=6)
    for i, a in enumerate(attrs):
        d.text(x + 0.07, y_top - head - 0.04 - lh * (i + 0.5), a, fs=fs, ha="left", z=6)
    if ops is not None:
        d.line((x, y_top - head - ah), (x + w, y_top - head - ah), color=ec, z=5)
        for i, o in enumerate(ops):
            d.text(x + 0.07, y_top - head - ah - 0.04 - lh * (i + 0.5), o, fs=fs, ha="left", z=6)
    return (x, yb, w, total)


def class_diagram():
    W, H = 14.0, 12.0
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Class Diagram - Domain Model and Service Layer", fs=12, bold=True)
    C = {}
    C["User"] = uml_class(d, 0.3, 10.9, 2.9, "User", [
        "- id: int", "- email: str", "- password_hash: str", "- full_name: str", "- role: UserRole",
        "- store_name: str [0..1]", "- wallet_balance: Decimal", "- is_active: bool"], [])
    C["Address"] = uml_class(d, 0.3, 8.6, 2.9, "Address", [
        "- label: str", "- full_name, phone: str", "- address_line, city, state", "- pincode: str",
        "- is_default: bool"], [])
    C["WalletTransaction"] = uml_class(d, 0.3, 6.75, 2.9, "WalletTransaction", [
        "- type: TransactionType", "- amount: Decimal", "- balance_after: Decimal", "- description: str",
        "- reference: str [0..1]"], [])
    C["Notification"] = uml_class(d, 0.3, 4.9, 2.9, "Notification", [
        "- type: NotificationType", "- title: str", "- message: str", "- link: str [0..1]", "- is_read: bool"], [])

    C["Product"] = uml_class(d, 4.0, 10.9, 2.9, "Product", [
        "- name: str", "- description: str", "- category: str", "- price: Decimal", "- stock: int",
        "- image_url: str [0..1]", "- is_active, is_blocked: bool", "- rating_avg: Decimal", "- rating_count: int"],
        ["+ seller_name(): str"])
    C["CartItem"] = uml_class(d, 4.0, 8.05, 2.9, "CartItem", ["- quantity: int"], ["+ subtotal(): Decimal"])
    C["WishlistItem"] = uml_class(d, 4.0, 7.05, 2.9, "WishlistItem", ["- created_at: datetime"], [])
    C["Review"] = uml_class(d, 4.0, 6.2, 2.9, "Review", ["- rating: int {1..5}", "- title: str [0..1]",
                                                         "- comment: str"], ["+ reviewer_name(): str"])

    C["Order"] = uml_class(d, 7.6, 10.9, 3.0, "Order", [
        "- status: OrderStatus", "- total_amount: Decimal", "- refunded_amount: Decimal", "- shipping_name: str",
        "- shipping_phone: str", "- shipping_address: str", "- payment_method: PaymentMethod",
        "- payment_status: PaymentStatus", "- payment_summary: str [0..1]", "- coupon_code: str [0..1]",
        "- discount_amount: Decimal"],
        ["+ subtotal_amount(): Decimal", "+ buyer_name(): str"])
    C["OrderItem"] = uml_class(d, 7.6, 7.45, 3.0, "OrderItem", [
        "- product_name: str", "- unit_price: Decimal", "- quantity: int", "- subtotal: Decimal",
        "- discount: Decimal", "- status: ItemStatus", "- delivered_at: datetime [0..1]"],
        ["+ net_amount(): Decimal", "+ return_window_ends(): datetime", "+ seller_name(): str"])
    C["OrderEvent"] = uml_class(d, 7.6, 4.6, 3.0, "OrderEvent", ["- status: str", "- message: str",
                                                                "- created_at: datetime"], [])
    C["ReturnRequest"] = uml_class(d, 11.1, 7.45, 2.7, "ReturnRequest", [
        "- reason: str", "- comment: str", "- status: ReturnStatus", "- seller_note: str [0..1]",
        "- refund_amount: Decimal", "- resolved_at: datetime"], ["+ buyer_name(): str"])
    C["Coupon"] = uml_class(d, 11.1, 10.9, 2.7, "Coupon", [
        "- code: str {unique}", "- discount_type: DiscountType", "- value: Decimal", "- max_discount: Decimal",
        "- min_order_amount: Decimal", "- expires_at: datetime", "- usage_limit, per_user_limit",
        "- used_count: int", "- is_active: bool"], [])

    C["services"] = uml_class(d, 4.0, 4.3, 3.2, "services", [], [
        "+ credit_wallet(user, amount)", "+ debit_wallet(user, amount)", "+ reserve_stock(product, qty)",
        "+ restore_stock(product, qty)", "+ quote_coupon(code, user, subtotal)", "+ redeem_coupon(coupon)",
        "+ allocate_discount(lines, discount)", "+ cancel_order_items(order, items)",
        "+ recompute_order_status(order)", "+ refresh_product_rating(product)", "+ notify(user, title, message)"],
        fc=GREEN, ec=GREEN_EDGE, stereo="«module»")
    C["payments"] = uml_class(d, 11.1, 4.6, 2.7, "payments", [], [
        "+ charge(details, amount)", "+ luhn_valid(number)", "+ card_brand(number)", "+ new_reference()"],
        fc=GREEN, ec=GREEN_EDGE, stereo="«module»")
    C["enums"] = uml_class(d, 0.3, 2.8, 3.3, "Enumerations", [
        "UserRole: customer | seller | admin", "PaymentMethod: wallet | upi | card | netbanking | cod",
        "PaymentStatus: pending | paid | partially_refunded |", "                        refunded | cancelled",
        "OrderStatus: placed | processing | completed | cancelled", "ItemStatus: placed | shipped | delivered |",
        "                  cancelled | returned", "ReturnStatus: requested | approved | rejected",
        "DiscountType: percent | flat"], None, fc=PURPLE, ec=PURPLE_EDGE, stereo="«enumeration»", fs=6.2)

    def assoc(a, b, pa, pb, ma, mb, kind=None, la=(0, 0), lb=(0, 0)):
        d.line(pa, pb, lw=1.0, z=2)
        if kind == "composition":
            from matplotlib.patches import Polygon as Poly
            vx, vy = pb[0] - pa[0], pb[1] - pa[1]
            n = (vx ** 2 + vy ** 2) ** 0.5
            ux, uy = vx / n, vy / n
            s = 0.14
            pts = [pa, (pa[0] + ux * s - uy * s * 0.55, pa[1] + uy * s + ux * s * 0.55), (pa[0] + 2 * ux * s, pa[1] + 2 * uy * s),
                   (pa[0] + ux * s + uy * s * 0.55, pa[1] + uy * s - ux * s * 0.55)]
            d.ax.add_patch(Poly(pts, closed=True, fc=INK, ec=INK, zorder=5))
        d.text(pa[0] + la[0], pa[1] + la[1], ma, fs=7, bold=True, color="#b00020", z=7)
        d.text(pb[0] + lb[0], pb[1] + lb[1], mb, fs=7, bold=True, color="#b00020", z=7)

    u, p, o, oi = C["User"], C["Product"], C["Order"], C["OrderItem"]
    assoc("User", "Address", bottom(u), top(C["Address"]), "1", "0..10", la=(-0.12, -0.11), lb=(0.3, 0.1))
    # User - Product (sells)
    assoc("User", "Product", right(u, 0.6), left(p, 0.75), "1", "*", la=(0.12, 0.12), lb=(-0.12, 0.12))
    d.text(3.6, right(u, 0.6)[1] + 0.22, "sells", fs=6.8, italic=True)
    # User - Order (places)
    d.path([(u[0] + u[2], u[1] + 0.25), (3.6, u[1] + 0.25), (3.6, 11.2), (8.8, 11.2), (8.8, o[1] + o[3])], style="-", lw=1.0)
    d.text(3.4, u[1] + 0.37, "1", fs=7, bold=True, color="#b00020")
    d.text(8.95, o[1] + o[3] + 0.12, "*", fs=8, bold=True, color="#b00020")
    d.text(6.2, 11.32, "places", fs=6.8, italic=True)
    # Order composition OrderItem
    assoc("Order", "OrderItem", bottom(o), top(oi), "1", "1..*", kind="composition", la=(0.15, -0.15), lb=(0.3, 0.12))
    assoc("OrderItem", "ReturnRequest", right(oi, 0.5), left(C["ReturnRequest"], 0.5), "1", "0..1",
          la=(0.12, 0.12), lb=(-0.22, 0.12))
    assoc("Order", "OrderEvent", (o[0] + 0.25, o[1]), (C["OrderEvent"][0] + 0.25, C["OrderEvent"][1] + C["OrderEvent"][3]),
          "1", "*", kind="composition", la=(-0.12, -0.15), lb=(-0.12, 0.12))
    # Product - OrderItem
    assoc("Product", "OrderItem", right(p, -0.4), left(oi, 0.5), "0..1", "*", la=(0.2, 0.12), lb=(-0.12, 0.12))
    # Coupon - Order
    assoc("Coupon", "Order", left(C["Coupon"], 0.4), right(o, 0.9), "0..1", "*", la=(-0.25, -0.14), lb=(0.12, 0.12))
    # Product - CartItem / WishlistItem / Review via a bus on the left of the product column
    bx = 3.8
    py = p[1] + 0.35
    d.line((p[0], py), (bx, py))
    d.text(p[0] - 0.1, py + 0.12, "1", fs=7, bold=True, color="#b00020")
    lowest = C["Review"][1] + C["Review"][3] - 0.6
    d.line((bx, py), (bx, lowest))
    for k in ("CartItem", "WishlistItem", "Review"):
        c = C[k]
        yy = c[1] + c[3] - 0.6
        d.line((bx, yy), (c[0], yy))
        d.text(c[0] - 0.1, yy + 0.12, "*", fs=8, bold=True, color="#b00020")
    # User - WalletTransaction / Notification (left column bus)
    uy = u[1] + 0.4
    d.line((0.3, uy), (0.15, uy))
    d.text(0.2, uy + 0.12, "1", fs=7, bold=True, color="#b00020")
    ny = C["Notification"][1] + C["Notification"][3] - 0.6
    d.line((0.15, uy), (0.15, ny))
    for k in ("WalletTransaction", "Notification"):
        c = C[k]
        yy = c[1] + c[3] - 0.6
        d.line((0.15, yy), (0.3, yy))
        d.text(0.06, yy + 0.12, "*", fs=8, bold=True, color="#b00020")
    # services dependency (services add timeline events, move money, update stock ...)
    d.arrow((C["services"][0] + C["services"][2], C["services"][1] + 1.2), (C["OrderEvent"][0], C["OrderEvent"][1] + 0.3),
            ls="--", label="«use»", fs=6.5, t=0.5)
    pm = C["payments"]
    d.text(pm[0] + pm[2] / 2, pm[1] - 0.2, "used by the orders and wallet routers", fs=6.5, italic=True)
    d.text(W / 2, 0.2, "Composition (filled diamond): order items and timeline events cannot exist without their order. "
                       "Methods shown are read-only properties of the ORM classes and functions of the service modules.",
           fs=7, italic=True)
    return d.save("fig_class", dpi=200)


# ---------------------------------------------------------------- sequence diagram (checkout)
def sequence():
    W, H = 13.0, 13.6
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Sequence Diagram - Checkout and Payment", fs=12, bold=True)
    parts = [("Customer", 0.9), ("React SPA\n(Cart page)", 2.85), ("FastAPI\n/orders/checkout", 5.0),
             ("services", 7.15), ("payments\n(simulator)", 9.25), ("SQLite\ndatabase", 11.6)]
    xs = {}
    for name, x in parts:
        key = name.split("\n")[0]
        xs[key] = x
        if key == "Customer":
            d.actor(x, H - 0.95, "")
            d.text(x, H - 1.5, "Customer", fs=8.5, bold=True)
        else:
            d.cbox(x, H - 1.0, 1.75, 0.65, name, fc=BLUE, ec=BLUE_EDGE, fs=8, bold=True)

    y = [H - 2.0]

    def msg(a, b, text, ret=False, step=0.5, self_call=False):
        y[0] -= step
        xa, xb = xs[a], xs[b]
        if self_call:
            d.path([(xa + 0.08, y[0] + 0.12), (xa + 0.55, y[0] + 0.12), (xa + 0.55, y[0] - 0.12), (xa + 0.08, y[0] - 0.12)],
                   lw=0.9, ms=9)
            d.text(xa + 0.65, y[0], text, fs=7, ha="left")
            return
        d.arrow((xa + (0.08 if xb > xa else -0.08), y[0]), (xb + (-0.08 if xb > xa else 0.08), y[0]),
                style="-|>" if not ret else "-|>", ls="--" if ret else "-", lw=0.9, ms=9)
        d.text((xa + xb) / 2, y[0] + 0.13, text, fs=7, bg="white")

    # activation bars
    def act(x, y1, y2, fc="white"):
        d.box(x - 0.08, y2, 0.16, y1 - y2, "", fc=fc, ec=INK, rounded=False, lw=0.8, z=2.5)

    msg("Customer", "React SPA", "Place order (address, payment method, coupon)")
    spa_top = y[0] + 0.1
    msg("React SPA", "FastAPI", "POST /api/orders/checkout  [Bearer JWT]")
    api_top = y[0] + 0.1
    msg("FastAPI", "FastAPI", "verify JWT, require customer role, validate body", self_call=True, step=0.55)
    msg("FastAPI", "SQLite", "SELECT cart_items JOIN products", step=0.6)
    msg("SQLite", "FastAPI", "cart lines", ret=True, step=0.42)
    msg("FastAPI", "services", "quote_coupon(code, user, subtotal)", step=0.55)
    msg("services", "SQLite", "SELECT coupon; COUNT orders with this code", step=0.45)
    msg("services", "FastAPI", "coupon, discount (or HTTP 400)", ret=True, step=0.45)
    msg("FastAPI", "services", "reserve_stock(product, qty) for each line", step=0.55)
    msg("services", "SQLite", "UPDATE products SET stock = stock - qty WHERE stock >= qty", step=0.45)
    msg("FastAPI", "services", "redeem_coupon(); allocate_discount()", step=0.55)
    msg("FastAPI", "SQLite", "INSERT orders, order_items (price & name snapshots)", step=0.5)

    # alt fragment
    top_alt = y[0] - 0.22
    msg("FastAPI", "services", "[wallet] debit_wallet(buyer, total)", step=0.6)
    msg("services", "SQLite", "UPDATE users ... WHERE wallet_balance >= total", step=0.45)
    d.line((0.25, y[0] - 0.25), (W - 0.25, y[0] - 0.25), ls="--", color=PURPLE_EDGE, lw=0.9)
    msg("FastAPI", "payments", "[upi / card / netbanking] charge(details, total)", step=0.6)
    msg("payments", "FastAPI", "reference + masked summary  (or PaymentDeclined)", ret=True, step=0.45)
    d.line((0.25, y[0] - 0.25), (W - 0.25, y[0] - 0.25), ls="--", color=PURPLE_EDGE, lw=0.9)
    y[0] -= 0.55
    d.text(5.9, y[0], "[cod] payment_status = pending (amount must not exceed the COD limit)", fs=7, bg="white")
    bot_alt = y[0] - 0.25
    d.box(0.25, bot_alt, W - 0.5, top_alt - bot_alt, "", fc="none", ec=PURPLE_EDGE, rounded=False, lw=1.1, z=1)
    d.box(0.25, top_alt - 0.28, 0.55, 0.28, "alt", fc=PURPLE, ec=PURPLE_EDGE, rounded=False, fs=7.5, bold=True, z=1.5)

    msg("FastAPI", "SQLite", "DELETE cart_items; INSERT order_events, notifications", step=0.65)
    msg("FastAPI", "SQLite", "COMMIT  (ROLLBACK on any error: 402 / 409)", step=0.5)
    msg("FastAPI", "React SPA", "201 Created - OrderOut JSON", ret=True, step=0.5)
    act(xs["FastAPI"], api_top, y[0] - 0.1, fc="#fff1dc")
    msg("React SPA", "Customer", "Order confirmation and tracking timeline", ret=True, step=0.5)
    act(xs["React SPA"], spa_top, y[0] - 0.1)
    for _, x in parts:
        d.line((x, H - 1.65), (x, y[0] - 0.35), ls="--", color="#777777", lw=0.9, z=0.5)
    return d.save("fig_sequence_checkout", dpi=200)


# ---------------------------------------------------------------- activity diagram
def activity():
    W, H = 9.6, 13.6
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Activity Diagram - Order Placement to Delivery and Return", fs=12, bold=True)
    cx, bw, bh = 3.6, 4.6, 0.55

    def act(y, text, fc="white"):
        return d.cbox(cx, y, bw, bh, text, fc=fc, ec=INK, fs=7.8)

    def dec(y, text):
        return d.diamond(cx, y, 3.0, 0.8, text, fc=ORANGE, ec=ORANGE_EDGE, fs=7.2)

    d.circle(cx, 12.95, 0.15, fc=INK)
    a1 = act(12.3, "Customer adds products to cart")
    a2 = act(11.55, "Open cart; enter/choose shipping address")
    a3 = act(10.8, "Select payment: Wallet / UPI / Card / Net Banking / COD")
    d1 = dec(9.95, "Coupon code\nentered?")
    a4 = d.cbox(7.75, 9.95, 3.2, 0.7, "Validate coupon (active, expiry,\nusage limits, minimum order)", fc="white", fs=7.4)
    a5 = act(9.05, "Submit order: POST /api/orders/checkout")
    d2 = dec(8.15, "Items available and\nin stock?")
    a6 = act(7.25, "Reserve stock, redeem coupon, create order & items")
    d3 = dec(6.35, "Payment\nsuccessful?")
    err = d.cbox(7.75, 7.25, 3.2, 0.95, "Roll back transaction;\nshow error message\n(400 / 402 / 409)", fc="#fdecea",
                 ec="#b00020", fs=7.4)
    a7 = act(5.45, "Clear cart, add 'placed' event, notify buyer & sellers")
    a8 = act(4.7, "Seller ships item  (buyer may cancel before this)")
    a9 = act(3.95, "Seller marks delivered; item price credited to seller wallet")
    d4 = dec(3.05, "Return requested\nwithin 7 days?")
    a10 = d.cbox(7.75, 3.05, 3.2, 0.7, "Seller approves or rejects;\napproval restocks and refunds buyer", fc="white", fs=7.4)
    a11 = act(2.15, "Order completed; customer may review the product")
    d.circle(cx, 1.3, 0.2, fc="white", ec=INK, lw=1.4)
    d.circle(cx, 1.3, 0.12, fc=INK)

    chain = [((cx, 12.8), top(a1)), (bottom(a1), top(a2)), (bottom(a2), top(a3)), (bottom(a3), (cx, 10.35)),
             ((cx, 9.55), top(a5)), (bottom(a5), (cx, 8.55)), ((cx, 7.75), top(a6)), (bottom(a6), (cx, 6.75)),
             ((cx, 5.95), top(a7)), (bottom(a7), top(a8)), (bottom(a8), top(a9)), (bottom(a9), (cx, 3.45)),
             ((cx, 2.65), top(a11)), (bottom(a11), (cx, 1.5))]
    for p1, p2 in chain:
        d.arrow(p1, p2, ms=9)
    d.text(cx + 0.2, 9.45, "[no]", fs=7, ha="left")
    d.text(cx + 0.2, 7.65, "[yes]", fs=7, ha="left")
    d.text(cx + 0.2, 5.85, "[yes]", fs=7, ha="left")
    d.text(cx + 0.2, 2.55, "[no]", fs=7, ha="left")
    # coupon branch
    d.arrow((cx + 1.5, 9.95), (a4[0], 9.95), ms=9)
    d.text(cx + 1.75, 10.1, "[yes]", fs=7)
    d.path([bottom(a4), (7.75, 9.05), (cx + bw / 2, 9.05)], ms=9)
    d.text(7.9, 9.4, "[valid]", fs=7, ha="left")
    d.path([right(a4), (9.5, 9.95), (9.5, 7.25), (err[0] + err[2], 7.25)], ms=9)
    d.text(9.45, 8.6, "[invalid]", fs=7, rot=90)
    # stock branch
    d.path([(cx + 1.5, 8.15), (7.75, 8.15), (7.75, err[1] + err[3])], ms=9)
    d.text(6.0, 8.3, "[no]", fs=7)
    # payment branch
    d.path([(cx + 1.5, 6.35), (7.75, 6.35), (7.75, err[1])], ms=9)
    d.text(6.0, 6.5, "[no]", fs=7)
    # return branch
    d.arrow((cx + 1.5, 3.05), (a10[0], 3.05), ms=9)
    d.text(cx + 1.75, 3.2, "[yes]", fs=7)
    d.path([bottom(a10), (7.75, 2.15), (cx + bw / 2, 2.15)], ms=9)
    # flow final for error
    fx = err[0] + err[2] - 0.45
    d.arrow((fx, err[1]), (fx, 5.0), ms=9)
    d.circle(fx, 4.85, 0.15, fc="white", ec=INK)
    d.line((fx - 0.1, 4.75), (fx + 0.1, 4.95), lw=1.2, z=7)
    d.line((fx - 0.1, 4.95), (fx + 0.1, 4.75), lw=1.2, z=7)
    d.text(fx - 0.3, 4.85, "flow ends\n(cart kept)", fs=6.8, ha="right")
    return d.save("fig_activity_order", dpi=200)


# ---------------------------------------------------------------- state diagram (order item)
def item_state():
    d = Diagram(10, 5.6)
    d.text(5, 5.35, "State Diagram - Order Item Lifecycle", fs=12, bold=True)
    d.circle(0.5, 3.4, 0.15, fc=INK)
    s = {}
    s["placed"] = d.cbox(2.0, 3.4, 1.6, 0.7, "placed", fc=BLUE, ec=BLUE_EDGE, bold=True)
    s["shipped"] = d.cbox(5.0, 3.4, 1.6, 0.7, "shipped", fc=BLUE, ec=BLUE_EDGE, bold=True)
    s["delivered"] = d.cbox(8.2, 3.4, 1.6, 0.7, "delivered", fc=GREEN, ec=GREEN_EDGE, bold=True)
    s["cancelled"] = d.cbox(3.5, 1.0, 1.6, 0.7, "cancelled", fc="#fdecea", ec="#b00020", bold=True)
    s["returned"] = d.cbox(8.2, 1.0, 1.6, 0.7, "returned", fc=PURPLE, ec=PURPLE_EDGE, bold=True)
    d.arrow((0.65, 3.4), left(s["placed"]), "checkout", fs=7, off=(0, 0.2), ms=9)
    d.arrow(right(s["placed"]), left(s["shipped"]), "seller ships", fs=7, off=(0, 0.2), ms=9)
    d.arrow(right(s["shipped"]), left(s["delivered"]), "seller delivers\n(earnings credited)", fs=7, off=(0, 0.35), ms=9)
    d.arrow(bottom(s["placed"]), (3.1, 1.35), "customer / seller /\nadmin cancels", fs=7, off=(-0.95, 0.05), ms=9)
    d.arrow(bottom(s["shipped"]), (3.95, 1.35), "admin cancels", fs=7, off=(0.75, 0.05), ms=9)
    d.arrow(bottom(s["delivered"]), top(s["returned"]), "return approved\n(within 7 days)", fs=7, off=(-1.0, 0), ms=9)
    for k in ("cancelled", "returned"):
        x, y, w, h = s[k]
        d.arrow((x + w, y + h / 2), (x + w + 0.45, y + h / 2), ms=9)
        d.circle(x + w + 0.62, y + h / 2, 0.17, fc="white")
        d.circle(x + w + 0.62, y + h / 2, 0.1, fc=INK)
    d.arrow(top(s["delivered"]), (9.4, 4.6), "return window\nends / no return", fs=7, off=(-0.75, 0.1), ms=9)
    d.circle(9.55, 4.7, 0.17, fc="white")
    d.circle(9.55, 4.7, 0.1, fc=INK)
    d.text(5, 0.2, "Cancelling or returning an item restores stock and refunds the buyer; the order status is "
                   "recomputed from its items.", fs=7, italic=True)
    return d.save("fig_state_item")


# ---------------------------------------------------------------- component diagram
def component_box(d, x, y, w, h, name, fc, ec, fs=7.6):
    d.box(x, y, w, h, name, fc=fc, ec=ec, rounded=False, fs=fs, z=4)
    # UML component icon
    ix, iy = x + w - 0.32, y + h - 0.3
    d.box(ix, iy, 0.22, 0.2, "", fc="white", ec=ec, rounded=False, lw=0.8, z=5)
    d.box(ix - 0.05, iy + 0.12, 0.1, 0.05, "", fc="white", ec=ec, rounded=False, lw=0.7, z=6)
    d.box(ix - 0.05, iy + 0.03, 0.1, 0.05, "", fc="white", ec=ec, rounded=False, lw=0.7, z=6)
    return (x, y, w, h)


def components():
    W, H = 12.4, 9.0
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Component Diagram", fs=12, bold=True)
    d.box(0.2, 0.3, 4.6, 8.05, "", fc="#f7faff", ec=BLUE_EDGE, rounded=False, lw=1.3, z=0)
    d.text(2.5, 8.15, "«subsystem» Frontend (React SPA)", fs=8.5, bold=True, color=BLUE_EDGE)
    fe = {}
    fe["router"] = component_box(d, 0.45, 7.0, 4.1, 0.75, "App router + ProtectedRoute\n(role-based routes)", BLUE, BLUE_EDGE)
    fe["cust"] = component_box(d, 0.45, 5.75, 1.95, 0.95, "Customer\npages (13)", BLUE, BLUE_EDGE)
    fe["seller"] = component_box(d, 2.6, 5.75, 1.95, 0.95, "Seller\npages (5)", BLUE, BLUE_EDGE)
    fe["admin"] = component_box(d, 0.45, 4.5, 1.95, 0.95, "Admin\npages (5)", BLUE, BLUE_EDGE)
    fe["ui"] = component_box(d, 2.6, 4.5, 1.95, 0.95, "Shared UI\ncomponents (14)", BLUE, BLUE_EDGE)
    fe["ctx"] = component_box(d, 0.45, 3.0, 4.1, 0.95, "Contexts: AuthContext, CartContext,\nWishlistContext, ToastContext", BLUE, BLUE_EDGE)
    fe["api"] = component_box(d, 0.45, 1.6, 4.1, 0.95, "API client (api/client.js)\nJWT in localStorage, JSON fetch", BLUE, BLUE_EDGE)
    fe["fmt"] = component_box(d, 0.45, 0.55, 4.1, 0.7, "utils/format.js (INR, dates, labels)", BLUE, BLUE_EDGE)

    d.box(6.0, 0.3, 6.2, 8.05, "", fc="#fffaf2", ec=ORANGE_EDGE, rounded=False, lw=1.3, z=0)
    d.text(9.1, 8.15, "«subsystem» Backend (FastAPI)", fs=8.5, bold=True, color=ORANGE_EDGE)
    be = {}
    be["main"] = component_box(d, 6.25, 7.0, 5.7, 0.75, "main.py: app, CORS, security headers, lifespan schema upgrade", ORANGE, ORANGE_EDGE)
    be["routers"] = component_box(d, 6.25, 5.5, 3.6, 1.2, "Routers (13)\nauth, users, products, reviews,\nwishlist, addresses, cart, coupons,\norders, wallet, seller, admin, notif.", ORANGE, ORANGE_EDGE, fs=7)
    be["deps"] = component_box(d, 10.05, 5.5, 1.9, 1.2, "deps.py\nauth, roles,\nrate limit", ORANGE, ORANGE_EDGE, fs=7.2)
    be["schemas"] = component_box(d, 6.25, 4.2, 1.85, 1.0, "schemas.py\n(Pydantic)", ORANGE, ORANGE_EDGE)
    be["services"] = component_box(d, 8.25, 4.2, 1.85, 1.0, "services.py\n(business rules)", ORANGE, ORANGE_EDGE)
    be["payments"] = component_box(d, 10.25, 4.2, 1.7, 1.0, "payments.py\n(simulator)", ORANGE, ORANGE_EDGE)
    be["security"] = component_box(d, 10.25, 2.9, 1.7, 1.0, "security.py\nbcrypt, JWT", ORANGE, ORANGE_EDGE)
    be["models"] = component_box(d, 6.25, 2.9, 3.85, 1.0, "models.py (SQLAlchemy ORM, 13 tables)\nmigrations.py (column upgrades)", ORANGE, ORANGE_EDGE, fs=7.2)
    be["database"] = component_box(d, 6.25, 1.75, 3.85, 0.85, "database.py (engine, session, SQLite pragmas)", ORANGE, ORANGE_EDGE, fs=7.2)
    be["config"] = component_box(d, 10.25, 1.75, 1.7, 0.85, "config.py\n(settings)", ORANGE, ORANGE_EDGE, fs=7.2)
    db = d.cylinder(7.3, 0.9, 1.6, 0.75, "ecommerce.db", fs=7.5)
    up = d.box(9.15, 0.5, 2.8, 0.8, "uploads/ (image files)\nwritten by the seller upload API,\nserved by main.py at /uploads",
               fc=GREY, ec=GREY_EDGE, rounded=False, fs=6.8)

    def dep(a, b, label=None, **kw):
        d.arrow(a, b, ls="--", ms=9, lw=0.9, label=label, fs=6.5, **kw)

    dep(bottom(fe["router"]), (1.4, 6.7))
    dep(bottom(fe["router"]), (3.6, 6.7))
    dep((1.4, 4.5), (1.4, 3.95))
    dep((3.6, 4.5), (3.6, 3.95))
    dep(bottom(fe["ctx"]), top(fe["api"]))
    # REST interface (lollipop)
    d.line(right(fe["api"]), (5.35, right(fe["api"])[1]), lw=1.1)
    d.circle(5.5, right(fe["api"])[1], 0.15, fc="white")
    d.text(5.5, right(fe["api"])[1] - 0.35, "REST API\n/api/*", fs=6.8, bold=True)
    d.path([(5.65, 2.07), (5.85, 2.07), (5.85, 6.1), (6.25, 6.1)], ls="--", ms=9, lw=0.9)
    dep(bottom(be["main"]), (8.05, 6.7))
    dep(left(be["deps"]), right(be["routers"]))
    dep((7.2, 5.5), (7.2, 5.2))
    dep((9.2, 5.5), (9.2, 5.2))
    dep((9.6, 5.5), (10.6, 5.2))
    d.path([(11.95, 6.1), (12.1, 6.1), (12.1, 3.4), (11.95, 3.4)], ls="--", ms=9, lw=0.9)
    dep((9.2, 4.2), (9.2, 3.9))
    dep(bottom(be["models"]), top(be["database"]))
    dep((10.25, 2.17), (10.1, 2.17))
    d.arrow((7.3, 1.75), (7.3, 1.28), style="<|-|>", ms=9, lw=0.9)
    d.text(W / 2, 0.08, "Dashed arrows denote «use» dependencies between components.", fs=7, italic=True)
    return d.save("fig_component", dpi=200)


# ---------------------------------------------------------------- deployment diagram
def node(d, x, y, w, h, title, fc="white", ec=INK):
    dp = 0.22
    from matplotlib.patches import Polygon as Poly
    d.ax.add_patch(Poly([(x, y + h), (x + dp, y + h + dp), (x + w + dp, y + h + dp), (x + w, y + h)], closed=True,
                        fc="#dde3ea", ec=ec, lw=1.1, zorder=1))
    d.ax.add_patch(Poly([(x + w, y), (x + w + dp, y + dp), (x + w + dp, y + h + dp), (x + w, y + h)], closed=True,
                        fc="#c9d1db", ec=ec, lw=1.1, zorder=1))
    d.box(x, y, w, h, "", fc=fc, ec=ec, rounded=False, lw=1.2, z=1.5)
    d.text(x + w / 2, y + h - 0.2, title, fs=8.5, bold=True, z=3)
    return (x, y, w, h)


def deployment():
    W, H = 12.0, 8.2
    d = Diagram(W, H)
    d.text(W / 2, H - 0.25, "Deployment Diagram - Docker Compose Production Setup", fs=12, bold=True)
    node(d, 0.3, 4.2, 2.8, 2.6, "«device»\nClient computer / phone")
    d.cbox(1.7, 5.0, 2.3, 0.9, "Web browser\nReact SPA (JS, CSS)", fc=BLUE, ec=BLUE_EDGE, fs=7.8)

    node(d, 4.0, 0.5, 7.6, 6.7, "«execution environment»  Docker host (docker compose)")
    node(d, 4.3, 3.7, 3.3, 2.75, "«container» frontend\nnginx:1.27-alpine, port 80")
    d.cbox(5.95, 4.55, 2.8, 0.95, "Static build (dist/)\n/usr/share/nginx/html\nSPA fallback to index.html", fc=GREEN, ec=GREEN_EDGE, fs=7.2)
    node(d, 8.0, 3.7, 3.3, 2.75, "«container» backend\npython:3.12-slim, port 8000")
    d.cbox(9.65, 4.55, 2.8, 0.95, "Uvicorn + FastAPI app\nnon-root user, health check\n/api/health", fc=ORANGE, ec=ORANGE_EDGE, fs=7.2)
    v1 = d.cylinder(6.0, 1.75, 2.6, 1.3, "volume: data\n/app/data/ecommerce.db", fs=7.5)
    v2 = d.cylinder(9.6, 1.75, 2.6, 1.3, "volume: uploads\n/app/uploads", fs=7.5)

    d.arrow((3.1, 5.0), (4.3, 5.0), "HTTP :80", fs=7, off=(0, 0.2), style="<|-|>", ms=9)
    d.arrow((7.6, 4.55), (8.0, 4.55), style="<|-|>", ms=9)
    d.text(7.8, 4.95, "/api\n/uploads", fs=6.5, bg="white")
    d.arrow((9.3, 3.7), (6.6, 2.4), "SQL (SQLAlchemy)", fs=7, style="<|-|>", ms=9, t=0.5, off=(0, 0.15))
    d.arrow((9.9, 3.7), (9.9, 2.4), "files", fs=7, style="<|-|>", ms=9, off=(0.3, 0))
    d.text(1.7, 3.6, "Environment (.env):\nSECRET_KEY, CORS_ORIGINS,\nADMIN_EMAIL / PASSWORD,\nSEED_DEMO_DATA, HTTP_PORT",
           fs=7, ha="center", bg="#f7f7f7")
    d.text(W / 2, 0.15, "Development mode instead runs Vite dev server (port 5173, proxying /api) and Uvicorn (port 8000) "
                        "directly on the developer machine.", fs=7, italic=True)
    return d.save("fig_deployment", dpi=200)


if __name__ == "__main__":
    for fn in (architecture, use_case, dfd0, dfd1, er, db_relationship, class_diagram, sequence, activity, item_state,
               components, deployment):
        print(fn())
