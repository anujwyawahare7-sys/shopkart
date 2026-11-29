from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from ..config import settings
from ..deps import CurrentCustomer, DbSession
from ..models import (
    CartItem,
    ItemStatus,
    NotificationType,
    Order,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    ReturnRequest,
    ReturnStatus,
)
from ..payments import METHOD_LABELS, PaymentDeclined, charge, new_reference
from ..schemas import CheckoutRequest, OrderOut, ReturnRequestCreate
from ..services import (
    add_event,
    allocate_discount,
    cancel_order_items,
    debit_wallet,
    format_inr,
    notify,
    quote_coupon,
    redeem_coupon,
    refund_note,
    reserve_stock,
)

router = APIRouter(prefix="/orders", tags=["orders"])


def _get_own_order(db: DbSession, user_id: int, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.buyer_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.post("/checkout", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def checkout(payload: CheckoutRequest, user: CurrentCustomer, db: DbSession) -> OrderOut:
    cart_items = db.scalars(select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.id)).all()
    if not cart_items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your cart is empty")

    # Snapshot data before any write so error messages survive a rollback.
    lines = [
        {
            "product_id": ci.product.id,
            "name": ci.product.name,
            "image_url": ci.product.image_url,
            "seller_id": ci.product.seller_id,
            "price": ci.product.price,
            "quantity": ci.quantity,
            "available": ci.product.is_active and not ci.product.is_blocked,
        }
        for ci in cart_items
    ]
    for line in lines:
        if not line["available"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"'{line['name']}' is no longer available. Please remove it from your cart.",
            )

    subtotal = sum((line["price"] * line["quantity"] for line in lines), start=Decimal("0"))
    coupon, discount = None, Decimal("0.00")
    if payload.coupon_code:
        coupon, discount = quote_coupon(db, payload.coupon_code, user.id, subtotal)
    total = subtotal - discount
    method = PaymentMethod(payload.payment.method)
    if method == PaymentMethod.COD and total > settings.cod_max_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cash on Delivery is available for orders up to {format_inr(settings.cod_max_amount)}. Please choose another payment method.",
        )
    user_id = user.id
    coupon_code = coupon.code if coupon else None
    shares = allocate_discount([line["price"] * line["quantity"] for line in lines], discount)

    try:
        for line in lines:
            if not reserve_stock(db, line["product_id"], line["quantity"]):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Not enough stock for '{line['name']}'. Please update your cart.",
                )
        if coupon is not None:
            redeem_coupon(db, coupon)

        order = Order(
            buyer_id=user_id,
            status=OrderStatus.PLACED,
            total_amount=total,
            discount_amount=discount,
            coupon_code=coupon_code,
            refunded_amount=Decimal("0.00"),
            shipping_name=payload.shipping_name,
            shipping_phone=payload.shipping_phone,
            shipping_address=payload.shipping_address,
            payment_method=method,
            payment_status=PaymentStatus.PENDING if method == PaymentMethod.COD else PaymentStatus.PAID,
        )
        for line, share in zip(lines, shares):
            order.items.append(
                OrderItem(
                    product_id=line["product_id"],
                    seller_id=line["seller_id"],
                    product_name=line["name"],
                    product_image_url=line["image_url"],
                    unit_price=line["price"],
                    quantity=line["quantity"],
                    subtotal=line["price"] * line["quantity"],
                    discount=share,
                    status=ItemStatus.PLACED,
                )
            )
        db.add(order)
        db.flush()

        if method == PaymentMethod.WALLET:
            if debit_wallet(db, user_id, total, f"Payment for order #{order.id}", f"order:{order.id}") is None:
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail=f"Insufficient wallet balance. Order total is {format_inr(total)}. Please add money or choose another payment method.",
                )
            order.payment_summary = METHOD_LABELS["wallet"]
            order.payment_reference = new_reference()
        elif method == PaymentMethod.COD:
            order.payment_summary = METHOD_LABELS["cod"]
        else:
            try:
                result = charge(payload.payment, total)
            except PaymentDeclined as exc:
                raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from None
            order.payment_summary = result.summary
            order.payment_reference = result.reference

        db.execute(delete(CartItem).where(CartItem.user_id == user_id))

        saved = f" · Saved {format_inr(discount)} with {coupon_code}" if coupon_code else ""
        add_event(order, "placed", f"Order placed · {order.payment_summary}{saved}")
        pay_text = (
            f"Please keep {format_inr(total)} ready to pay in cash at delivery."
            if method == PaymentMethod.COD
            else f"Paid {format_inr(total)} via {order.payment_summary}."
        ) + saved
        notify(
            db,
            user_id,
            "Order placed successfully",
            f"Your order #{order.id} has been placed. {pay_text}",
            NotificationType.ORDER,
            f"/orders/{order.id}",
        )
        per_seller: dict[int, list[str]] = defaultdict(list)
        for line in lines:
            per_seller[line["seller_id"]].append(f"{line['quantity']} x {line['name']}")
        cod_tag = " (Cash on Delivery)" if method == PaymentMethod.COD else ""
        for seller_id, names in per_seller.items():
            notify(
                db,
                seller_id,
                "New order received",
                f"Order #{order.id}{cod_tag}: {', '.join(names)}"[:500],
                NotificationType.ORDER,
                "/seller/orders",
            )
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return OrderOut.model_validate(order)


@router.get("", response_model=list[OrderOut])
def my_orders(
    user: CurrentCustomer,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[OrderOut]:
    orders = db.scalars(
        select(Order)
        .where(Order.buyer_id == user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return [OrderOut.model_validate(o) for o in orders]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, user: CurrentCustomer, db: DbSession) -> OrderOut:
    return OrderOut.model_validate(_get_own_order(db, user.id, order_id))


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, user: CurrentCustomer, db: DbSession) -> OrderOut:
    order = _get_own_order(db, user.id, order_id)
    if order.status != OrderStatus.PLACED or any(
        i.status not in (ItemStatus.PLACED, ItemStatus.CANCELLED) for i in order.items
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This order can no longer be cancelled because it has already been shipped",
        )

    try:
        to_cancel = [i for i in order.items if i.status == ItemStatus.PLACED]
        sellers = {i.seller_id for i in to_cancel}
        amount = cancel_order_items(db, order, to_cancel, "by you")
        notify(
            db,
            user.id,
            "Order cancelled",
            f"Order #{order.id} was cancelled. {refund_note(order, amount)}",
            NotificationType.ORDER,
            f"/orders/{order.id}",
        )
        for seller_id in sellers:
            notify(db, seller_id, "Order cancelled", f"Order #{order.id} was cancelled by the customer.", NotificationType.ORDER, "/seller/orders")
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return OrderOut.model_validate(order)


@router.post("/{order_id}/items/{item_id}/return", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def request_return(order_id: int, item_id: int, payload: ReturnRequestCreate, user: CurrentCustomer, db: DbSession) -> OrderOut:
    order = _get_own_order(db, user.id, order_id)
    item = next((i for i in order.items if i.id == item_id), None)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found in this order")
    if item.return_request is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A return has already been requested for this item")
    if item.status != ItemStatus.DELIVERED:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only delivered items can be returned")
    ends = item.return_window_ends
    if ends is None or datetime.now(timezone.utc) > ends:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The return window for this item has closed")

    try:
        db.add(
            ReturnRequest(
                order_item_id=item.id,
                order_id=order.id,
                buyer_id=user.id,
                seller_id=item.seller_id,
                reason=payload.reason,
                comment=payload.comment or "",
                status=ReturnStatus.REQUESTED,
                refund_amount=item.net_amount,
            )
        )
        add_event(order, "return_requested", f"Return requested for '{item.product_name}'", item)
        notify(
            db,
            item.seller_id,
            "Return requested",
            f"The buyer of order #{order.id} wants to return '{item.product_name}'."[:500],
            NotificationType.ORDER,
            "/seller/returns",
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A return has already been requested for this item") from None
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    db.refresh(item)
    return OrderOut.model_validate(order)
