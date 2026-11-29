"""Reviews, wishlist, addresses, coupons, order timeline, returns and seller analytics."""

from datetime import datetime, timedelta, timezone

from conftest import signup

SHIPPING = {"shipping_name": "Test Buyer", "shipping_phone": "9876543210", "shipping_address": "12, MG Road, Pune - 411001"}


def place_order(client, headers, product_id, quantity=1, payment=None, coupon=None):
    res = client.post("/api/cart/items", json={"product_id": product_id, "quantity": quantity}, headers=headers)
    assert res.status_code in (200, 201), res.text
    body = {**SHIPPING, "payment": payment or {"method": "wallet"}}
    if coupon:
        body["coupon_code"] = coupon
    return client.post("/api/orders/checkout", json=body, headers=headers)


def set_status(client, seller_headers, item_id, new_status):
    res = client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": new_status}, headers=seller_headers)
    assert res.status_code == 200, res.text
    return res.json()


def deliver(client, seller_headers, item_id):
    set_status(client, seller_headers, item_id, "shipped")
    return set_status(client, seller_headers, item_id, "delivered")


def me(client, headers):
    return client.get("/api/users/me", headers=headers).json()


# ---------- Reviews ----------


def test_reviews_require_delivery_and_update_rating(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    pid = product["id"]

    assert client.get(f"/api/products/{pid}/reviews/me", headers=c_headers).json() == {"can_review": False, "review": None}
    res = client.put(f"/api/products/{pid}/reviews/me", json={"rating": 5, "comment": "Great"}, headers=c_headers)
    assert res.status_code == 403

    order = place_order(client, c_headers, pid).json()
    res = client.put(f"/api/products/{pid}/reviews/me", json={"rating": 5}, headers=c_headers)
    assert res.status_code == 403  # placed but not delivered yet
    deliver(client, s_headers, order["items"][0]["id"])

    assert client.get(f"/api/products/{pid}/reviews/me", headers=c_headers).json()["can_review"] is True
    res = client.put(f"/api/products/{pid}/reviews/me", json={"rating": 4, "title": " Good phone ", "comment": "Battery lasts"}, headers=c_headers)
    assert res.status_code == 200, res.text
    assert res.json()["title"] == "Good phone"
    assert res.json()["reviewer_name"] == "Test User"

    p = client.get(f"/api/products/{pid}").json()
    assert p["rating_avg"] == 4.0 and p["rating_count"] == 1

    # Editing keeps a single review per buyer.
    client.put(f"/api/products/{pid}/reviews/me", json={"rating": 2}, headers=c_headers)
    page = client.get(f"/api/products/{pid}/reviews").json()
    assert page["count"] == 1 and page["average"] == 2.0
    assert page["distribution"]["2"] == 1 and page["distribution"]["5"] == 0
    assert client.get(f"/api/products/{pid}").json()["rating_avg"] == 2.0

    # The seller got notified once (on the first review only).
    notes = client.get("/api/notifications", headers=s_headers).json()
    assert sum(1 for n in notes if n["title"] == "New product review") == 1

    assert client.delete(f"/api/products/{pid}/reviews/me", headers=c_headers).status_code == 200
    p = client.get(f"/api/products/{pid}").json()
    assert p["rating_avg"] == 0 and p["rating_count"] == 0
    assert client.delete(f"/api/products/{pid}/reviews/me", headers=c_headers).status_code == 404


def test_review_validation_and_sellers_cannot_review(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    pid = product["id"]
    assert client.put(f"/api/products/{pid}/reviews/me", json={"rating": 6}, headers=c_headers).status_code == 422
    assert client.put(f"/api/products/{pid}/reviews/me", json={"rating": 5}, headers=s_headers).status_code == 403
    assert client.get("/api/products/9999/reviews").status_code == 404


def test_sort_by_rating(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    other = client.post(
        "/api/seller/products",
        json={"name": "Second", "category": "Books", "price": 100, "stock": 5},
        headers=s_headers,
    ).json()
    order = place_order(client, c_headers, other["id"]).json()
    deliver(client, s_headers, order["items"][0]["id"])
    client.put(f"/api/products/{other['id']}/reviews/me", json={"rating": 5}, headers=c_headers)
    items = client.get("/api/products", params={"sort": "rating"}).json()["items"]
    assert [p["id"] for p in items] == [other["id"], product["id"]]


# ---------- Wishlist ----------


def test_wishlist(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    pid = product["id"]

    assert client.post("/api/wishlist", json={"product_id": pid}, headers=c_headers).status_code == 201
    assert client.post("/api/wishlist", json={"product_id": pid}, headers=c_headers).status_code == 201  # idempotent
    assert client.get("/api/wishlist/ids", headers=c_headers).json() == [pid]
    items = client.get("/api/wishlist", headers=c_headers).json()
    assert len(items) == 1 and items[0]["product"]["name"] == "Test Phone"

    assert client.post("/api/wishlist", json={"product_id": 9999}, headers=c_headers).status_code == 404
    assert client.get("/api/wishlist", headers=s_headers).status_code == 403

    # Hidden products disappear from the wishlist.
    client.patch(f"/api/seller/products/{pid}", json={"is_active": False}, headers=s_headers)
    assert client.get("/api/wishlist", headers=c_headers).json() == []
    client.patch(f"/api/seller/products/{pid}", json={"is_active": True}, headers=s_headers)

    assert client.delete(f"/api/wishlist/{pid}", headers=c_headers).status_code == 200
    assert client.get("/api/wishlist/ids", headers=c_headers).json() == []


# ---------- Addresses ----------


ADDRESS = {"full_name": "Priya Sharma", "phone": "9123456780", "address_line": "12, MG Road", "city": "Pune", "state": "Maharashtra", "pincode": "411001"}


def test_address_book_defaults(client, customer):
    c_headers, _ = customer
    first = client.post("/api/addresses", json=ADDRESS, headers=c_headers).json()
    assert first["is_default"] is True and first["label"] == "Home"
    second = client.post("/api/addresses", json={**ADDRESS, "label": "Work", "is_default": True}, headers=c_headers).json()
    listed = client.get("/api/addresses", headers=c_headers).json()
    assert [a["id"] for a in listed] == [second["id"], first["id"]]
    assert [a["is_default"] for a in listed] == [True, False]

    listed = client.post(f"/api/addresses/{first['id']}/default", headers=c_headers).json()
    assert listed[0]["id"] == first["id"] and listed[0]["is_default"]

    res = client.put(f"/api/addresses/{second['id']}", json={**ADDRESS, "label": "Office", "city": "Mumbai"}, headers=c_headers)
    assert res.json()["city"] == "Mumbai" and res.json()["is_default"] is False

    # Deleting the default promotes another address.
    client.delete(f"/api/addresses/{first['id']}", headers=c_headers)
    listed = client.get("/api/addresses", headers=c_headers).json()
    assert len(listed) == 1 and listed[0]["is_default"] is True

    assert client.post("/api/addresses", json={**ADDRESS, "pincode": "12"}, headers=c_headers).status_code == 422
    other, _ = signup(client, "other@test.com")
    assert client.delete(f"/api/addresses/{second['id']}", headers=other).status_code == 404


def test_address_limit(client, customer):
    c_headers, _ = customer
    for _ in range(10):
        assert client.post("/api/addresses", json=ADDRESS, headers=c_headers).status_code == 201
    res = client.post("/api/addresses", json=ADDRESS, headers=c_headers)
    assert res.status_code == 400 and "up to 10" in res.json()["detail"]


# ---------- Coupons ----------


def create_coupon(client, admin, **overrides):
    body = {"code": "save10", "description": "10% off", "discount_type": "percent", "value": 10, "max_discount": 100, "min_order_amount": 1000, **overrides}
    res = client.post("/api/admin/coupons", json=body, headers=admin)
    assert res.status_code == 201, res.text
    return res.json()


def test_coupon_checkout_and_refund(client, admin, customer, product):
    c_headers, _ = customer
    coupon = create_coupon(client, admin)
    assert coupon["code"] == "SAVE10"
    assert [c["code"] for c in client.get("/api/coupons").json()] == ["SAVE10"]

    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)
    quote = client.post("/api/coupons/apply", json={"code": "save10"}, headers=c_headers).json()
    assert quote == {"code": "SAVE10", "description": "10% off", "subtotal": 2500.5, "discount": 100.0, "total": 2400.5}
    assert client.post("/api/coupons/apply", json={"code": "NOPE"}, headers=c_headers).json()["detail"] == "Invalid coupon code"

    res = client.post("/api/orders/checkout", json={**SHIPPING, "payment": {"method": "wallet"}, "coupon_code": "SAVE10"}, headers=c_headers)
    assert res.status_code == 201, res.text
    order = res.json()
    assert order["total_amount"] == 2400.5 and order["discount_amount"] == 100.0 and order["subtotal_amount"] == 2500.5
    assert order["coupon_code"] == "SAVE10" and order["items"][0]["discount"] == 100.0
    assert me(client, c_headers)["wallet_balance"] == 10000 - 2400.5
    assert "SAVE10" in order["events"][0]["message"]

    # One use per customer.
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)
    res = client.post("/api/coupons/apply", json={"code": "SAVE10"}, headers=c_headers)
    assert res.status_code == 400 and res.json()["detail"] == "You have already used this coupon"

    # Cancelling refunds what was actually paid.
    cancelled = client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers).json()
    assert cancelled["refunded_amount"] == 2400.5 and cancelled["payment_status"] == "refunded"
    assert me(client, c_headers)["wallet_balance"] == 10000
    assert any(e["status"] == "cancelled" for e in cancelled["events"])

    used = client.get("/api/admin/coupons", headers=admin).json()[0]
    assert used["used_count"] == 1


def test_coupon_rules(client, admin, customer, product):
    c_headers, _ = customer
    create_coupon(client, admin, code="BIG", discount_type="flat", value=500, min_order_amount=5000)
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 1}, headers=c_headers)
    res = client.post("/api/coupons/apply", json={"code": "BIG"}, headers=c_headers)
    assert res.status_code == 400 and "minimum order" in res.json()["detail"]

    # Global usage limit
    create_coupon(client, admin, code="ONCE", usage_limit=1, min_order_amount=0)
    assert place_order(client, c_headers, product["id"], coupon="ONCE").status_code == 201
    other, _ = signup(client, "other@test.com")
    res = place_order(client, other, product["id"], coupon="ONCE")
    assert res.status_code == 400 and res.json()["detail"] == "This coupon is no longer available"
    assert "ONCE" not in [c["code"] for c in client.get("/api/coupons").json()]

    # Deactivated coupons stop working.
    coupon = create_coupon(client, admin, code="OFF", min_order_amount=0)
    client.patch(f"/api/admin/coupons/{coupon['id']}", json={"is_active": False}, headers=admin)
    assert client.post("/api/coupons/apply", json={"code": "OFF"}, headers=other).json()["detail"] == "Invalid coupon code"

    # Expired coupons
    from app.database import SessionLocal
    from app.models import Coupon

    expiring = create_coupon(client, admin, code="OLD", min_order_amount=0)
    with SessionLocal() as db:
        db.get(Coupon, expiring["id"]).expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    assert client.post("/api/coupons/apply", json={"code": "OLD"}, headers=other).json()["detail"] == "This coupon has expired"


def test_coupon_admin_validation(client, admin, customer):
    c_headers, _ = customer
    base = {"code": "X1Y", "discount_type": "percent", "value": 95}
    assert client.post("/api/admin/coupons", json=base, headers=admin).status_code == 422
    assert client.post("/api/admin/coupons", json={**base, "code": "a b"}, headers=admin).status_code == 422
    assert client.post("/api/admin/coupons", json={**base, "value": 10, "expires_on": "2000-01-01"}, headers=admin).status_code == 422
    create_coupon(client, admin)
    assert client.post("/api/admin/coupons", json={**base, "code": "SAVE10", "value": 10}, headers=admin).status_code == 409
    assert client.post("/api/admin/coupons", json={**base, "value": 10}, headers=c_headers).status_code == 403


def test_flat_coupon_never_makes_order_free(client, admin, customer, seller):
    c_headers, _ = customer
    s_headers, _ = seller
    cheap = client.post("/api/seller/products", json={"name": "Pen", "category": "Other", "price": 50, "stock": 10}, headers=s_headers).json()
    create_coupon(client, admin, code="FLAT100", discount_type="flat", value=100, min_order_amount=0)
    order = place_order(client, c_headers, cheap["id"], coupon="FLAT100").json()
    assert order["total_amount"] == 1.0 and order["discount_amount"] == 49.0


# ---------- Timeline + returns ----------


def test_timeline_and_return_approval(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    order = place_order(client, c_headers, product["id"], quantity=2).json()
    item_id = order["items"][0]["id"]
    assert [e["status"] for e in order["events"]] == ["placed"]

    # Not delivered yet -> no return.
    res = client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "damaged"}, headers=c_headers)
    assert res.status_code == 409

    deliver(client, s_headers, item_id)
    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert [e["status"] for e in order["events"]] == ["placed", "shipped", "delivered"]
    assert order["items"][0]["delivered_at"] and order["items"][0]["return_window_ends"]
    seller_balance = me(client, s_headers)["wallet_balance"]
    assert seller_balance == 5001.0

    assert client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "bogus"}, headers=c_headers).status_code == 422
    res = client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "damaged", "comment": "Screen cracked"}, headers=c_headers)
    assert res.status_code == 201, res.text
    rr = res.json()["items"][0]["return_request"]
    assert rr["status"] == "requested" and rr["refund_amount"] == 5001.0
    res = client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "damaged"}, headers=c_headers)
    assert res.status_code == 409

    returns = client.get("/api/seller/returns", headers=s_headers).json()
    assert len(returns) == 1 and returns[0]["comment"] == "Screen cracked" and returns[0]["buyer_name"] == "Test User"
    assert client.get("/api/seller/stats", headers=s_headers).json()["pending_returns"] == 1

    approved = client.post(f"/api/seller/returns/{returns[0]['id']}/approve", headers=s_headers).json()
    assert approved["status"] == "approved" and approved["item"]["status"] == "returned"
    assert client.post(f"/api/seller/returns/{returns[0]['id']}/approve", headers=s_headers).status_code == 409

    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert order["status"] == "completed" and order["payment_status"] == "refunded"
    assert order["refunded_amount"] == 5001.0 and order["events"][-1]["status"] == "returned"
    assert me(client, c_headers)["wallet_balance"] == 10000
    assert me(client, s_headers)["wallet_balance"] == 0
    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 5  # restocked
    stats = client.get("/api/seller/stats", headers=s_headers).json()
    assert stats["total_revenue"] == 0 and stats["pending_returns"] == 0


def test_return_rejection_and_window(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    order = place_order(client, c_headers, product["id"], payment={"method": "cod"}).json()
    first = order["items"][0]["id"]
    deliver(client, s_headers, first)
    client.post(f"/api/orders/{order['id']}/items/{first}/return", json={"reason": "no_longer_needed"}, headers=c_headers)
    rid = client.get("/api/seller/returns", params={"status": "requested"}, headers=s_headers).json()[0]["id"]
    assert client.post(f"/api/seller/returns/{rid}/reject", json={"note": ""}, headers=s_headers).status_code == 422
    rejected = client.post(f"/api/seller/returns/{rid}/reject", json={"note": "Item was used"}, headers=s_headers).json()
    assert rejected["status"] == "rejected" and rejected["seller_note"] == "Item was used"
    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert order["items"][0]["status"] == "delivered" and order["payment_status"] == "paid"
    assert order["events"][-1]["status"] == "return_rejected"

    # Window closed
    from app.database import SessionLocal
    from app.models import OrderItem

    order2 = place_order(client, c_headers, product["id"]).json()
    item2 = order2["items"][0]["id"]
    deliver(client, s_headers, item2)
    with SessionLocal() as db:
        db.get(OrderItem, item2).delivered_at = datetime.now(timezone.utc) - timedelta(days=8)
        db.commit()
    res = client.post(f"/api/orders/{order2['id']}/items/{item2}/return", json={"reason": "quality"}, headers=c_headers)
    assert res.status_code == 409 and "window" in res.json()["detail"]


def test_cod_return_refunds_to_wallet_and_needs_seller_balance(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    order = place_order(client, c_headers, product["id"], payment={"method": "cod"}).json()
    item_id = order["items"][0]["id"]
    deliver(client, s_headers, item_id)
    client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "wrong_item"}, headers=c_headers)
    rid = client.get("/api/seller/returns", headers=s_headers).json()[0]["id"]

    # Seller spent the earnings -> cannot approve until balance is restored.
    from app.database import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        db.get(User, me(client, s_headers)["id"]).wallet_balance = 0
        db.commit()
    res = client.post(f"/api/seller/returns/{rid}/approve", headers=s_headers)
    assert res.status_code == 409 and "wallet balance is too low" in res.json()["detail"]
    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert order["items"][0]["status"] == "delivered" and order["items"][0]["return_request"]["status"] == "requested"

    with SessionLocal() as db:
        db.get(User, me(client, s_headers)["id"]).wallet_balance = 3000
        db.commit()
    assert client.post(f"/api/seller/returns/{rid}/approve", headers=s_headers).status_code == 200
    assert me(client, c_headers)["wallet_balance"] == 10000 + 2500.5
    order = client.get(f"/api/orders/{order['id']}", headers=c_headers).json()
    assert order["payment_status"] == "refunded"


def test_returns_are_scoped_to_seller(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    order = place_order(client, c_headers, product["id"]).json()
    item_id = order["items"][0]["id"]
    deliver(client, s_headers, item_id)
    client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "quality"}, headers=c_headers)
    rid = client.get("/api/seller/returns", headers=s_headers).json()[0]["id"]
    other_seller, _ = signup(client, "s2@test.com", "seller")
    assert client.get("/api/seller/returns", headers=other_seller).json() == []
    assert client.post(f"/api/seller/returns/{rid}/approve", headers=other_seller).status_code == 404
    other_buyer, _ = signup(client, "b2@test.com")
    res = client.post(f"/api/orders/{order['id']}/items/{item_id}/return", json={"reason": "quality"}, headers=other_buyer)
    assert res.status_code == 404


# ---------- Analytics ----------


def test_seller_analytics(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    o1 = place_order(client, c_headers, product["id"], quantity=2).json()
    place_order(client, c_headers, product["id"], quantity=1, payment={"method": "cod"})
    o3 = place_order(client, c_headers, product["id"], quantity=1, payment={"method": "cod"}).json()
    client.post(f"/api/orders/{o3['id']}/cancel", headers=c_headers)
    deliver(client, s_headers, o1["items"][0]["id"])
    client.put(f"/api/products/{product['id']}/reviews/me", json={"rating": 4}, headers=c_headers)

    data = client.get("/api/seller/analytics", params={"days": 7}, headers=s_headers).json()
    assert len(data["daily"]) == 7
    assert data["units"] == 3 and data["orders"] == 2 and data["revenue"] == 7501.5
    assert data["daily"][-1]["units"] == 3
    assert data["top_products"][0] == {"product_id": product["id"], "name": "Test Phone", "units": 3, "revenue": 7501.5}
    assert data["low_stock"] == [{"id": product["id"], "name": "Test Phone", "stock": 2}]
    assert data["average_rating"] == 4.0 and data["review_count"] == 1
    assert client.get("/api/seller/analytics", params={"days": 3}, headers=s_headers).status_code == 422
    assert client.get("/api/seller/analytics", headers=c_headers).status_code == 403
