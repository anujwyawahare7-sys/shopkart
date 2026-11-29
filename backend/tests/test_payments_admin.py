from datetime import date

SHIPPING = {"shipping_name": "Buyer", "shipping_phone": "9876543210", "shipping_address": "12 MG Road, Pune 411001"}
EXPIRY = f"12/{(date.today().year + 3) % 100:02d}"
GOOD_CARD = {"method": "card", "card_number": "4242 4242 4242 4242", "expiry": EXPIRY, "cvv": "123", "name_on_card": "Priya Sharma"}


def _wallet(client, headers):
    return client.get("/api/wallet", headers=headers).json()["balance"]


def _checkout(client, headers, product_id, payment, qty=1):
    client.post("/api/cart/items", json={"product_id": product_id, "quantity": qty}, headers=headers)
    return client.post("/api/orders/checkout", json={**SHIPPING, "payment": payment}, headers=headers)


def _stock(client, product_id):
    return client.get(f"/api/products/{product_id}").json()["stock"]


# ---------- Payments ----------


def test_card_checkout_does_not_touch_wallet(client, customer, product):
    c_headers, _ = customer
    res = _checkout(client, c_headers, product["id"], GOOD_CARD)
    assert res.status_code == 201, res.text
    order = res.json()
    assert order["payment_method"] == "card"
    assert order["payment_status"] == "paid"
    assert order["payment_summary"] == "Visa •••• 4242"
    assert order["payment_reference"].startswith("pay_")
    assert "4242424242424242" not in res.text and "123" not in order["payment_summary"]
    assert _wallet(client, c_headers) == 10000
    assert _stock(client, product["id"]) == 4


def test_upi_and_netbanking_checkout(client, customer, product):
    c_headers, _ = customer
    res = _checkout(client, c_headers, product["id"], {"method": "upi", "upi_id": "priya@okhdfcbank"})
    assert res.status_code == 201, res.text
    assert res.json()["payment_summary"] == "UPI · priya@okhdfcbank"

    res = _checkout(client, c_headers, product["id"], {"method": "netbanking", "bank": "HDFC"})
    assert res.status_code == 201, res.text
    assert res.json()["payment_summary"] == "Net Banking · HDFC Bank"


def test_declined_card_rolls_back(client, customer, product):
    c_headers, _ = customer
    res = _checkout(client, c_headers, product["id"], {**GOOD_CARD, "card_number": "4000000000000002"})
    assert res.status_code == 402
    assert "declined" in res.json()["detail"].lower()
    assert _stock(client, product["id"]) == 5
    assert client.get("/api/orders", headers=c_headers).json() == []
    assert len(client.get("/api/cart", headers=c_headers).json()["items"]) == 1

    res = client.post("/api/orders/checkout", json={**SHIPPING, "payment": {"method": "upi", "upi_id": "fail@upi"}}, headers=c_headers)
    assert res.status_code == 402


def test_invalid_payment_details_rejected(client, customer, product):
    c_headers, _ = customer
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)
    bad = [
        {**GOOD_CARD, "card_number": "4242424242424241"},  # fails Luhn
        {**GOOD_CARD, "expiry": "01/20"},  # expired
        {**GOOD_CARD, "cvv": "12"},
        {"method": "upi", "upi_id": "not-a-upi-id"},
        {"method": "netbanking", "bank": "NOPE"},
        {"method": "bitcoin"},
    ]
    for payment in bad:
        res = client.post("/api/orders/checkout", json={**SHIPPING, "payment": payment}, headers=c_headers)
        assert res.status_code == 422, payment
        assert "4242424242424241" not in res.text


def test_cod_flow(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    res = _checkout(client, c_headers, product["id"], {"method": "cod"})
    assert res.status_code == 201, res.text
    order = res.json()
    assert order["payment_method"] == "cod" and order["payment_status"] == "pending"
    assert _wallet(client, c_headers) == 10000

    sale = client.get("/api/seller/orders", headers=s_headers).json()[0]
    assert sale["payment_method"] == "cod"
    item_id = order["items"][0]["id"]
    client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "shipped"}, headers=s_headers)
    client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "delivered"}, headers=s_headers)
    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert order["status"] == "completed" and order["payment_status"] == "paid"
    assert _wallet(client, s_headers) == 2500.5


def test_cod_cancel_and_limit(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    order = _checkout(client, c_headers, product["id"], {"method": "cod"}).json()
    res = client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["payment_status"] == "cancelled" and body["refunded_amount"] == 0
    assert _wallet(client, c_headers) == 10000
    assert _stock(client, product["id"]) == 5

    tv = client.post(
        "/api/seller/products",
        json={"name": "Big TV", "category": "Electronics", "price": 60000, "stock": 2},
        headers=s_headers,
    ).json()
    res = _checkout(client, c_headers, tv["id"], {"method": "cod"})
    assert res.status_code == 400 and "Cash on Delivery" in res.json()["detail"]


def test_card_refund_goes_to_card_not_wallet(client, customer, product):
    c_headers, _ = customer
    order = _checkout(client, c_headers, product["id"], GOOD_CARD, qty=2).json()
    res = client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["payment_status"] == "refunded" and body["refunded_amount"] == 5001.0
    assert _wallet(client, c_headers) == 10000
    titles = [n["message"] for n in client.get("/api/notifications", headers=c_headers).json()]
    assert any("Visa •••• 4242" in m for m in titles)


def test_topup_via_card_and_decline(client, customer):
    c_headers, _ = customer
    res = client.post("/api/wallet/topup", json={"amount": 500, "payment": GOOD_CARD}, headers=c_headers)
    assert res.status_code == 200 and res.json()["balance"] == 10500
    txns = client.get("/api/wallet", headers=c_headers).json()["transactions"]
    assert any("Visa •••• 4242" in t["description"] for t in txns)

    res = client.post(
        "/api/wallet/topup",
        json={"amount": 500, "payment": {**GOOD_CARD, "card_number": "4000000000009995"}},
        headers=c_headers,
    )
    assert res.status_code == 402
    assert _wallet(client, c_headers) == 10500
    # wallet/COD cannot be used to top up the wallet
    res = client.post("/api/wallet/topup", json={"amount": 500, "payment": {"method": "cod"}}, headers=c_headers)
    assert res.status_code == 422


# ---------- Admin ----------


def test_admin_signup_is_rejected(client):
    res = client.post(
        "/api/auth/signup",
        json={"email": "x@test.com", "password": "Secret@123", "full_name": "X", "role": "admin"},
    )
    assert res.status_code == 422


def test_admin_endpoints_require_admin(client, customer, seller):
    for headers, _ in (customer, seller):
        assert client.get("/api/admin/stats", headers=headers).status_code == 403
        assert client.get("/api/admin/users", headers=headers).status_code == 403
    assert client.get("/api/admin/stats").status_code == 401


def test_admin_login_requires_admin_tab(client, admin):
    res = client.post("/api/auth/login", json={"email": "admin@test.com", "password": "Admin@1234", "role": "customer"})
    assert res.status_code == 403


def test_admin_stats_and_lists(client, admin, customer, product):
    c_headers, _ = customer
    _checkout(client, c_headers, product["id"], {"method": "cod"})
    _checkout(client, c_headers, product["id"], GOOD_CARD)
    stats = client.get("/api/admin/stats", headers=admin).json()
    assert stats["total_customers"] == 1 and stats["total_sellers"] == 1
    assert stats["total_orders"] == 2
    assert stats["gross_sales"] == 5001.0
    assert stats["cod_pending_amount"] == 2500.5
    methods = {m["method"]: m["orders"] for m in stats["payments_by_method"]}
    assert methods["cod"] == 1 and methods["card"] == 1
    assert len(stats["recent_orders"]) == 2

    users = client.get("/api/admin/users", params={"role": "seller"}, headers=admin).json()
    assert users["total"] == 1 and users["items"][0]["email"] == "seller@test.com"
    orders = client.get("/api/admin/orders", params={"payment_method": "cod"}, headers=admin).json()
    assert orders["total"] == 1 and orders["items"][0]["buyer_email"] == "buyer@test.com"
    orders = client.get("/api/admin/orders", params={"q": "buyer@"}, headers=admin).json()
    assert orders["total"] == 2


def test_admin_deactivates_seller(client, admin, customer, seller, product):
    c_headers, _ = customer
    s_headers, s_user = seller
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)

    res = client.patch(f"/api/admin/users/{s_user['id']}", json={"is_active": False}, headers=admin)
    assert res.status_code == 200 and res.json()["is_active"] is False
    assert client.get("/api/seller/products", headers=s_headers).status_code in (401, 403)
    res = client.post("/api/auth/login", json={"email": "seller@test.com", "password": "Secret@123"})
    assert res.status_code == 403
    assert client.get(f"/api/products/{product['id']}").status_code == 404
    assert client.post("/api/orders/checkout", json={**SHIPPING, "payment": {"method": "wallet"}}, headers=c_headers).status_code in (400, 409)

    res = client.patch(f"/api/admin/users/{s_user['id']}", json={"is_active": True}, headers=admin)
    assert res.status_code == 200
    assert client.post("/api/auth/login", json={"email": "seller@test.com", "password": "Secret@123"}).status_code == 200


def test_admin_cannot_modify_admins(client, admin):
    me = client.get("/api/users/me", headers=admin).json()
    assert client.patch(f"/api/admin/users/{me['id']}", json={"is_active": False}, headers=admin).status_code == 403


def test_admin_blocks_product(client, admin, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)
    res = client.patch(f"/api/admin/products/{product['id']}", json={"is_blocked": True, "reason": "Counterfeit"}, headers=admin)
    assert res.status_code == 200 and res.json()["is_blocked"] is True

    assert client.get(f"/api/products/{product['id']}").status_code == 404
    assert all(p["id"] != product["id"] for p in client.get("/api/products").json()["items"])
    assert client.get("/api/cart", headers=c_headers).json()["total"] == 0
    res = client.post("/api/orders/checkout", json={**SHIPPING, "payment": {"method": "wallet"}}, headers=c_headers)
    assert res.status_code in (400, 409)
    # seller still sees it, flagged as blocked, and cannot unblock it
    mine = client.get("/api/seller/products", headers=s_headers).json()
    assert mine[0]["is_blocked"] is True
    notes = client.get("/api/notifications", headers=s_headers).json()
    assert any("Counterfeit" in n["message"] for n in notes)

    assert client.patch(f"/api/admin/products/{product['id']}", json={"is_blocked": False}, headers=admin).status_code == 200
    assert client.get(f"/api/products/{product['id']}").status_code == 200


def test_admin_cancels_order_and_adjusts_wallet(client, admin, customer, product):
    c_headers, c_user = customer
    order = _checkout(client, c_headers, product["id"], {"method": "wallet"}, qty=2).json()
    assert _wallet(client, c_headers) == 10000 - 5001.0

    res = client.post(f"/api/admin/orders/{order['id']}/cancel", headers=admin)
    assert res.status_code == 200
    assert res.json()["status"] == "cancelled" and res.json()["payment_status"] == "refunded"
    assert _wallet(client, c_headers) == 10000
    assert _stock(client, product["id"]) == 5
    assert client.post(f"/api/admin/orders/{order['id']}/cancel", headers=admin).status_code == 409

    res = client.post(f"/api/admin/users/{c_user['id']}/wallet", json={"type": "credit", "amount": 250, "reason": "Goodwill"}, headers=admin)
    assert res.status_code == 200 and res.json()["wallet_balance"] == 10250
    res = client.post(f"/api/admin/users/{c_user['id']}/wallet", json={"type": "debit", "amount": 999999, "reason": "Test"}, headers=admin)
    assert res.status_code in (400, 422)
    assert _wallet(client, c_headers) == 10250


def test_admin_broadcast(client, admin, customer, seller):
    c_headers, _ = customer
    s_headers, _ = seller
    res = client.post("/api/admin/broadcast", json={"audience": "customers", "title": "Diwali Sale", "message": "Flat 20% off"}, headers=admin)
    assert res.status_code == 200 and "1 user" in res.json()["message"]
    assert any(n["title"] == "Diwali Sale" for n in client.get("/api/notifications", headers=c_headers).json())
    assert not any(n["title"] == "Diwali Sale" for n in client.get("/api/notifications", headers=s_headers).json())
