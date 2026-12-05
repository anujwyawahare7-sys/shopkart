# ShopKart – Multi-vendor e-commerce (React + FastAPI)

A deployment-ready e-commerce marketplace with role-based accounts (**Customer**, **Seller** and **Admin**), cart,
realistic (simulated) payments in **Indian Rupees (₹)** – Wallet, UPI, Cards, Net Banking and Cash on Delivery – order
management with inventory tracking, an admin console and in-app notifications.

## Features

| Area | Customer | Seller |
| --- | --- | --- |
| Auth | Sign up / log in as customer (role-checked JWT) | Sign up / log in as seller (store name required) |
| Catalogue | Browse, search, filter by category/price/stock, sort (incl. customer rating), paginate | Add / edit / hide / republish products, upload images, quick stock update |
| Reviews | 1–5 star ratings + written reviews for delivered items ("Verified purchase"), edit/delete own review, rating distribution | Average rating shown in analytics |
| Wishlist | Heart any product, wishlist page with "Move to cart" | – |
| Cart | Add, update quantity (stock-validated), remove, apply coupon codes, pick a saved address | – |
| Checkout | Pay by Wallet, UPI, Credit/Debit card, Net Banking or Cash on Delivery; simulated gateway screen; atomic stock deduction | Notified of new orders |
| Orders | Order history, tracking timeline (placed → shipped → delivered → returned), printable invoice (Save as PDF), payment details + transaction ID, cancel before shipping with automatic refund | Fulfil items (ship / deliver / cancel with auto refund to buyer); COD orders show the cash to collect |
| Returns | Request a return within 7 days of delivery (reason + comment), see the seller's decision and refund | Approve (refund buyer, restock, deduct earnings) or decline with a note |
| Wallet | ₹10,000 welcome bonus, add money via UPI / Card / Net Banking, transaction history | Earnings credited when an item is delivered |
| Notifications | In-app bell with unread count, live polling + toasts, notifications page | Same |
| Settings | Edit profile, change password, address book (up to 10 saved addresses, one default) | Edit profile & store name, change password |
| Dashboard | – | Sales, units sold, pending fulfilment, return requests, low-stock alerts, recent orders, analytics (7/30/90-day revenue chart, AOV, top products, rating) |

### Payments (simulated)
No real money moves – every method goes through a sandbox "gateway" that validates input like a real one and returns a
`pay_…` transaction reference. Card numbers/CVVs are never stored or logged (only brand + last 4 digits).

| Method | Notes |
| --- | --- |
| ShopKart Wallet | Debited atomically; refunds go back to the wallet |
| UPI | Google Pay / PhonePe / Paytm / BHIM or any UPI ID |
| Credit / Debit card | Luhn-validated; Visa, Mastercard, RuPay, Amex detected |
| Net Banking | SBI, HDFC, ICICI, Axis, Kotak, PNB, Bank of Baroda, Yes Bank |
| Cash on Delivery | Up to ₹50,000 (`COD_MAX_AMOUNT`); marked paid when delivered; nothing to refund on cancel |

Refunds for UPI / card / net-banking orders are sent back to the original payment method (simulated).

### Kira – shopping assistant (chat + voice)
A chat widget (bottom-right on every page, hidden for admins) that answers from live store data: product search with
price/category/sort ("phones under 20k"), order tracking, cancellations/returns, cart, wallet, wishlist, offers, store
policies, and sales/low-stock summaries for sellers. It only reads data the current user may see; actions (add to cart,
open an order, …) go through the normal pages/APIs.
- **Works offline by default** (rule-based, no API key).
- **Optional Google Gemini**: set `GEMINI_API_KEY` in `backend/.env` (free key at https://aistudio.google.com/apikey) and
  restart the backend. Free-form, Hindi/Hinglish and follow-up questions are then answered by Gemini using read-only store
  tools; product/order cards still come from the database. If Gemini fails or hits its quota, the rule-based answer is used.
  Note: those messages (and any order/cart data looked up) are sent to Google.
- **Voice**: mic button to speak (Chrome / Edge / Safari; needs `localhost` or HTTPS) and a speaker toggle / "Listen" link to
  have replies read aloud (all modern browsers).

**Sandbox test values**

| Input | Result |
| --- | --- |
| Card `4242 4242 4242 4242`, any future expiry, any CVV | Success |
| Card `4000 0000 0000 0002` | Declined by bank |
| Card `4000 0000 0000 9995` | Insufficient funds |
| UPI ID starting with `fail@` (e.g. `fail@okaxis`) | Declined |
| Any other valid UPI ID / bank | Success |

### Admin console (`/admin`)
Log in at **/admin/login** (link in the footer). Admin accounts cannot be created through sign-up.
- **Dashboard** – users, products, orders, gross sales, refunds, coupon discounts, COD to collect, payments by method, recent orders.
- **Users** – search/filter, activate/deactivate (deactivating a seller hides their products), credit/debit wallets with a reason.
- **Products** – search/filter (live / hidden / blocked), block a listing with a reason (seller is notified) or unblock it.
- **Orders** – filter by status, payment method and payment status; view details; cancel an order with automatic refund.
- **Coupons** – create percentage or flat coupons (max discount, minimum order, expiry date, total and per-customer limits) and enable/disable them.
- **Announcements** – send a notification to all users, customers only or sellers only.

Create or reset an admin account:
```powershell
cd backend
python -m app.create_admin --email admin@yourdomain.com --name "Site Admin"   # prompts for the password
```
(or set `ADMIN_EMAIL` + `ADMIN_PASSWORD` in Docker – `start.sh` creates the admin on boot).

### Business rules
- Stock is decremented atomically with `UPDATE … WHERE stock >= qty`, so overselling is impossible even under concurrent checkouts.
- Wallet debits use `UPDATE … WHERE wallet_balance >= total`; any failure rolls back the whole order (stock, wallet, cart).
- Cancelling (by buyer, or by seller per item) restores stock and refunds the wallet.
- Products are soft-deleted (hidden) so historical orders stay intact; order items snapshot name/price/image.
- Status changes use optimistic concurrency checks to prevent double refunds/credits.
- Coupons are validated again at checkout; the discount is split across order lines in proportion to their value. Sellers
  are credited the full item price on delivery – the platform absorbs the discount.
- Returns refund the amount actually paid for the line (price − its coupon share): to the wallet for Wallet/COD orders,
  otherwise to the original payment method. Approving a return restocks the product and deducts the seller's earnings.
- Only buyers with a delivered item can review a product; product `rating_avg` / `rating_count` are kept in sync.

## Tech stack
- **Backend:** FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt.
- **Database:** SQLite – a single local file, `backend/ecommerce.db` (no database server needed).
- **Frontend:** React 18, React Router 6, Vite. No UI framework – custom responsive CSS.
- **Deployment (optional):** Docker images (Uvicorn / Nginx) with the SQLite file on a volume.

## Database schema

```mermaid
erDiagram
  users ||--o{ products : sells
  users ||--o{ cart_items : has
  users ||--o{ orders : places
  users ||--o{ wallet_transactions : has
  users ||--o{ notifications : receives
  products ||--o{ cart_items : in
  orders ||--|{ order_items : contains
  products ||--o{ order_items : "snapshot of"
  products ||--o{ reviews : has
  users ||--o{ reviews : writes
  users ||--o{ wishlist_items : saves
  products ||--o{ wishlist_items : in
  users ||--o{ addresses : has
  orders ||--o{ order_events : timeline
  order_items ||--o| return_requests : "may have"

  users {
    int id PK
    string email UK
    string password_hash
    string full_name
    string role "customer | seller | admin"
    string store_name
    string phone
    string address_city_state_pincode
    numeric wallet_balance
    bool is_active
  }
  products {
    int id PK
    int seller_id FK
    string name
    text description
    string category
    numeric price
    int stock
    string image_url
    bool is_active
    bool is_blocked "set by admin"
    numeric rating_avg
    int rating_count
  }
  cart_items {
    int id PK
    int user_id FK
    int product_id FK
    int quantity
  }
  orders {
    int id PK
    int buyer_id FK
    string status "placed | processing | completed | cancelled"
    numeric total_amount
    numeric refunded_amount
    string payment_method "wallet | upi | card | netbanking | cod"
    string payment_status "pending | paid | partially_refunded | refunded | cancelled"
    string payment_summary "e.g. Visa •••• 4242"
    string payment_reference
    string shipping_name
    string shipping_phone
    string shipping_address
    string coupon_code
    numeric discount_amount
  }
  order_items {
    int id PK
    int order_id FK
    int product_id FK
    int seller_id FK
    string product_name
    numeric unit_price
    int quantity
    numeric subtotal
    numeric discount "coupon share"
    string status "placed | shipped | delivered | cancelled | returned"
    datetime delivered_at
  }
  wallet_transactions {
    int id PK
    int user_id FK
    string type "credit | debit"
    numeric amount
    numeric balance_after
    string description
    string reference
  }
  notifications {
    int id PK
    int user_id FK
    string type
    string title
    string message
    string link
    bool is_read
  }
  reviews {
    int id PK
    int product_id FK
    int user_id FK "unique per product"
    int rating "1-5"
    string title
    text comment
  }
  wishlist_items {
    int id PK
    int user_id FK
    int product_id FK
  }
  addresses {
    int id PK
    int user_id FK
    string label "Home | Work | Other"
    string full_name
    string phone
    string address_line
    string city
    string state
    string pincode
    bool is_default
  }
  coupons {
    int id PK
    string code UK
    string description
    string discount_type "percent | flat"
    numeric value
    numeric max_discount
    numeric min_order_amount
    datetime expires_at
    int usage_limit
    int per_user_limit
    int used_count
    bool is_active
  }
  order_events {
    int id PK
    int order_id FK
    int order_item_id FK
    string status
    string message
  }
  return_requests {
    int id PK
    int order_item_id FK "unique"
    int order_id FK
    int buyer_id FK
    int seller_id FK
    string reason
    string comment
    string status "requested | approved | rejected"
    string seller_note
    numeric refund_amount
  }
```

All money columns are `NUMERIC(12,2)`; DB-level check constraints prevent negative stock and wallet balances.
Existing databases are upgraded automatically on startup (`app/migrations.py` adds any missing columns); you can also run
`python -m app.migrations` manually.

## Quick start on another Windows laptop

1. Install **Python 3.12** (3.10 – 3.13 work; tick *Add python.exe to PATH*) and **Node.js LTS** (18+).
2. Copy the project folder **without** `backend\.venv` and `frontend\node_modules` (they only work on the machine that
   created them; `start.bat` rebuilds them).
3. Double-click **`start.bat`**. On first run it installs everything (needs internet), creates the SQLite database with
   demo data if `backend\ecommerce.db` is missing, starts both servers and opens http://localhost:5173.
   Close the two server windows to stop.

To take your existing data along, stop the backend first (so SQLite writes everything into the main file) and copy
`backend\ecommerce.db` and `backend\uploads\`. To start with fresh demo data, leave them out.
Ports 8000 and 5173 must be free.

Optional: to enable the Gemini-powered assistant, create `backend\.env` with `GEMINI_API_KEY=your-key` before starting
(the `.env` file is git-ignored – never commit it).

## Local development (manual)

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env                # optional
python -m app.seed                    # optional demo data (creates backend/ecommerce.db)
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/api/docs

Run tests:
```powershell
pytest -q
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 (Vite proxies `/api` and `/uploads` to the backend).

### Demo accounts (after `python -m app.seed`)
| Role | Email | Password |
| --- | --- | --- |
| Admin (login at `/admin/login`) | admin@demo.com | Password@123 |
| Seller | seller@demo.com | Password@123 |
| Customer | customer@demo.com | Password@123 |

Demo coupons: `WELCOME10` (10% off up to ₹200 on orders above ₹499) and `FLAT150` (₹150 off on orders above ₹1,499).

## Production deployment (Docker)

```bash
cp .env.example .env      # set SECRET_KEY (>= 32 chars)
docker compose up -d --build
```
The site is served on http://localhost (port configurable via `HTTP_PORT`). Nginx serves the React build and reverse-proxies
`/api` and `/uploads` to FastAPI. The SQLite database lives in the `data` Docker volume. Set `SEED_DEMO_DATA=true` for the first run if you want demo data (the demo admin
account is never created when `ENVIRONMENT=production`). Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` to create your admin
account on boot, and optionally `COD_MAX_AMOUNT` (default 50000).

The backend refuses to start with `ENVIRONMENT=production` unless a strong `SECRET_KEY` is configured.

### Deploying the parts separately
- **Backend** (Render/Railway/Fly/VM): build `backend/Dockerfile`, set `SECRET_KEY`, `ENVIRONMENT=production`,
  `CORS_ORIGINS=https://your-frontend-domain`. Mount persistent storage at `/app/data` (set
  `DATABASE_URL=sqlite:////app/data/ecommerce.db`) and `/app/uploads`.
- **Frontend** (Vercel/Netlify/static host): `npm run build` with `VITE_API_URL=https://your-api-domain`, and configure an
  SPA fallback to `index.html`.

### Production checklist
- Back up the SQLite file regularly (`backend/ecommerce.db`, or the `data` volume in Docker).
- Serve over HTTPS (terminate TLS at your load balancer / reverse proxy).
- Tables are created automatically on startup; for future schema changes introduce Alembic migrations.
- The built-in login rate limiter is per process – use Nginx/edge rate limiting or Redis for multi-instance setups.
- Replace the simulated gateway in `app/payments.py` with a real one (e.g. Razorpay) before handling real money.
- Remove `ADMIN_PASSWORD` from the environment after the first boot, and use a strong, unique admin password.

## API overview
| Method | Path | Role |
| --- | --- | --- |
| POST | `/api/auth/signup`, `/api/auth/login` | public |
| GET/PATCH | `/api/users/me`, POST `/api/users/me/change-password` | any |
| GET | `/api/products`, `/api/products/{id}`, `/api/products/categories` | public |
| GET/POST/PATCH/DELETE | `/api/seller/products[/{id}]`, POST `/api/seller/uploads/image` | seller |
| GET | `/api/seller/orders`, `/api/seller/stats`; PATCH `/api/seller/order-items/{id}/status` | seller |
| GET | `/api/seller/analytics?days=7\|30\|90`, `/api/seller/returns?status=`; POST `/api/seller/returns/{id}/approve`, `/api/seller/returns/{id}/reject` | seller |
| GET | `/api/products/{id}/reviews?page=` | public |
| GET/PUT/DELETE | `/api/products/{id}/reviews/me` | customer |
| GET/POST/DELETE | `/api/wishlist`, `/api/wishlist/ids`, `/api/wishlist/{product_id}` | customer |
| GET/POST/PATCH/DELETE | `/api/addresses[/{id}]`; POST `/api/addresses/{id}/default` | customer |
| GET | `/api/coupons`; POST `/api/coupons/apply` | customer |
| GET/POST/PATCH/DELETE | `/api/cart`, `/api/cart/items[/{id}]` | customer |
| POST | `/api/orders/checkout` (optional `coupon_code`), `/api/orders/{id}/cancel`, `/api/orders/{id}/items/{item_id}/return`; GET `/api/orders[/{id}]` | customer |
| GET | `/api/wallet`; POST `/api/wallet/topup` | any / customer |
| GET | `/api/admin/stats`, `/api/admin/users`, `/api/admin/products`, `/api/admin/orders[/{id}]` | admin |
| PATCH/POST | `/api/admin/users/{id}`, `/api/admin/users/{id}/wallet`, `/api/admin/products/{id}`, `/api/admin/orders/{id}/cancel`, `/api/admin/broadcast` | admin |
| GET/POST/PATCH | `/api/admin/coupons[/{id}]` | admin |
| GET | `/api/notifications`, `/api/notifications/unread-count`; POST `…/{id}/read`, `…/read-all` | any |
| GET | `/api/chat/welcome`; POST `/api/chat` (`{message, history?}`, rate limited) | public (personalised when logged in) |
| GET | `/api/health` | public |
