def _wallet(client, headers):
    return client.get("/api/wallet", headers=headers).json()["balance"]


def _unread(client, headers):
    return client.get("/api/notifications", headers=headers, params={"unread_only": True}).json()


def test_product_listing_and_search(client, product):
    res = client.get("/api/products", params={"q": "phone"})
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["seller_name"] == "Test Store"
    assert client.get("/api/products", params={"q": "%"}).json()["total"] == 0


def test_create_product_image_url_variants(client, seller):
    headers, _ = seller
    base = {"name": "Mug", "description": "", "category": "Home & Kitchen", "price": 199, "stock": 3}
    for image_url, expected in [(None, None), ("", None), ("  /uploads/a.png ", "/uploads/a.png")]:
        res = client.post("/api/seller/products", json={**base, "image_url": image_url}, headers=headers)
        assert res.status_code == 201, res.text
        assert res.json()["image_url"] == expected
    for bad in ["https://x.com/" + "a" * 500, "javascript:alert(1)"]:
        res = client.post("/api/seller/products", json={**base, "image_url": bad}, headers=headers)
        assert res.status_code == 422, res.text
    pid = client.post("/api/seller/products", json=base, headers=headers).json()["id"]
    res = client.patch(f"/api/seller/products/{pid}", json={"image_url": None}, headers=headers)
    assert res.status_code == 200, res.text


def test_checkout_reduces_stock_debits_wallet_and_notifies(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller

    res = client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 2}, headers=c_headers)
    assert res.status_code == 201
    assert res.json()["total"] == 5001.0

    # cannot exceed stock
    res = client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 4}, headers=c_headers)
    assert res.status_code == 409

    res = client.post(
        "/api/orders/checkout",
        json={"shipping_name": "Buyer", "shipping_phone": "9876543210", "shipping_address": "12 MG Road, Pune 411001"},
        headers=c_headers,
    )
    assert res.status_code == 201, res.text
    order = res.json()
    assert order["total_amount"] == 5001.0
    assert order["status"] == "placed"

    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 3
    assert _wallet(client, c_headers) == 10000 - 5001.0
    assert client.get("/api/cart", headers=c_headers).json()["items"] == []
    assert any(n["title"] == "Order placed successfully" for n in _unread(client, c_headers))
    assert any(n["title"] == "New order received" for n in _unread(client, s_headers))

    sales = client.get("/api/seller/orders", headers=s_headers).json()
    assert len(sales) == 1 and sales[0]["order_id"] == order["id"]


def test_insufficient_balance_rolls_back(client, customer, seller):
    c_headers, _ = customer
    s_headers, _ = seller
    p = client.post(
        "/api/seller/products",
        json={"name": "Expensive TV", "category": "Electronics", "price": 50000, "stock": 3},
        headers=s_headers,
    ).json()
    client.post("/api/cart/items", json={"product_id": p["id"], "quantity": 1}, headers=c_headers)
    res = client.post(
        "/api/orders/checkout",
        json={"shipping_name": "Buyer", "shipping_phone": "9876543210", "shipping_address": "12 MG Road, Pune 411001"},
        headers=c_headers,
    )
    assert res.status_code == 402
    assert client.get(f"/api/products/{p['id']}").json()["stock"] == 3
    assert _wallet(client, c_headers) == 10000
    assert len(client.get("/api/orders", headers=c_headers).json()) == 0

    # top up and retry
    res = client.post(
        "/api/wallet/topup",
        json={"amount": 45000, "payment": {"method": "upi", "upi_id": "priya@okaxis"}},
        headers=c_headers,
    )
    assert res.status_code == 200 and res.json()["balance"] == 55000
    res = client.post(
        "/api/orders/checkout",
        json={"shipping_name": "Buyer", "shipping_phone": "9876543210", "shipping_address": "12 MG Road, Pune 411001"},
        headers=c_headers,
    )
    assert res.status_code == 201


def _place_order(client, c_headers, product_id, qty=1):
    client.post("/api/cart/items", json={"product_id": product_id, "quantity": qty}, headers=c_headers)
    res = client.post(
        "/api/orders/checkout",
        json={"shipping_name": "Buyer", "shipping_phone": "9876543210", "shipping_address": "12 MG Road, Pune 411001"},
        headers=c_headers,
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_cancel_order_refunds_and_restores_stock(client, customer, product):
    c_headers, _ = customer
    order = _place_order(client, c_headers, product["id"], 2)
    res = client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "cancelled"
    assert body["refunded_amount"] == 5001.0
    assert all(i["status"] == "cancelled" for i in body["items"])
    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 5
    assert _wallet(client, c_headers) == 10000
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers).status_code == 409


def test_seller_fulfilment_flow(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    order = _place_order(client, c_headers, product["id"], 1)
    item_id = order["items"][0]["id"]

    assert client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "delivered"}, headers=s_headers).status_code == 409
    res = client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "shipped"}, headers=s_headers)
    assert res.status_code == 200 and res.json()["status"] == "shipped"
    assert client.get(f"/api/orders/{order['id']}", headers=c_headers).json()["status"] == "processing"
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=c_headers).status_code == 409

    res = client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "delivered"}, headers=s_headers)
    assert res.status_code == 200
    assert client.get(f"/api/orders/{order['id']}", headers=c_headers).json()["status"] == "completed"
    assert _wallet(client, s_headers) == 2500.5
    titles = [n["title"] for n in _unread(client, c_headers)]
    assert "Your item has shipped" in titles and "Item delivered" in titles

    stats = client.get("/api/seller/stats", headers=s_headers).json()
    assert stats["total_units_sold"] == 1 and stats["wallet_balance"] == 2500.5


def test_seller_cancels_item_refunds_buyer(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    order = _place_order(client, c_headers, product["id"], 1)
    item_id = order["items"][0]["id"]
    res = client.patch(f"/api/seller/order-items/{item_id}/status", json={"status": "cancelled"}, headers=s_headers)
    assert res.status_code == 200
    assert _wallet(client, c_headers) == 10000
    assert client.get(f"/api/orders/{order['id']}", headers=c_headers).json()["status"] == "cancelled"
    assert client.get(f"/api/products/{product['id']}").json()["stock"] == 5


def test_seller_cannot_edit_others_products(client, seller, product):
    from conftest import signup

    other_headers, _ = signup(client, "other@test.com", "seller", store_name="Other")
    res = client.patch(f"/api/seller/products/{product['id']}", json={"price": 1}, headers=other_headers)
    assert res.status_code == 404


def test_soft_delete_hides_product(client, seller, product):
    s_headers, _ = seller
    assert client.delete(f"/api/seller/products/{product['id']}", headers=s_headers).status_code == 200
    assert client.get(f"/api/products/{product['id']}").status_code == 404
    assert len(client.get("/api/seller/products", headers=s_headers).json()) == 1


def test_image_upload_validation(client, seller):
    s_headers, _ = seller
    bad = client.post(
        "/api/seller/uploads/image", files={"file": ("x.png", b"not an image", "image/png")}, headers=s_headers
    )
    assert bad.status_code == 400
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    ok = client.post("/api/seller/uploads/image", files={"file": ("x.png", png, "image/png")}, headers=s_headers)
    assert ok.status_code == 201
    url = ok.json()["url"]
    assert client.get(url).status_code == 200


def test_notifications_mark_read(client, customer):
    c_headers, _ = customer
    count = client.get("/api/notifications/unread-count", headers=c_headers).json()["count"]
    assert count >= 1
    assert client.post("/api/notifications/read-all", headers=c_headers).status_code == 200
    assert client.get("/api/notifications/unread-count", headers=c_headers).json()["count"] == 0
