"""Capture screenshots of the running ShopKart instance (frontend on :5174)."""
import os
import httpx
from playwright.sync_api import sync_playwright

WEB = "http://localhost:5174"
API = WEB + "/api"
OUT = os.path.join(os.path.dirname(__file__), "..", "screenshots")
PW = "Password@123"
VIEW = {"width": 1366, "height": 768}
MAX_H = 1500


def token(email, role=None):
    body = {"email": email, "password": PW}
    if role:
        body["role"] = role
    r = httpx.post(API + "/auth/login", json=body)
    r.raise_for_status()
    return r.json()["access_token"]


def api(tok, path):
    r = httpx.get(API + path, headers={"Authorization": f"Bearer {tok}"})
    r.raise_for_status()
    return r.json()


def items(data):
    return data["items"] if isinstance(data, dict) else data


def main():
    os.makedirs(OUT, exist_ok=True)
    ctok = token("customer@demo.com")
    stok = token("seller@demo.com")
    orders = api(ctok, "/orders")
    by_status = {}
    for o in orders:
        statuses = {i["status"] for i in o["items"]}
        names = " ".join(i["product_name"] for i in o["items"])
        by_status.setdefault(frozenset(statuses), []).append((o["id"], names))
    print("orders:", by_status)
    delivered = next(o for o in orders if any("Yoga" in i["product_name"] for i in o["items"]))
    shipped = next(o for o in orders if any("Redmi" in i["product_name"] for i in o["items"]))
    prods = items(httpx.get(API + "/products", params={"q": "Headphones"}).json())
    headphones = prods[0]["id"]
    sprods = api(stok, "/seller/products")
    edit_id = sprods[0]["id"]

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")

        def session(tok=None):
            ctx = browser.new_context(viewport=VIEW, device_scale_factor=1.5)
            if tok:
                ctx.add_init_script(f"localStorage.setItem('shopkart_token', '{tok}')")
            return ctx, ctx.new_page()

        def shot(page, name, path=None, full=True, action=None, wait=900, selector=None):
            if path is not None:
                page.goto(WEB + path)
                page.wait_for_load_state("networkidle")
            if action:
                action(page)
                page.wait_for_load_state("networkidle")
            page.wait_for_timeout(wait)
            out = os.path.join(OUT, name + ".png")
            if selector:
                page.add_style_tag(content="header{position:static !important}")
                page.locator(selector).first.screenshot(path=out)
            elif full:
                h = min(page.evaluate("document.documentElement.scrollHeight"), MAX_H)
                page.screenshot(path=out, full_page=True, clip={"x": 0, "y": 0, "width": VIEW["width"], "height": h})
            else:
                page.screenshot(path=out)
            print("saved", name)

        # Public / guest
        ctx, pg = session()
        shot(pg, "01_home", "/", full=False)
        shot(pg, "02_home_products", None, action=lambda p: p.evaluate("window.scrollTo(0, 380)"), full=False)

        def do_search(p):
            p.evaluate("window.scrollTo(0, 0)")
            p.select_option("select >> nth=0", "Electronics")
            p.wait_for_load_state("networkidle")
            p.evaluate("window.scrollTo(0, 380)")
        shot(pg, "03_search_filter", "/", action=do_search, full=False)
        shot(pg, "04_product_detail", f"/products/{headphones}")
        shot(pg, "05_login", "/login", full=False)
        shot(pg, "06_signup", "/signup", full=False)
        shot(pg, "07_admin_login", "/admin/login", full=False)
        shot(pg, "08_not_found", "/no-such-page", full=False)
        ctx.close()

        # Customer
        ctx, pg = session(ctok)
        shot(pg, "10_cart_checkout", "/cart")

        def pick_card(p):
            p.click("input[name=payment-method][value=card]")
        shot(pg, "11_payment_card", None, action=pick_card, selector=".pay-options")

        def pick_upi(p):
            p.click("input[name=payment-method][value=upi]")
        shot(pg, "12_payment_upi", None, action=pick_upi, selector=".pay-options")

        def pick_nb(p):
            p.click("input[name=payment-method][value=netbanking]")
        shot(pg, "12b_payment_netbanking", None, action=pick_nb, selector=".pay-options")
        shot(pg, "13_orders", "/orders")
        shot(pg, "14_order_detail_delivered", f"/orders/{delivered['id']}")
        shot(pg, "15_order_detail_shipped", f"/orders/{shipped['id']}")
        shot(pg, "16_invoice", f"/orders/{delivered['id']}/invoice")
        shot(pg, "17_wallet", "/wallet")
        shot(pg, "18_wishlist", "/wishlist")
        shot(pg, "19_notifications", "/notifications")
        shot(pg, "20_settings", "/settings")
        ctx.close()

        # Seller
        ctx, pg = session(stok)
        shot(pg, "30_seller_dashboard", "/seller")
        shot(pg, "31_seller_products", "/seller/products")
        shot(pg, "32_seller_product_new", "/seller/products/new")
        shot(pg, "33_seller_product_edit", f"/seller/products/{edit_id}/edit")
        shot(pg, "34_seller_orders", "/seller/orders")
        shot(pg, "35_seller_returns", "/seller/returns")
        shot(pg, "36_seller_wallet", "/wallet")
        ctx.close()

        # Admin
        atok = token("admin@demo.com", "admin")
        ctx, pg = session(atok)
        shot(pg, "40_admin_dashboard", "/admin")
        shot(pg, "41_admin_users", "/admin/users")
        shot(pg, "42_admin_products", "/admin/products")
        shot(pg, "43_admin_orders", "/admin/orders")
        shot(pg, "44_admin_coupons", "/admin/coupons")
        ctx.close()

        # Mobile view of the home page
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
        pg = ctx.new_page()
        shot(pg, "50_mobile_home", "/", full=False)
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
