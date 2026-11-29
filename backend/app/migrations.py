"""Lightweight, idempotent schema upgrades.

Creates missing tables and adds columns introduced after the first release so
existing SQLite / PostgreSQL databases keep working without manual steps.

Usage:  python -m app.migrations
"""

import logging

from sqlalchemy import Engine, inspect, text

from . import models  # noqa: F401  (register models)
from .database import Base, engine

logger = logging.getLogger("shopkart.migrations")

# table -> [(column, DDL type/default, optional backfill SQL run once after adding)]
# Values are constants defined here; nothing user-controlled is interpolated.
ADDED_COLUMNS: dict[str, list[tuple[str, str, str | None]]] = {
    "orders": [
        ("payment_method", "VARCHAR(20) NOT NULL DEFAULT 'wallet'", None),
        (
            "payment_status",
            "VARCHAR(20) NOT NULL DEFAULT 'paid'",
            "UPDATE orders SET payment_status = 'refunded' WHERE status = 'cancelled'",
        ),
        ("payment_summary", "VARCHAR(120)", "UPDATE orders SET payment_summary = 'ShopKart Wallet'"),
        ("payment_reference", "VARCHAR(40)", None),
        ("coupon_code", "VARCHAR(30)", None),
        ("discount_amount", "NUMERIC(12, 2) NOT NULL DEFAULT 0", None),
    ],
    "products": [
        ("is_blocked", "BOOLEAN NOT NULL DEFAULT FALSE", None),
        ("rating_avg", "NUMERIC(3, 2) NOT NULL DEFAULT 0", None),
        ("rating_count", "INTEGER NOT NULL DEFAULT 0", None),
    ],
    "order_items": [
        ("discount", "NUMERIC(12, 2) NOT NULL DEFAULT 0", None),
        (
            "delivered_at",
            "TIMESTAMP",
            "UPDATE order_items SET delivered_at = updated_at WHERE status = 'delivered'",
        ),
    ],
}

# Orders created before the tracking timeline existed get a "placed" event so the timeline is never empty.
BACKFILL_ORDER_EVENTS = """
INSERT INTO order_events (order_id, status, message, created_at)
SELECT o.id, 'placed', 'Order placed', o.created_at FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_events e WHERE e.order_id = o.id)
"""


def upgrade_schema(bind: Engine = engine) -> None:
    Base.metadata.create_all(bind=bind)
    inspector = inspect(bind)
    with bind.begin() as conn:
        for table, columns in ADDED_COLUMNS.items():
            existing = {c["name"] for c in inspector.get_columns(table)}
            for name, ddl, backfill in columns:
                if name in existing:
                    continue
                logger.info("Adding column %s.%s", table, name)
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                if backfill:
                    conn.execute(text(backfill))
        conn.execute(text(BACKFILL_ORDER_EVENTS))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    upgrade_schema()
    print("Database schema is up to date.")
