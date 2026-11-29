"""Seed the database with demo users and products.

Usage:  python -m app.seed
"""

from decimal import Decimal

from sqlalchemy import select

from .config import settings
from .database import SessionLocal, engine
from .migrations import upgrade_schema
from .models import Category, Coupon, DiscountType, Product, User, UserRole
from .security import hash_password
from .services import credit_wallet

DEMO_PASSWORD = "Password@123"

PRODUCTS = [
    ("boAt Rockerz 450 Bluetooth Headphones", Category.ELECTRONICS, "1499.00", 40, "Wireless on-ear headphones with up to 15 hours of playback and padded ear cushions."),
    ("Redmi Note 13 5G (8GB/128GB)", Category.ELECTRONICS, "17999.00", 15, "6.67\" AMOLED display, 108MP camera, 5000mAh battery with 33W fast charging."),
    ("Men's Cotton Kurta - Navy Blue", Category.FASHION, "799.00", 60, "Breathable pure cotton straight-fit kurta, perfect for festive and daily wear."),
    ("Women's Banarasi Silk Saree", Category.FASHION, "2499.00", 20, "Traditional Banarasi silk saree with zari border and unstitched blouse piece."),
    ("Prestige Pressure Cooker 5L", Category.HOME_KITCHEN, "1899.00", 25, "Stainless steel outer-lid pressure cooker, induction and gas stove compatible."),
    ("Milton Thermosteel Flask 1L", Category.HOME_KITCHEN, "899.00", 50, "Keeps beverages hot or cold for 24 hours. Leak-proof and rust-free."),
    ("The Psychology of Money - Morgan Housel", Category.BOOKS, "349.00", 100, "Timeless lessons on wealth, greed and happiness. Paperback edition."),
    ("Yoga Mat 6mm Anti-Slip", Category.SPORTS, "599.00", 35, "Eco-friendly TPE yoga mat with carrying strap, ideal for home workouts."),
    ("SG Kashmir Willow Cricket Bat", Category.SPORTS, "1299.00", 4, "Full size Kashmir willow bat with cane handle. Suitable for leather and tennis balls."),
    ("Himalaya Neem Face Wash 150ml", Category.BEAUTY, "199.00", 120, "Soap-free herbal formulation that purifies skin and prevents pimples."),
    ("Funskool Monopoly India Edition", Category.TOYS, "899.00", 18, "Classic property trading board game featuring Indian cities."),
    ("Tata Sampann Toor Dal 1kg", Category.GROCERY, "189.00", 200, "Unpolished toor dal, rich in protein and natural goodness."),
]

COUPONS = [
    ("WELCOME10", "10% off up to ₹200 on orders above ₹499", DiscountType.PERCENT, "10", "200", "499"),
    ("FLAT150", "Flat ₹150 off on orders above ₹1,499", DiscountType.FLAT, "150", None, "1499"),
]


def run() -> None:
    upgrade_schema(engine)
    db = SessionLocal()
    try:
        # The demo admin has a public password, so it is never created in production
        # (use `python -m app.create_admin` there instead).
        if not settings.is_production and db.scalar(select(User).where(User.email == "admin@demo.com")) is None:
            db.add(
                User(
                    email="admin@demo.com",
                    password_hash=hash_password(DEMO_PASSWORD),
                    full_name="ShopKart Admin",
                    role=UserRole.ADMIN,
                    wallet_balance=Decimal("0.00"),
                )
            )

        seller = db.scalar(select(User).where(User.email == "seller@demo.com"))
        if seller is None:
            seller = User(
                email="seller@demo.com",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Ravi Kumar",
                phone="9876543210",
                role=UserRole.SELLER,
                store_name="Ravi's Bazaar",
                city="Bengaluru",
                state="Karnataka",
                pincode="560001",
                wallet_balance=Decimal("0.00"),
            )
            db.add(seller)
            db.flush()

        customer = db.scalar(select(User).where(User.email == "customer@demo.com"))
        if customer is None:
            customer = User(
                email="customer@demo.com",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Priya Sharma",
                phone="9123456780",
                role=UserRole.CUSTOMER,
                address_line="12, MG Road",
                city="Pune",
                state="Maharashtra",
                pincode="411001",
                wallet_balance=Decimal("0.00"),
            )
            db.add(customer)
            db.flush()
            credit_wallet(db, customer.id, settings.initial_wallet_balance, "Welcome bonus", "signup")

        existing = set(db.scalars(select(Product.name).where(Product.seller_id == seller.id)).all())
        for name, category, price, stock, description in PRODUCTS:
            if name in existing:
                continue
            db.add(
                Product(
                    seller_id=seller.id,
                    name=name,
                    category=category.value,
                    price=Decimal(price),
                    stock=stock,
                    description=description,
                )
            )
        existing_codes = set(db.scalars(select(Coupon.code)).all())
        for code, description, kind, value, max_discount, min_order in COUPONS:
            if code in existing_codes:
                continue
            db.add(
                Coupon(
                    code=code,
                    description=description,
                    discount_type=kind,
                    value=Decimal(value),
                    max_discount=Decimal(max_discount) if max_discount else None,
                    min_order_amount=Decimal(min_order),
                    per_user_limit=1,
                )
            )
        db.commit()
        print("Seed complete.")
        if not settings.is_production:
            print(f"  Admin:    admin@demo.com / {DEMO_PASSWORD}")
        print(f"  Seller:   seller@demo.com / {DEMO_PASSWORD}")
        print(f"  Customer: customer@demo.com / {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    run()
