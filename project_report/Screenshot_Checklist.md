# Screenshot Checklist

All screenshots in Chapter 8 come from the running application and are stored in `screenshots/`. Two figures are still labelled placeholders and need to be captured by hand.

## Placeholders to capture

| Figure | Caption | How to capture |
|---|---|---|
| 8.13 | Simulated payment processing screen during checkout | Start the backend and frontend. Log in as a customer, add a product to the cart, choose a payment method (for example card `4111 1111 1111 1111`, any future expiry, any 3-digit CVV) and click the pay / place-order button. Take the screenshot while the processing screen is showing. |
| 8.36 | Docker Compose deployment running | From the project root run `docker compose up -d --build`, then `docker compose ps`. Capture the terminal showing the `backend` and `frontend` services running, and the site opened at `http://localhost` (port set by `HTTP_PORT`, default 80). |

**To insert a screenshot in the DOCX:**

1. Click inside the placeholder box and delete the box.
2. Insert the picture with **Insert > Pictures**, at most about 14.5 cm wide.
3. Keep the existing caption line below the picture.
4. Update all fields (`Ctrl+A`, then `F9`) and export the PDF again.

## Captured screenshots (already in the report)

| Figure | File | Content |
|---|---|---|
| 8.1 | `01_home.png` | Home page |
| 8.2 | `02_home_products.png` | Product listing with filters and sorting |
| 8.3 | `03_search_filter.png` | Electronics category filter |
| 8.4 | `04_product_detail.png` | Product detail with reviews |
| 8.5 | `05_login.png` | Customer / seller login |
| 8.6 | `06_signup.png` | Sign-up |
| 8.7 | `07_admin_login.png` | Administrator login |
| 8.8 | `08_not_found.png` | 404 page |
| 8.9 | `10_cart_checkout.png` | Cart and checkout |
| 8.10 | `11_payment_card.png` | Card payment option |
| 8.11 | `12_payment_upi.png` | UPI payment option |
| 8.12 | `12b_payment_netbanking.png` | Net banking payment option |
| 8.14 | `13_orders.png` | My Orders |
| 8.15 | `14_order_detail_delivered.png` | Delivered order with approved return |
| 8.16 | `15_order_detail_shipped.png` | Order in processing (shipped item) |
| 8.17 | `16_invoice.png` | Invoice |
| 8.18 | `17_wallet.png` | Customer wallet |
| 8.19 | `18_wishlist.png` | Wishlist |
| 8.20 | `19_notifications.png` | Notifications |
| 8.21 | `20_settings.png` | Settings and address book |
| 8.22 | `30_seller_dashboard.png` | Seller dashboard and analytics |
| 8.23 | `31_seller_products.png` | Seller products |
| 8.24 | `32_seller_product_new.png` | Add product |
| 8.25 | `33_seller_product_edit.png` | Edit product |
| 8.26 | `34_seller_orders.png` | Seller orders |
| 8.27 | `35_seller_returns.png` | Seller returns |
| 8.28 | `36_seller_wallet.png` | Seller wallet |
| 8.29 | `40_admin_dashboard.png` | Admin dashboard |
| 8.30 | `41_admin_users.png` | Admin users |
| 8.31 | `42_admin_products.png` | Admin products |
| 8.32 | `43_admin_orders.png` | Admin orders |
| 8.33 | `44_admin_coupons.png` | Admin coupons |
| 8.34 | `50_mobile_home.png` | Mobile view (390 x 844) |
| 8.35 | `60_api_docs.png` | Swagger UI at `/api/docs` |

## Optional extra screenshots

These are not required. Add them only if your department expects them.

- [ ] The project running from the terminal (backend `uvicorn` and frontend `npm run dev`).
- [ ] The `pytest` run showing `47 passed`. The text output is already reproduced in Section 7.6.
