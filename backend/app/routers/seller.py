from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.orm.attributes import set_committed_value

from ..config import settings
from ..deps import CurrentSeller, DbSession
from ..models import (
    ItemStatus,
    NotificationType,
    Order,
    OrderItem,
    PaymentMethod,
    Product,
    ReturnRequest,
    ReturnStatus,
    Review,
    utcnow,
)
from ..schemas import (
    DailyPoint,
    ItemStatusUpdate,
    LowStockProduct,
    MessageResponse,
    OrderItemOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    ReturnReject,
    SellerAnalytics,
    SellerOrderItemOut,
    SellerReturnOut,
    SellerStats,
    TopProduct,
    UploadResponse,
)
from ..services import (
    add_event,
    cancel_order_items,
    credit_wallet,
    debit_wallet,
    format_inr,
    increment_refund,
    notify,
    recompute_order_status,
    refund_note,
    restore_stock,
)

router = APIRouter(prefix="/seller", tags=["seller"])

LOW_STOCK_THRESHOLD = 5
IST = timezone(timedelta(hours=5, minutes=30))

ALLOWED_TRANSITIONS: dict[ItemStatus, set[ItemStatus]] = {
    ItemStatus.PLACED: {ItemStatus.SHIPPED, ItemStatus.CANCELLED},
    ItemStatus.SHIPPED: {ItemStatus.DELIVERED},
    ItemStatus.DELIVERED: set(),
    ItemStatus.CANCELLED: set(),
    ItemStatus.RETURNED: set(),
}


def _own_product(db: DbSession, seller_id: int, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or product.seller_id != seller_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


# ---------- Products ----------


@router.get("/products", response_model=list[ProductOut])
def my_products(seller: CurrentSeller, db: DbSession, include_inactive: bool = True) -> list[ProductOut]:
    stmt = select(Product).where(Product.seller_id == seller.id)
    if not include_inactive:
        stmt = stmt.where(Product.is_active.is_(True))
    products = db.scalars(stmt.order_by(Product.created_at.desc(), Product.id.desc())).all()
    return [ProductOut.model_validate(p) for p in products]


@router.get("/products/{product_id}", response_model=ProductOut)
def my_product(product_id: int, seller: CurrentSeller, db: DbSession) -> ProductOut:
    return ProductOut.model_validate(_own_product(db, seller.id, product_id))


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, seller: CurrentSeller, db: DbSession) -> ProductOut:
    data = payload.model_dump()
    data["category"] = payload.category.value
    product = Product(seller_id=seller.id, **data)
    db.add(product)
    db.commit()
    db.refresh(product)
    return ProductOut.model_validate(product)


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, seller: CurrentSeller, db: DbSession) -> ProductOut:
    product = _own_product(db, seller.id, product_id)
    data = payload.model_dump(exclude_unset=True)
    for required in ("name", "category", "price", "stock", "is_active"):
        if required in data and data[required] is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"{required} cannot be empty")
    if "category" in data:
        data["category"] = payload.category.value
    for key, value in data.items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return ProductOut.model_validate(product)


@router.delete("/products/{product_id}", response_model=MessageResponse)
def delete_product(product_id: int, seller: CurrentSeller, db: DbSession) -> MessageResponse:
    """Soft delete: hides the product from the store but keeps order history intact."""
    product = _own_product(db, seller.id, product_id)
    product.is_active = False
    db.commit()
    return MessageResponse(message="Product removed from store")


_SIGNATURES: list[tuple[bytes, str]] = [
    (b"\xff\xd8\xff", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
]


def _detect_image_ext(data: bytes) -> str | None:
    for signature, ext in _SIGNATURES:
        if data.startswith(signature):
            return ext
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


@router.post("/uploads/image", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(seller: CurrentSeller, file: UploadFile = File(...)) -> UploadResponse:
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image must be smaller than {settings.max_upload_size_mb} MB",
        )
    ext = _detect_image_ext(data)
    if ext is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only JPG, PNG, GIF or WEBP images are allowed")
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{ext}"
    (upload_dir / filename).write_bytes(data)
    return UploadResponse(url=f"/uploads/{filename}")


# ---------- Orders / sales ----------


def _seller_item_out(item: OrderItem) -> SellerOrderItemOut:
    order = item.order
    return SellerOrderItemOut(
        **dict(OrderItemOut.model_validate(item)),
        order_id=order.id,
        buyer_name=order.buyer.full_name,
        shipping_name=order.shipping_name,
        shipping_phone=order.shipping_phone,
        shipping_address=order.shipping_address,
        payment_method=order.payment_method,
        ordered_at=order.created_at,
    )


@router.get("/orders", response_model=list[SellerOrderItemOut])
def my_sales(
    seller: CurrentSeller,
    db: DbSession,
    status_filter: ItemStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[SellerOrderItemOut]:
    stmt = select(OrderItem).join(Order).where(OrderItem.seller_id == seller.id)
    if status_filter is not None:
        stmt = stmt.where(OrderItem.status == status_filter)
    items = db.scalars(stmt.order_by(Order.created_at.desc(), OrderItem.id.desc()).limit(limit)).all()
    return [_seller_item_out(i) for i in items]


@router.patch("/order-items/{item_id}/status", response_model=SellerOrderItemOut)
def update_item_status(item_id: int, payload: ItemStatusUpdate, seller: CurrentSeller, db: DbSession) -> SellerOrderItemOut:
    item = db.get(OrderItem, item_id)
    if item is None or item.seller_id != seller.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order item not found")

    current, new = item.status, payload.status
    if new not in ALLOWED_TRANSITIONS[current]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot change status from {current.value} to {new.value}",
        )

    order = item.order
    buyer_id = order.buyer_id
    link = f"/orders/{order.id}"

    if new == ItemStatus.CANCELLED:
        try:
            amount = cancel_order_items(db, order, [item], "by the seller")
            notify(
                db,
                buyer_id,
                "Item cancelled by seller",
                f"'{item.product_name}' from order #{order.id} was cancelled. {refund_note(order, amount)}",
                NotificationType.ORDER,
                link,
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(item)
        return _seller_item_out(item)

    # Optimistic concurrency: only update if status hasn't changed meanwhile.
    values: dict = {"status": new}
    if new == ItemStatus.DELIVERED:
        values["delivered_at"] = utcnow()
    result = db.execute(
        update(OrderItem)
        .where(OrderItem.id == item.id, OrderItem.status == current)
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order item was updated by another request")
    db.refresh(item)

    if new == ItemStatus.SHIPPED:
        add_event(order, "shipped", f"'{item.product_name}' shipped by {item.seller_name}", item)
        notify(db, buyer_id, "Your item has shipped", f"'{item.product_name}' from order #{order.id} is on its way.", NotificationType.ORDER, link)
    elif new == ItemStatus.DELIVERED:
        add_event(order, "delivered", f"'{item.product_name}' delivered", item)
        credit_wallet(db, seller.id, item.subtotal, f"Earnings for '{item.product_name}' (order #{order.id})", f"order_item:{item.id}")
        cash = " Cash collected on delivery." if order.payment_method == PaymentMethod.COD else ""
        notify(db, buyer_id, "Item delivered", f"'{item.product_name}' from order #{order.id} has been delivered.{cash}", NotificationType.ORDER, link)
        notify(db, seller.id, "Payment received", f"{format_inr(item.subtotal)} credited for order #{order.id}.", NotificationType.WALLET, "/wallet")

    recompute_order_status(order)
    db.commit()
    db.refresh(item)
    return _seller_item_out(item)


@router.get("/stats", response_model=SellerStats)
def seller_stats(seller: CurrentSeller, db: DbSession) -> SellerStats:
    total_products = db.scalar(select(func.count(Product.id)).where(Product.seller_id == seller.id)) or 0
    active_products = db.scalar(
        select(func.count(Product.id)).where(Product.seller_id == seller.id, Product.is_active.is_(True))
    ) or 0
    low_stock = db.scalar(
        select(func.count(Product.id)).where(
            Product.seller_id == seller.id, Product.is_active.is_(True), Product.stock <= LOW_STOCK_THRESHOLD
        )
    ) or 0
    units, revenue = db.execute(
        select(func.coalesce(func.sum(OrderItem.quantity), 0), func.coalesce(func.sum(OrderItem.subtotal), 0)).where(
            OrderItem.seller_id == seller.id, OrderItem.status.not_in([ItemStatus.CANCELLED, ItemStatus.RETURNED])
        )
    ).one()
    pending = db.scalar(
        select(func.count(OrderItem.id)).where(
            OrderItem.seller_id == seller.id, OrderItem.status.in_([ItemStatus.PLACED, ItemStatus.SHIPPED])
        )
    ) or 0
    return SellerStats(
        total_products=total_products,
        active_products=active_products,
        low_stock_products=low_stock,
        total_units_sold=int(units),
        total_revenue=revenue,
        pending_items=pending,
        wallet_balance=seller.wallet_balance,
        pending_returns=_pending_returns(db, seller.id),
    )


def _pending_returns(db: DbSession, seller_id: int) -> int:
    return db.scalar(
        select(func.count(ReturnRequest.id)).where(
            ReturnRequest.seller_id == seller_id, ReturnRequest.status == ReturnStatus.REQUESTED
        )
    ) or 0


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


@router.get("/analytics", response_model=SellerAnalytics)
def seller_analytics(seller: CurrentSeller, db: DbSession, days: int = Query(default=30, ge=7, le=365)) -> SellerAnalytics:
    """Daily sales (IST calendar days), top products and stock alerts for the dashboard charts."""
    today = datetime.now(IST).date()
    first_day = today - timedelta(days=days - 1)
    since = datetime.combine(first_day, time.min, tzinfo=IST).astimezone(timezone.utc)
    rows = db.execute(
        select(OrderItem.order_id, OrderItem.product_id, OrderItem.product_name, OrderItem.quantity, OrderItem.subtotal, Order.created_at)
        .join(Order)
        .where(
            OrderItem.seller_id == seller.id,
            Order.created_at >= since,
            OrderItem.status.not_in([ItemStatus.CANCELLED, ItemStatus.RETURNED]),
        )
    ).all()

    zero = Decimal("0.00")
    daily = {first_day + timedelta(days=d): {"revenue": zero, "units": 0, "orders": set()} for d in range(days)}
    products: dict[tuple[int | None, str], dict] = defaultdict(lambda: {"units": 0, "revenue": zero})
    for order_id, product_id, name, quantity, subtotal, created_at in rows:
        bucket = daily.get(_aware(created_at).astimezone(IST).date())
        if bucket is None:
            continue
        bucket["revenue"] += subtotal
        bucket["units"] += quantity
        bucket["orders"].add(order_id)
        entry = products[(product_id, name)]
        entry["units"] += quantity
        entry["revenue"] += subtotal

    top = sorted(products.items(), key=lambda kv: kv[1]["revenue"], reverse=True)[:5]
    low_stock = db.scalars(
        select(Product)
        .where(Product.seller_id == seller.id, Product.is_active.is_(True), Product.stock <= LOW_STOCK_THRESHOLD)
        .order_by(Product.stock, Product.name)
        .limit(10)
    ).all()
    avg_rating, review_count = db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).join(Product).where(Product.seller_id == seller.id)
    ).one()

    points = [
        DailyPoint(date=day, revenue=b["revenue"], units=b["units"], orders=len(b["orders"])) for day, b in daily.items()
    ]
    return SellerAnalytics(
        days=days,
        revenue=sum((p.revenue for p in points), zero),
        units=sum(p.units for p in points),
        orders=len({oid for b in daily.values() for oid in b["orders"]}),
        daily=points,
        top_products=[
            TopProduct(product_id=pid, name=name, units=v["units"], revenue=v["revenue"]) for (pid, name), v in top
        ],
        low_stock=[LowStockProduct(id=p.id, name=p.name, stock=p.stock) for p in low_stock],
        pending_returns=_pending_returns(db, seller.id),
        average_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
        review_count=review_count,
    )


# ---------- Returns ----------


def _own_return(db: DbSession, seller_id: int, return_id: int) -> ReturnRequest:
    rr = db.get(ReturnRequest, return_id)
    if rr is None or rr.seller_id != seller_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Return request not found")
    if rr.status != ReturnStatus.REQUESTED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This return request has already been resolved")
    return rr


def _resolve(db: DbSession, rr: ReturnRequest, new: ReturnStatus, note: str | None = None) -> None:
    result = db.execute(
        update(ReturnRequest)
        .where(ReturnRequest.id == rr.id, ReturnRequest.status == ReturnStatus.REQUESTED)
        .values(status=new, seller_note=note, resolved_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This return request has already been resolved")


@router.get("/returns", response_model=list[SellerReturnOut])
def my_returns(
    seller: CurrentSeller,
    db: DbSession,
    status_filter: ReturnStatus | None = Query(default=None, alias="status"),
) -> list[SellerReturnOut]:
    stmt = select(ReturnRequest).where(ReturnRequest.seller_id == seller.id)
    if status_filter is not None:
        stmt = stmt.where(ReturnRequest.status == status_filter)
    returns = db.scalars(stmt.order_by(ReturnRequest.created_at.desc(), ReturnRequest.id.desc()).limit(200)).all()
    return [SellerReturnOut.model_validate(r) for r in returns]


@router.post("/returns/{return_id}/approve", response_model=SellerReturnOut)
def approve_return(return_id: int, seller: CurrentSeller, db: DbSession) -> SellerReturnOut:
    """Accept a return: reverse the seller's earnings, restock, and refund the buyer."""
    rr = _own_return(db, seller.id, return_id)
    item = rr.item
    order = item.order
    name = item.product_name
    try:
        _resolve(db, rr, ReturnStatus.APPROVED)
        result = db.execute(
            update(OrderItem)
            .where(OrderItem.id == item.id, OrderItem.status == ItemStatus.DELIVERED)
            .values(status=ItemStatus.RETURNED)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order item was updated by another request")
        set_committed_value(item, "status", ItemStatus.RETURNED)
        if debit_wallet(db, seller.id, item.subtotal, f"Return of '{name}' (order #{order.id})", f"return:{rr.id}") is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Your wallet balance is too low to reverse the earnings of {format_inr(item.subtotal)} for this return. Add money to your wallet and try again.",
            )
        restore_stock(db, item.product_id, item.quantity)

        refund = item.net_amount
        to_wallet = order.payment_method in (PaymentMethod.WALLET, PaymentMethod.COD)
        if to_wallet:
            credit_wallet(db, order.buyer_id, refund, f"Refund for returned '{name}' (order #{order.id})", f"return:{rr.id}")
        increment_refund(db, order, refund)
        recompute_order_status(order)
        add_event(order, "returned", f"Return of '{name}' approved · {format_inr(refund)} refunded", item)
        destination = (
            "to your ShopKart wallet"
            if to_wallet
            else f"to {order.payment_summary}. It usually reflects within 5-7 business days"
        )
        notify(
            db,
            order.buyer_id,
            "Return approved",
            f"Your return of '{name}' (order #{order.id}) was approved. {format_inr(refund)} has been refunded {destination}."[:500],
            NotificationType.ORDER,
            f"/orders/{order.id}",
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(rr)
    return SellerReturnOut.model_validate(rr)


@router.post("/returns/{return_id}/reject", response_model=SellerReturnOut)
def reject_return(return_id: int, payload: ReturnReject, seller: CurrentSeller, db: DbSession) -> SellerReturnOut:
    rr = _own_return(db, seller.id, return_id)
    item = rr.item
    order = item.order
    try:
        _resolve(db, rr, ReturnStatus.REJECTED, payload.note)
        add_event(order, "return_rejected", f"Return of '{item.product_name}' declined: {payload.note}", item)
        notify(
            db,
            order.buyer_id,
            "Return request declined",
            f"Your return of '{item.product_name}' (order #{order.id}) was declined. Seller's note: {payload.note}"[:500],
            NotificationType.ORDER,
            f"/orders/{order.id}",
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(rr)
    return SellerReturnOut.model_validate(rr)
