"""Populate an isolated ShopKart instance (port 8001) with realistic activity for screenshots.

Every action goes through the public REST API, exactly as the web client does.
"""

import io
import sys

import httpx
from PIL import Image, ImageDraw, ImageFont

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001/api"
PW = "Password@123"
c = httpx.Client(base_url=BASE, timeout=30)


def ok(r):
    if r.status_code >= 400:
        raise SystemExit(f"{r.request.method} {r.request.url} -> {r.status_code} {r.text}")
    return r.json()


def login(email):
    tok = ok(c.post("/auth/login", json={"email": email, "password": PW}))["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def signup(email, name, role, **extra):
    r = c.post("/auth/signup", json={"email": email, "password": PW, "full_name": name, "role": role, **extra})
    if r.status_code == 409:
        return login(email)
    return {"Authorization": f"Bearer {ok(r)['access_token']}"}


PALETTE = {
    "Electronics": ("#e3ecfb", "#2c4f86"), "Fashion": ("#fbe7ef", "#a3335c"), "Home & Kitchen": ("#fff1dc", "#b26a00"),
    "Books": ("#efe8fb", "#5e35b1"), "Sports": ("#e4f4e6", "#2e7d32"), "Beauty": ("#fde9e3", "#c0522d"),
    "Toys": ("#fff8d6", "#9a7b00"), "Grocery": ("#eaf5df", "#4f7d1f"), "Other": ("#eceff1", "#455a64"),
}


def font(size, bold=False):
    for f in (("seguisb.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype(f"C:/Windows/Fonts/{f}", size)
        except OSError:
            continue
    return ImageFont.load_default()


def product_image(name, category):
    bg, fg = PALETTE.get(category, PALETTE["Other"])
    img = Image.new("RGB", (800, 800), bg)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((90, 90, 710, 710), radius=60, fill="white", outline=fg, width=6)
    initials = "".join(w[0] for w in name.replace("'", "").split()[:2]).upper()
    f1 = font(220, True)
    w = d.textlength(initials, font=f1)
    d.text(((800 - w) / 2, 210), initials, fill=fg, font=f1)
    short = name.split(" - ")[0].split("(")[0].strip()
    words, lines, cur = short.split(), [], ""
    f2 = font(42, True)
    for word in words:
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f2) > 560:
            lines.append(cur)
            cur = word
        else:
            cur = t
    lines.append(cur)
    y = 520
    for ln in lines[:3]:
        d.text(((800 - d.textlength(ln, font=f2)) / 2, y), ln, fill="#1f2a37", font=f2)
        y += 52
    f3 = font(30)
    d.text(((800 - d.textlength(category, font=f3)) / 2, 650), category, fill=fg, font=f3)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def upload(h, name, category):
    files = {"file": (f"{name[:20]}.png", product_image(name, category), "image/png")}
    return ok(c.post("/seller/uploads/image", headers=h, files=files))["url"]


def checkout(h, payment, coupon=None, name="Priya Sharma", phone="9123456780",
             address="12, MG Road, Shivaji Nagar, Pune, Maharashtra - 411001"):
    body = {"shipping_name": name, "shipping_phone": phone, "shipping_address": address, "payment": payment}
    if coupon:
        body["coupon_code"] = coupon
    return ok(c.post("/orders/checkout", headers=h, json=body))


def add_cart(h, pid, qty=1):
    ok(c.post("/cart/items", headers=h, json={"product_id": pid, "quantity": qty}))


def set_status(h, item_id, status):
    ok(c.patch(f"/seller/order-items/{item_id}/status", headers=h, json={"status": status}))


def main():
    seller = login("seller@demo.com")
    cust = login("customer@demo.com")
    admin = login("admin@demo.com")

    # 1. Seller adds product images through the upload API
    products = ok(c.get("/seller/products", headers=seller))
    pid = {}
    for p in products:
        pid[p["name"]] = p["id"]
        if not p["image_url"]:
            url = upload(seller, p["name"], p["category"])
            ok(c.patch(f"/seller/products/{p['id']}", headers=seller, json={"image_url": url}))

    # 2. A second seller with two products (one low on stock)
    seller2 = signup("sneha.crafts@example.com", "Sneha Patil", "seller", store_name="Sneha Handicrafts",
                     phone="9822012345")
    mine = {p["name"] for p in ok(c.get("/seller/products", headers=seller2))}
    for name, cat, price, stock, desc in [
        ("Handmade Jute Tote Bag", "Fashion", "449", 30, "Eco-friendly jute tote bag with cotton lining and inner pocket."),
        ("Brass Diya Set (Pack of 4)", "Home & Kitchen", "649", 3, "Hand-polished brass diyas for festive decoration."),
    ]:
        if name in mine:
            continue
        url = upload(seller2, name, cat)
        p = ok(c.post("/seller/products", headers=seller2, json={
            "name": name, "category": cat, "price": price, "stock": stock, "description": desc, "image_url": url}))
        pid[name] = p["id"]
    for p in ok(c.get("/seller/products", headers=seller2)):
        pid[p["name"]] = p["id"]

    def P(prefix):
        return next(v for k, v in pid.items() if k.startswith(prefix))

    # 3. Customer profile: addresses, wishlist, wallet top-up
    if not ok(c.get("/addresses", headers=cust)):
        ok(c.post("/addresses", headers=cust, json={
            "label": "Home", "full_name": "Priya Sharma", "phone": "9123456780",
            "address_line": "12, MG Road, Shivaji Nagar", "city": "Pune", "state": "Maharashtra",
            "pincode": "411001", "is_default": True}))
        ok(c.post("/addresses", headers=cust, json={
            "label": "Office", "full_name": "Priya Sharma", "phone": "9123456780",
            "address_line": "Tower B, 4th Floor, Hinjawadi Phase 1", "city": "Pune", "state": "Maharashtra",
            "pincode": "411057"}))
    for name in ("Women's Banarasi", "Prestige", "Funskool", "Brass Diya"):
        c.post("/wishlist", headers=cust, json={"product_id": P(name)})
    ok(c.post("/wallet/topup", headers=cust, json={"amount": "2000", "payment": {"method": "upi",
                                                                                 "upi_id": "priya.sharma@okaxis"}}))

    # 4. Orders with every payment method
    add_cart(cust, P("boAt"))
    add_cart(cust, P("Yoga Mat"))
    o_a = checkout(cust, {"method": "wallet"}, coupon="WELCOME10")
    add_cart(cust, P("The Psychology"))
    o_d = checkout(cust, {"method": "card", "card_number": "4111 1111 1111 1111", "expiry": "12/29", "cvv": "123",
                          "name_on_card": "PRIYA SHARMA"})
    add_cart(cust, P("Redmi"))
    o_b = checkout(cust, {"method": "upi", "upi_id": "priya.sharma@okaxis"})
    add_cart(cust, P("Men's Cotton Kurta"), 2)
    add_cart(cust, P("Milton"))
    checkout(cust, {"method": "cod"})
    add_cart(cust, P("Himalaya"))
    o_e = checkout(cust, {"method": "netbanking", "bank": "HDFC"})
    ok(c.post(f"/orders/{o_e['id']}/cancel", headers=cust))

    # Second customer
    amit = signup("amit.verma@example.com", "Amit Verma", "customer", phone="9765432109")
    add_cart(amit, P("Women's Banarasi"))
    add_cart(amit, P("boAt"))
    o_f = checkout(amit, {"method": "card", "card_number": "5555 5555 5555 4444", "expiry": "08/28", "cvv": "456",
                          "name_on_card": "AMIT VERMA"}, coupon="FLAT150", name="Amit Verma", phone="9765432109",
                   address="Flat 7, Shree Apartments, Rajapeth, Amravati, Maharashtra - 444601")
    add_cart(amit, P("Brass Diya"))
    checkout(amit, {"method": "upi", "upi_id": "amit.verma@oksbi"}, name="Amit Verma", phone="9765432109",
             address="Flat 7, Shree Apartments, Rajapeth, Amravati, Maharashtra - 444601")

    # 5. Seller fulfils orders
    for o in (o_a, o_d, o_f):
        for it in o["items"]:
            if it["seller_name"] == "Ravi's Bazaar":
                set_status(seller, it["id"], "shipped")
                set_status(seller, it["id"], "delivered")
    for it in o_b["items"]:
        set_status(seller, it["id"], "shipped")

    # 6. Reviews by verified buyers
    ok(c.put(f"/products/{P('boAt')}/reviews/me", headers=cust, json={
        "rating": 5, "title": "Excellent sound for the price",
        "comment": "Bass is punchy and the battery easily lasts a full week of office commutes."}))
    ok(c.put(f"/products/{P('boAt')}/reviews/me", headers=amit, json={
        "rating": 4, "title": "Comfortable and light",
        "comment": "Good build quality. Ear cushions get slightly warm after two hours."}))
    ok(c.put(f"/products/{P('The Psychology')}/reviews/me", headers=cust, json={
        "rating": 4, "title": "Worth reading", "comment": "Simple language and practical lessons on saving."}))
    ok(c.put(f"/products/{P('Women')}/reviews/me", headers=amit, json={
        "rating": 3, "title": "Colour differs slightly", "comment": "Fabric is good but the shade is darker than shown."}))

    # 7. Returns: one approved, one pending
    yoga = next(it for it in o_a["items"] if it["product_name"].startswith("Yoga"))
    ok(c.post(f"/orders/{o_a['id']}/items/{yoga['id']}/return", headers=cust, json={
        "reason": "damaged", "comment": "The mat arrived with a tear near one corner."}))
    saree = next(it for it in o_f["items"] if it["product_name"].startswith("Women"))
    ok(c.post(f"/orders/{o_f['id']}/items/{saree['id']}/return", headers=amit, json={
        "reason": "not_as_described", "comment": "Colour is much darker than the product photo."}))
    for rr in ok(c.get("/seller/returns", headers=seller)):
        if rr["status"] == "requested" and rr["item"]["product_name"].startswith("Yoga"):
            ok(c.post(f"/seller/returns/{rr['id']}/approve", headers=seller))

    # 8. Items left in the cart for the cart/checkout screenshot
    add_cart(cust, P("Prestige"))
    add_cart(cust, P("Tata Sampann"), 3)

    # 9. Admin activity
    codes = {cp["code"] for cp in ok(c.get("/admin/coupons", headers=admin))}
    if "FESTIVE20" not in codes:
        ok(c.post("/admin/coupons", headers=admin, json={
            "code": "FESTIVE20", "description": "20% off up to ₹500 during the festive sale",
            "discount_type": "percent", "value": "20", "max_discount": "500", "min_order_amount": "999",
            "usage_limit": 500, "per_user_limit": 1}))
    ok(c.post("/admin/broadcast", headers=admin, json={
        "audience": "all", "title": "Festive sale is live",
        "message": "Use code FESTIVE20 to get 20% off (up to ₹500) on orders above ₹999."}))
    print("activity created")


if __name__ == "__main__":
    main()
