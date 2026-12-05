"""Kira – the ShopKart shopping assistant (/api/chat)."""

from conftest import signup
from test_advanced import create_coupon, deliver, place_order


def ask(client, message, headers=None):
    res = client.post("/api/chat", json={"message": message}, headers=headers or {})
    assert res.status_code == 200, res.text
    return res.json()


def add_product(client, seller_headers, **overrides):
    body = {"name": "Item", "description": "", "category": "Electronics", "price": 100, "stock": 10, **overrides}
    res = client.post("/api/seller/products", json=body, headers=seller_headers)
    assert res.status_code == 201, res.text
    return res.json()


# ---------- Basics ----------


def test_welcome_is_personalised(client, customer, seller):
    guest = client.get("/api/chat/welcome").json()
    assert guest["intent"] == "greeting" and "Kira" in guest["reply"]
    assert "Phones under 20k" in guest["suggestions"]

    c_headers, _ = customer
    mine = client.get("/api/chat/welcome", headers=c_headers).json()
    assert "Track my order" in mine["suggestions"]

    s_headers, _ = seller
    store = client.get("/api/chat/welcome", headers=s_headers).json()
    assert "My sales summary" in store["suggestions"]


def test_invalid_token_is_rejected_not_ignored(client):
    res = client.post("/api/chat", json={"message": "hi"}, headers={"Authorization": "Bearer nope"})
    assert res.status_code == 401


def test_message_validation(client):
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/chat", json={"message": "   "}).status_code == 422
    assert client.post("/api/chat", json={"message": "a" * 501}).status_code == 422
    assert client.post("/api/chat", json={}).status_code == 422


def test_small_talk(client):
    assert ask(client, "Hello!")["intent"] == "greeting"
    assert ask(client, "thank you so much")["intent"] == "thanks"
    assert ask(client, "bye")["intent"] == "goodbye"
    assert ask(client, "help")["intent"] == "help"
    unknown = ask(client, "zzqx")
    assert unknown["intent"] in ("fallback", "product_search") and unknown["suggestions"]


def test_faq_answers(client):
    assert ask(client, "what payment methods do you accept?")["intent"] == "payments"
    assert ask(client, "is delivery free?")["intent"] == "shipping"
    returns = ask(client, "what is your return policy")
    assert returns["intent"] == "returns" and "7 days" in returns["reply"]
    assert ask(client, "how do i place an order")["intent"] == "how_to_order"
    assert ask(client, "how can I become a seller")["intent"] == "sell"


# ---------- Product search ----------


def test_search_with_price_and_category(client, seller, product):
    s_headers, _ = seller
    add_product(client, s_headers, name="Cotton Kurta", category="Fashion", price=799)
    add_product(client, s_headers, name="Galaxy Phone Pro", category="Electronics", price=45000)

    res = ask(client, "phones under 5k")
    assert res["intent"] == "product_search"
    assert [p["name"] for p in res["products"]] == ["Test Phone"]
    assert "₹5,000" in res["reply"]

    pricey = ask(client, "phones above 10000")
    assert [p["name"] for p in pricey["products"]] == ["Galaxy Phone Pro"]

    fashion = ask(client, "show me fashion")
    assert [p["name"] for p in fashion["products"]] == ["Cotton Kurta"]

    cheap = ask(client, "cheapest electronics")
    assert [p["name"] for p in cheap["products"]] == ["Test Phone", "Galaxy Phone Pro"]

    none = ask(client, "laptop under 100")
    assert none["products"] == [] and "couldn't find" in none["reply"]


def test_search_hides_inactive_and_links_are_internal(client, seller):
    s_headers, _ = seller
    for i in range(6):
        add_product(client, s_headers, name=f"Story Book {i}", category="Books", price=100 + i)
    hidden = add_product(client, s_headers, name="Hidden Book", category="Books", price=50)
    client.patch(f"/api/seller/products/{hidden['id']}", json={"is_active": False}, headers=s_headers)

    res = ask(client, "cheap books under 1000")
    names = [p["name"] for p in res["products"]]
    assert "Hidden Book" not in names and len(names) == 4
    assert names[0] == "Story Book 0"
    link = next(a["to"] for a in res["actions"] if a["label"] == "See all results")
    assert link.startswith("/?") and "category=Books" in link and "max_price=1000" in link and "E%2B" not in link


def test_search_handles_like_wildcards(client, seller, product):
    res = ask(client, "100% _phone_")
    assert res["intent"] in ("product_search", "fallback")  # must not error or match everything via wildcards


def test_search_with_absurd_price_does_not_crash(client, product):
    res = ask(client, "phones under " + "9" * 400)
    assert res["intent"] == "product_search" and [p["name"] for p in res["products"]] == ["Test Phone"]


def test_guest_search_offers_login(client, product, customer):
    guest = ask(client, "phone")
    assert guest["products"] and {"label": "Log in", "to": "/login"} in guest["actions"]
    c_headers, _ = customer
    assert all(a["to"] != "/login" for a in ask(client, "phone", c_headers)["actions"])


def test_trending(client, product):
    res = ask(client, "what's trending?")
    assert res["intent"] == "trending" and res["products"][0]["name"] == "Test Phone"


# ---------- Personal data ----------


def test_personal_intents_require_login(client):
    for message in ("where is my order", "what's in my cart", "wallet balance", "show my wishlist"):
        res = ask(client, message)
        assert any(a["to"] == "/login" for a in res["actions"]), message


def test_order_tracking_is_scoped_to_owner(client, customer, seller, product):
    c_headers, _ = customer
    s_headers, _ = seller
    order = place_order(client, c_headers, product["id"]).json()

    mine = ask(client, "where is my order?", c_headers)
    assert mine["intent"] == "orders" and mine["orders"][0]["id"] == order["id"]
    assert mine["orders"][0]["headline"] == "Test Phone"

    detail = ask(client, f"order #{order['id']}", c_headers)
    assert detail["intent"] == "order_detail" and "can still cancel" in detail["reply"]
    assert {"label": "View order", "to": f"/orders/{order['id']}"} in detail["actions"]

    other_headers, _ = signup(client, "other@test.com")
    snoop = ask(client, f"track order #{order['id']}", other_headers)
    assert snoop["orders"] == [] and "couldn't find" in snoop["reply"]

    deliver(client, s_headers, order["items"][0]["id"])
    returns = ask(client, "I want to return something", c_headers)
    assert returns["intent"] == "returns" and "Items you can still return" in returns["reply"]
    cancel = ask(client, f"cancel order #{order['id']}", c_headers)
    assert "can't be cancelled" in cancel["reply"]


def test_cart_wallet_and_coupons(client, admin, customer, product):
    c_headers, _ = customer
    create_coupon(client, admin, min_order_amount=1000)
    client.post("/api/cart/items", json={"product_id": product["id"], "quantity": 2}, headers=c_headers)

    cart = ask(client, "what's in my cart?", c_headers)
    assert cart["intent"] == "cart" and "2 × Test Phone" in cart["reply"]
    assert "SAVE10" in cart["reply"]  # best coupon tip

    offers = ask(client, "any coupons?", c_headers)
    assert offers["intent"] == "coupons" and "SAVE10" in offers["reply"] and "10% off" in offers["reply"]

    wallet = ask(client, "wallet balance", c_headers)
    assert wallet["intent"] == "wallet" and "₹10,000" in wallet["reply"]


def test_chat_never_modifies_cart(client, customer, product):
    c_headers, _ = customer
    res = ask(client, "add test phone to cart", c_headers)
    assert res["products"][0]["name"] == "Test Phone"
    assert client.get("/api/cart", headers=c_headers).json()["items"] == []


def test_seller_assistant(client, seller, customer, product):
    s_headers, _ = seller
    c_headers, _ = customer
    place_order(client, c_headers, product["id"], quantity=2)

    stats = ask(client, "sales summary", s_headers)
    assert stats["intent"] == "seller_stats" and "Waiting to ship/deliver: **1**" in stats["reply"]

    low = ask(client, "low stock items", s_headers)
    assert low["intent"] == "seller_stock" and low["products"][0]["name"] == "Test Phone"

    assert ask(client, "how do payouts work", s_headers)["intent"] == "seller_payouts"
    assert ask(client, "pending returns", s_headers)["intent"] == "returns"
    assert ask(client, "how do I sell on shopkart", s_headers)["intent"] == "sell"
