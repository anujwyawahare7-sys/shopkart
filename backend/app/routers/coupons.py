from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from ..deps import CurrentCustomer, DbSession
from ..models import CartItem, Coupon
from ..schemas import CouponApply, CouponOut, CouponQuote
from ..services import coupon_is_live, quote_coupon

router = APIRouter(prefix="/coupons", tags=["coupons"])


@router.get("", response_model=list[CouponOut])
def available_coupons(db: DbSession) -> list[CouponOut]:
    coupons = db.scalars(select(Coupon).where(Coupon.is_active.is_(True)).order_by(Coupon.min_order_amount, Coupon.id)).all()
    return [CouponOut.model_validate(c) for c in coupons if coupon_is_live(c)]


@router.post("/apply", response_model=CouponQuote)
def apply_coupon(payload: CouponApply, user: CurrentCustomer, db: DbSession) -> CouponQuote:
    """Preview the discount a coupon gives on the current cart. Nothing is reserved until checkout."""
    cart = db.scalars(select(CartItem).where(CartItem.user_id == user.id)).all()
    subtotal = sum(
        (ci.subtotal for ci in cart if ci.product.is_active and not ci.product.is_blocked),
        start=Decimal("0"),
    )
    if subtotal <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your cart is empty")
    coupon, discount = quote_coupon(db, payload.code, user.id, subtotal)
    return CouponQuote(
        code=coupon.code,
        description=coupon.description,
        subtotal=subtotal,
        discount=discount,
        total=subtotal - discount,
    )
