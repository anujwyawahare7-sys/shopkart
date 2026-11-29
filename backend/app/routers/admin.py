import math
from datetime import datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.exc import IntegrityError

from ..deps import CurrentAdmin, DbSession
from ..models import (
    Coupon,
    ItemStatus,
    Notification,
    NotificationType,
    Order,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    Product,
    TransactionType,
    User,
    UserRole,
)
from ..schemas import (
    AdminCouponOut,
    AdminOrderOut,
    AdminProductUpdate,
    AdminStats,
    AdminUserOut,
    AdminUserUpdate,
    Broadcast,
    CouponCreate,
    CouponUpdate,
    MessageResponse,
    Page,
    PaymentMethodStat,
    ProductOut,
    WalletAdjustment,
)
from ..services import (
    cancel_order_items,
    credit_wallet,
    debit_wallet,
    escape_like,
    format_inr,
    notify,
    refund_note,
)

router = APIRouter(prefix="/admin", tags=["admin"])

PageNo = Query(default=1, ge=1)
PageSize = Query(default=20, ge=1, le=100)


def _pages(total: int, page_size: int) -> int:
    return max(1, math.ceil(total / page_size))


def _like(q: str) -> str:
    return f"%{escape_like(q.strip())}%"


# ---------- Dashboard ----------


@router.get("/stats", response_model=AdminStats)
def stats(_admin: CurrentAdmin, db: DbSession) -> AdminStats:
    role_counts = dict(db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all())
    inactive = db.scalar(select(func.count(User.id)).where(User.is_active.is_(False))) or 0

    total_products = db.scalar(select(func.count(Product.id))) or 0
    live = db.scalar(
        select(func.count(Product.id)).where(Product.is_active.is_(True), Product.is_blocked.is_(False))
    ) or 0
    blocked = db.scalar(select(func.count(Product.id)).where(Product.is_blocked.is_(True))) or 0
    out_of_stock = db.scalar(
        select(func.count(Product.id)).where(Product.is_active.is_(True), Product.stock == 0)
    ) or 0

    by_status = {s.value: 0 for s in OrderStatus}
    for st, count in db.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all():
        by_status[st.value] = count

    net_amount = OrderItem.subtotal - OrderItem.discount
    gross = db.scalar(
        select(func.coalesce(func.sum(net_amount), 0)).where(
            OrderItem.status.not_in([ItemStatus.CANCELLED, ItemStatus.RETURNED])
        )
    )
    refunded = db.scalar(select(func.coalesce(func.sum(Order.refunded_amount), 0)))
    discounts = db.scalar(
        select(func.coalesce(func.sum(Order.discount_amount), 0)).where(Order.status != OrderStatus.CANCELLED)
    )
    cod_pending = db.scalar(
        select(func.coalesce(func.sum(net_amount), 0))
        .join_from(OrderItem, Order)
        .where(
            Order.payment_method == PaymentMethod.COD,
            OrderItem.status.in_([ItemStatus.PLACED, ItemStatus.SHIPPED]),
        )
    )
    by_method = {
        m: (count, amount)
        for m, count, amount in db.execute(
            select(Order.payment_method, func.count(Order.id), func.coalesce(func.sum(Order.total_amount), 0))
            .group_by(Order.payment_method)
        ).all()
    }
    payments = [
        PaymentMethodStat(method=m, orders=by_method.get(m, (0, 0))[0], amount=by_method.get(m, (0, 0))[1])
        for m in PaymentMethod
    ]
    recent = db.scalars(select(Order).order_by(Order.created_at.desc(), Order.id.desc()).limit(6)).all()

    return AdminStats(
        total_customers=role_counts.get(UserRole.CUSTOMER, 0),
        total_sellers=role_counts.get(UserRole.SELLER, 0),
        inactive_users=inactive,
        total_products=total_products,
        live_products=live,
        blocked_products=blocked,
        out_of_stock_products=out_of_stock,
        total_orders=sum(by_status.values()),
        orders_by_status=by_status,
        gross_sales=gross,
        total_refunded=refunded,
        total_discounts=discounts,
        cod_pending_amount=cod_pending,
        payments_by_method=payments,
        recent_orders=[AdminOrderOut.model_validate(o) for o in recent],
    )


# ---------- Users ----------


def _get_user(db: DbSession, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin accounts cannot be modified here")
    return user


@router.get("/users", response_model=Page[AdminUserOut])
def list_users(
    _admin: CurrentAdmin,
    db: DbSession,
    q: str | None = Query(default=None, max_length=100),
    role: UserRole | None = None,
    state: Literal["active", "inactive"] | None = Query(default=None, alias="status"),
    page: int = PageNo,
    page_size: int = PageSize,
) -> Page[AdminUserOut]:
    filters = []
    if q and q.strip():
        like = _like(q)
        filters.append(
            or_(
                User.email.ilike(like, escape="\\"),
                User.full_name.ilike(like, escape="\\"),
                User.store_name.ilike(like, escape="\\"),
                User.phone.ilike(like, escape="\\"),
            )
        )
    if role:
        filters.append(User.role == role)
    if state:
        filters.append(User.is_active.is_(state == "active"))
    total = db.scalar(select(func.count(User.id)).where(*filters)) or 0
    users = db.scalars(
        select(User).where(*filters).order_by(User.created_at.desc(), User.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return Page[AdminUserOut](
        items=[AdminUserOut.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        pages=_pages(total, page_size),
    )


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: int, payload: AdminUserUpdate, _admin: CurrentAdmin, db: DbSession) -> AdminUserOut:
    user = _get_user(db, user_id)
    if user.is_active != payload.is_active:
        user.is_active = payload.is_active
        if not payload.is_active and user.role == UserRole.SELLER:
            # A suspended seller's listings disappear from the store immediately.
            db.execute(
                update(Product)
                .where(Product.seller_id == user.id, Product.is_active.is_(True))
                .values(is_active=False)
                .execution_options(synchronize_session=False)
            )
        if payload.is_active:
            message = "Your account has been reactivated by the ShopKart team."
            if user.role == UserRole.SELLER:
                message += " Re-publish your products from My Products to make them visible again."
            notify(db, user.id, "Account reactivated", message, NotificationType.SYSTEM)
        db.commit()
        db.refresh(user)
    return AdminUserOut.model_validate(user)


@router.post("/users/{user_id}/wallet", response_model=AdminUserOut)
def adjust_wallet(user_id: int, payload: WalletAdjustment, _admin: CurrentAdmin, db: DbSession) -> AdminUserOut:
    user = _get_user(db, user_id)
    description = f"Adjustment by ShopKart: {payload.reason}"
    try:
        if payload.type == TransactionType.CREDIT:
            credit_wallet(db, user.id, payload.amount, description, "admin")
            verb = "credited to"
        else:
            if debit_wallet(db, user.id, payload.amount, description, "admin") is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User does not have enough wallet balance")
            verb = "debited from"
        notify(
            db,
            user.id,
            "Wallet adjusted",
            f"{format_inr(payload.amount)} has been {verb} your wallet. Reason: {payload.reason}",
            NotificationType.WALLET,
            "/wallet",
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(user)
    return AdminUserOut.model_validate(user)


# ---------- Products ----------


@router.get("/products", response_model=Page[ProductOut])
def list_products(
    _admin: CurrentAdmin,
    db: DbSession,
    q: str | None = Query(default=None, max_length=100),
    state: Literal["live", "hidden", "blocked"] | None = Query(default=None, alias="status"),
    page: int = PageNo,
    page_size: int = PageSize,
) -> Page[ProductOut]:
    stmt = select(Product).join(User, Product.seller_id == User.id)
    count = select(func.count(Product.id)).join(User, Product.seller_id == User.id)
    filters = []
    if q and q.strip():
        like = _like(q)
        filters.append(
            or_(
                Product.name.ilike(like, escape="\\"),
                User.store_name.ilike(like, escape="\\"),
                User.full_name.ilike(like, escape="\\"),
            )
        )
    if state == "live":
        filters += [Product.is_active.is_(True), Product.is_blocked.is_(False)]
    elif state == "hidden":
        filters += [Product.is_active.is_(False), Product.is_blocked.is_(False)]
    elif state == "blocked":
        filters.append(Product.is_blocked.is_(True))
    total = db.scalar(count.where(*filters)) or 0
    products = db.scalars(
        stmt.where(*filters).order_by(Product.created_at.desc(), Product.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return Page[ProductOut](
        items=[ProductOut.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        pages=_pages(total, page_size),
    )


@router.patch("/products/{product_id}", response_model=ProductOut)
def moderate_product(product_id: int, payload: AdminProductUpdate, _admin: CurrentAdmin, db: DbSession) -> ProductOut:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if product.is_blocked != payload.is_blocked:
        product.is_blocked = payload.is_blocked
        if payload.is_blocked:
            reason = f" Reason: {payload.reason}" if payload.reason else ""
            notify(
                db,
                product.seller_id,
                "Product blocked by admin",
                f"'{product.name}' has been removed from the store by the ShopKart team.{reason}"[:500],
                NotificationType.PRODUCT,
                "/seller/products",
            )
        else:
            notify(
                db,
                product.seller_id,
                "Product unblocked",
                f"'{product.name}' has been approved and can be sold again.",
                NotificationType.PRODUCT,
                "/seller/products",
            )
        db.commit()
        db.refresh(product)
    return ProductOut.model_validate(product)


# ---------- Orders ----------


@router.get("/orders", response_model=Page[AdminOrderOut])
def list_orders(
    _admin: CurrentAdmin,
    db: DbSession,
    q: str | None = Query(default=None, max_length=100),
    order_status: OrderStatus | None = Query(default=None, alias="status"),
    payment_method: PaymentMethod | None = None,
    payment_status: PaymentStatus | None = None,
    page: int = PageNo,
    page_size: int = PageSize,
) -> Page[AdminOrderOut]:
    filters = []
    if q and q.strip():
        term = q.strip().lstrip("#")
        like = _like(term)
        conditions = [User.email.ilike(like, escape="\\"), User.full_name.ilike(like, escape="\\")]
        if term.isdigit():
            conditions.append(Order.id == int(term))
        filters.append(or_(*conditions))
    if order_status:
        filters.append(Order.status == order_status)
    if payment_method:
        filters.append(Order.payment_method == payment_method)
    if payment_status:
        filters.append(Order.payment_status == payment_status)
    base = select(Order).join(User, Order.buyer_id == User.id)
    total = db.scalar(select(func.count(Order.id)).join(User, Order.buyer_id == User.id).where(*filters)) or 0
    orders = db.scalars(
        base.where(*filters).order_by(Order.created_at.desc(), Order.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return Page[AdminOrderOut](
        items=[AdminOrderOut.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
        pages=_pages(total, page_size),
    )


def _get_order(db: DbSession, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.get("/orders/{order_id}", response_model=AdminOrderOut)
def get_order(order_id: int, _admin: CurrentAdmin, db: DbSession) -> AdminOrderOut:
    return AdminOrderOut.model_validate(_get_order(db, order_id))


@router.post("/orders/{order_id}/cancel", response_model=AdminOrderOut)
def cancel_order(order_id: int, _admin: CurrentAdmin, db: DbSession) -> AdminOrderOut:
    """Cancel every item that has not been delivered yet (placed or shipped)."""
    order = _get_order(db, order_id)
    to_cancel = [i for i in order.items if i.status in (ItemStatus.PLACED, ItemStatus.SHIPPED)]
    if not to_cancel:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Nothing left to cancel in this order")
    try:
        sellers = {i.seller_id for i in to_cancel}
        amount = cancel_order_items(db, order, to_cancel, "by ShopKart support")
        notify(
            db,
            order.buyer_id,
            "Order cancelled by ShopKart",
            f"Order #{order.id} was cancelled by our support team. {refund_note(order, amount)}",
            NotificationType.ORDER,
            f"/orders/{order.id}",
        )
        for seller_id in sellers:
            notify(db, seller_id, "Order cancelled by admin", f"Order #{order.id} was cancelled by the ShopKart team.", NotificationType.ORDER, "/seller/orders")
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(order)
    return AdminOrderOut.model_validate(order)


# ---------- Coupons ----------

IST = timezone(timedelta(hours=5, minutes=30))


@router.get("/coupons", response_model=list[AdminCouponOut])
def list_coupons(_admin: CurrentAdmin, db: DbSession) -> list[AdminCouponOut]:
    coupons = db.scalars(select(Coupon).order_by(Coupon.created_at.desc(), Coupon.id.desc())).all()
    return [AdminCouponOut.model_validate(c) for c in coupons]


@router.post("/coupons", response_model=AdminCouponOut, status_code=status.HTTP_201_CREATED)
def create_coupon(payload: CouponCreate, _admin: CurrentAdmin, db: DbSession) -> AdminCouponOut:
    if db.scalar(select(Coupon.id).where(Coupon.code == payload.code)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Coupon {payload.code} already exists")
    expires_at = (
        # Valid through the end of the chosen day in India.
        datetime.combine(payload.expires_on, time.max, tzinfo=IST).astimezone(timezone.utc)
        if payload.expires_on
        else None
    )
    coupon = Coupon(
        code=payload.code,
        description=payload.description or "",
        discount_type=payload.discount_type,
        value=payload.value,
        max_discount=payload.max_discount,
        min_order_amount=payload.min_order_amount,
        expires_at=expires_at,
        usage_limit=payload.usage_limit,
        per_user_limit=payload.per_user_limit,
    )
    db.add(coupon)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Coupon {payload.code} already exists") from None
    db.refresh(coupon)
    return AdminCouponOut.model_validate(coupon)


@router.patch("/coupons/{coupon_id}", response_model=AdminCouponOut)
def update_coupon(coupon_id: int, payload: CouponUpdate, _admin: CurrentAdmin, db: DbSession) -> AdminCouponOut:
    coupon = db.get(Coupon, coupon_id)
    if coupon is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found")
    coupon.is_active = payload.is_active
    db.commit()
    db.refresh(coupon)
    return AdminCouponOut.model_validate(coupon)


# ---------- Announcements ----------


@router.post("/broadcast", response_model=MessageResponse)
def broadcast(payload: Broadcast, _admin: CurrentAdmin, db: DbSession) -> MessageResponse:
    stmt = select(User.id).where(User.is_active.is_(True), User.role != UserRole.ADMIN)
    if payload.audience == "customers":
        stmt = stmt.where(User.role == UserRole.CUSTOMER)
    elif payload.audience == "sellers":
        stmt = stmt.where(User.role == UserRole.SELLER)
    user_ids = db.scalars(stmt).all()
    if user_ids:
        db.execute(
            insert(Notification),
            [
                {
                    "user_id": uid,
                    "title": payload.title,
                    "message": payload.message,
                    "type": NotificationType.SYSTEM,
                    "is_read": False,
                }
                for uid in user_ids
            ],
        )
        db.commit()
    return MessageResponse(message=f"Announcement sent to {len(user_ids)} user(s)")
