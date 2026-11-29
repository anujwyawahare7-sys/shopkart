"""Shared business logic: wallet movements, notifications and order status."""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import set_committed_value

from .models import (
    Coupon,
    DiscountType,
    ItemStatus,
    Notification,
    NotificationType,
    Order,
    OrderEvent,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    Product,
    Review,
    TransactionType,
    User,
    WalletTransaction,
)

CENT = Decimal("0.01")


def notify(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    type_: NotificationType = NotificationType.SYSTEM,
    link: str | None = None,
) -> Notification:
    notification = Notification(user_id=user_id, title=title, message=message, type=type_, link=link)
    db.add(notification)
    return notification


def _record(db: Session, user_id: int, type_: TransactionType, amount: Decimal, description: str, reference: str | None) -> WalletTransaction:
    balance = db.scalar(select(User.wallet_balance).where(User.id == user_id))
    txn = WalletTransaction(
        user_id=user_id,
        type=type_,
        amount=amount,
        balance_after=balance,
        description=description,
        reference=reference,
    )
    db.add(txn)
    return txn


def credit_wallet(db: Session, user_id: int, amount: Decimal, description: str, reference: str | None = None) -> WalletTransaction:
    db.execute(
        update(User)
        .where(User.id == user_id)
        .values(wallet_balance=User.wallet_balance + amount)
        .execution_options(synchronize_session=False)
    )
    return _record(db, user_id, TransactionType.CREDIT, amount, description, reference)


def debit_wallet(db: Session, user_id: int, amount: Decimal, description: str, reference: str | None = None) -> WalletTransaction | None:
    """Atomically debit the wallet. Returns None if balance is insufficient."""
    result = db.execute(
        update(User)
        .where(User.id == user_id, User.wallet_balance >= amount)
        .values(wallet_balance=User.wallet_balance - amount)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        return None
    return _record(db, user_id, TransactionType.DEBIT, amount, description, reference)


def reserve_stock(db: Session, product_id: int, quantity: int) -> bool:
    """Atomically decrement stock if enough is available."""
    result = db.execute(
        update(Product)
        .where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.is_blocked.is_(False),
            Product.stock >= quantity,
        )
        .values(stock=Product.stock - quantity)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def restore_stock(db: Session, product_id: int | None, quantity: int) -> None:
    if product_id is None:
        return
    db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(stock=Product.stock + quantity)
        .execution_options(synchronize_session=False)
    )


def add_event(order: Order, status_: str, message: str, item: OrderItem | None = None) -> None:
    """Append an entry to the order's tracking timeline."""
    order.events.append(
        OrderEvent(status=status_, message=message[:300], order_item_id=item.id if item is not None else None)
    )


def recompute_order_status(order: Order) -> None:
    active = [i for i in order.items if i.status != ItemStatus.CANCELLED]
    finished = (ItemStatus.DELIVERED, ItemStatus.RETURNED)
    if not active:
        order.status = OrderStatus.CANCELLED
    elif all(i.status in finished for i in active):
        order.status = OrderStatus.COMPLETED
    elif any(i.status in (ItemStatus.SHIPPED, *finished) for i in active):
        order.status = OrderStatus.PROCESSING
    else:
        order.status = OrderStatus.PLACED

    if order.payment_method == PaymentMethod.COD and order.status != OrderStatus.COMPLETED:
        # Cash is only collected on delivery, so nothing can be refunded before that.
        order.payment_status = (
            PaymentStatus.CANCELLED if order.status == OrderStatus.CANCELLED else PaymentStatus.PENDING
        )
    elif order.refunded_amount <= 0:
        order.payment_status = PaymentStatus.PAID
    elif order.refunded_amount >= order.total_amount:
        order.payment_status = PaymentStatus.REFUNDED
    else:
        order.payment_status = PaymentStatus.PARTIALLY_REFUNDED


def refund_note(order: Order, amount: Decimal) -> str:
    if order.payment_method == PaymentMethod.COD:
        return "No payment was collected as this was a Cash on Delivery order."
    if order.payment_method == PaymentMethod.WALLET:
        return f"{format_inr(amount)} has been refunded to your ShopKart wallet."
    return (
        f"A refund of {format_inr(amount)} has been initiated to {order.payment_summary}. "
        "It usually reflects within 5-7 business days."
    )


def cancel_order_items(db: Session, order: Order, items: list[OrderItem], actor: str = "") -> Decimal:
    """Cancel items of an order: restore stock, refund prepaid amounts, update statuses.

    Uses conditional updates so concurrent status changes raise 409 instead of
    double-refunding. Returns the total value of the cancelled items.
    """
    amount = Decimal("0.00")
    for item in items:
        result = db.execute(
            update(OrderItem)
            .where(OrderItem.id == item.id, OrderItem.status == item.status)
            .values(status=ItemStatus.CANCELLED)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order was updated meanwhile, please refresh")
        set_committed_value(item, "status", ItemStatus.CANCELLED)
        restore_stock(db, item.product_id, item.quantity)
        amount += item.net_amount
        add_event(order, "cancelled", f"'{item.product_name}' cancelled {actor}".strip(), item)

    if amount > 0 and order.payment_method != PaymentMethod.COD:
        if order.payment_method == PaymentMethod.WALLET:
            credit_wallet(db, order.buyer_id, amount, f"Refund for order #{order.id}", f"order:{order.id}")
        increment_refund(db, order, amount)

    recompute_order_status(order)
    return amount


def increment_refund(db: Session, order: Order, amount: Decimal) -> None:
    # SQL-side increment avoids lost updates when items are refunded concurrently.
    order.refunded_amount = Order.refunded_amount + amount
    db.flush()
    db.refresh(order, ["refunded_amount"])


# ---------- Coupons ----------


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def coupon_is_live(coupon: Coupon) -> bool:
    if not coupon.is_active:
        return False
    if coupon.expires_at is not None and _aware(coupon.expires_at) <= datetime.now(timezone.utc):
        return False
    return coupon.usage_limit is None or coupon.used_count < coupon.usage_limit


def coupon_discount(coupon: Coupon, subtotal: Decimal) -> Decimal:
    if coupon.discount_type == DiscountType.PERCENT:
        discount = (subtotal * coupon.value / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        if coupon.max_discount is not None:
            discount = min(discount, coupon.max_discount)
    else:
        discount = coupon.value
    # The buyer always pays at least ₹1.
    return max(Decimal("0.00"), min(discount, subtotal - Decimal("1.00")))


def quote_coupon(db: Session, code: str, user_id: int, subtotal: Decimal) -> tuple[Coupon, Decimal]:
    """Validate a coupon for this buyer and cart value. Raises 400 with a user-friendly reason."""

    def fail(detail: str) -> HTTPException:
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    coupon = db.scalar(select(Coupon).where(Coupon.code == code.strip().upper()))
    if coupon is None or not coupon.is_active:
        raise fail("Invalid coupon code")
    if coupon.expires_at is not None and _aware(coupon.expires_at) <= datetime.now(timezone.utc):
        raise fail("This coupon has expired")
    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        raise fail("This coupon is no longer available")
    if subtotal < coupon.min_order_amount:
        raise fail(
            f"Add items worth {format_inr(coupon.min_order_amount - subtotal)} more to use {coupon.code} "
            f"(minimum order {format_inr(coupon.min_order_amount)})"
        )
    used = db.scalar(
        select(func.count(Order.id)).where(Order.buyer_id == user_id, Order.coupon_code == coupon.code)
    )
    if used >= coupon.per_user_limit:
        raise fail("You have already used this coupon")
    discount = coupon_discount(coupon, subtotal)
    if discount <= 0:
        raise fail("This coupon cannot be applied to your cart")
    return coupon, discount


def redeem_coupon(db: Session, coupon: Coupon) -> None:
    """Atomically count one use of the coupon, respecting its global usage limit."""
    stmt = update(Coupon).where(Coupon.id == coupon.id, Coupon.is_active.is_(True))
    if coupon.usage_limit is not None:
        stmt = stmt.where(Coupon.used_count < Coupon.usage_limit)
    result = db.execute(stmt.values(used_count=Coupon.used_count + 1).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This coupon is no longer available")


def allocate_discount(lines: list[Decimal], discount: Decimal) -> list[Decimal]:
    """Split a discount across order lines in proportion to their value (sums exactly to discount)."""
    total = sum(lines, Decimal("0"))
    if discount <= 0 or total <= 0:
        return [Decimal("0.00")] * len(lines)
    shares = [(discount * line / total).quantize(CENT, rounding=ROUND_HALF_UP) for line in lines[:-1]]
    shares.append(discount - sum(shares, Decimal("0")))
    return shares


# ---------- Reviews ----------


def refresh_product_rating(db: Session, product_id: int) -> None:
    db.flush()
    avg, count = db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(Review.product_id == product_id)
    ).one()
    db.execute(
        update(Product)
        .where(Product.id == product_id)
        .values(
            rating_avg=Decimal(str(avg or 0)).quantize(CENT, rounding=ROUND_HALF_UP),
            rating_count=count,
        )
        .execution_options(synchronize_session=False)
    )


def escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def format_inr(amount: Decimal) -> str:
    """Format a number using the Indian numbering system, e.g. 1,23,456.00."""
    amount = Decimal(amount).quantize(Decimal("0.01"))
    sign = "-" if amount < 0 else ""
    integer, _, fraction = f"{abs(amount):.2f}".partition(".")
    if len(integer) > 3:
        head, tail = integer[:-3], integer[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        integer = ",".join(groups + [tail])
    return f"{sign}\u20b9{integer}.{fraction}"
