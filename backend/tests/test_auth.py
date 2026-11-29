from conftest import signup


def test_signup_login_and_role_check(client):
    headers, user = signup(client, "a@test.com", "customer")
    assert user["role"] == "customer"
    assert user["wallet_balance"] == 10000

    ok = client.post("/api/auth/login", json={"email": "a@test.com", "password": "Secret@123", "role": "customer"})
    assert ok.status_code == 200

    wrong_role = client.post("/api/auth/login", json={"email": "a@test.com", "password": "Secret@123", "role": "seller"})
    assert wrong_role.status_code == 403

    bad_pw = client.post("/api/auth/login", json={"email": "a@test.com", "password": "nope"})
    assert bad_pw.status_code == 401

    dup = client.post(
        "/api/auth/signup",
        json={"email": "A@test.com", "password": "Secret@123", "full_name": "X Y", "role": "customer"},
    )
    assert dup.status_code == 409


def test_seller_requires_store_name(client):
    res = client.post(
        "/api/auth/signup",
        json={"email": "s@test.com", "password": "Secret@123", "full_name": "Seller", "role": "seller"},
    )
    assert res.status_code == 422


def test_role_protection(client, customer, seller):
    c_headers, _ = customer
    s_headers, _ = seller
    assert client.post("/api/seller/products", json={}, headers=c_headers).status_code == 403
    assert client.get("/api/cart", headers=s_headers).status_code == 403
    assert client.get("/api/cart").status_code == 401


def test_profile_update_and_password_change(client, customer):
    headers, _ = customer
    res = client.patch("/api/users/me", json={"full_name": "New Name", "city": "Delhi", "pincode": "110001"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["full_name"] == "New Name"
    assert client.patch("/api/users/me", json={"pincode": "12"}, headers=headers).status_code == 422

    res = client.post(
        "/api/users/me/change-password",
        json={"current_password": "Secret@123", "new_password": "Another@123"},
        headers=headers,
    )
    assert res.status_code == 200
    assert client.post("/api/auth/login", json={"email": "buyer@test.com", "password": "Another@123"}).status_code == 200
