from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from ..deps import CurrentCustomer, DbSession
from ..models import Product, WishlistItem
from ..schemas import MessageResponse, WishlistAdd, WishlistItemOut

router = APIRouter(prefix="/wishlist", tags=["wishlist"])

MAX_WISHLIST_ITEMS = 200
_visible = (Product.is_active.is_(True), Product.is_blocked.is_(False))


@router.get("", response_model=list[WishlistItemOut])
def my_wishlist(user: CurrentCustomer, db: DbSession) -> list[WishlistItemOut]:
    items = db.scalars(
        select(WishlistItem)
        .join(Product)
        .where(WishlistItem.user_id == user.id, *_visible)
        .order_by(WishlistItem.created_at.desc(), WishlistItem.id.desc())
    ).all()
    return [WishlistItemOut.model_validate(i) for i in items]


@router.get("/ids", response_model=list[int])
def wishlist_ids(user: CurrentCustomer, db: DbSession) -> list[int]:
    return list(db.scalars(select(WishlistItem.product_id).where(WishlistItem.user_id == user.id)).all())


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def add_to_wishlist(payload: WishlistAdd, user: CurrentCustomer, db: DbSession) -> MessageResponse:
    product = db.get(Product, payload.product_id)
    if product is None or not product.is_active or product.is_blocked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    exists = db.scalar(
        select(WishlistItem.id).where(WishlistItem.user_id == user.id, WishlistItem.product_id == product.id)
    )
    if exists is None:
        count = db.scalar(select(func.count(WishlistItem.id)).where(WishlistItem.user_id == user.id)) or 0
        if count >= MAX_WISHLIST_ITEMS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Your wishlist can hold up to {MAX_WISHLIST_ITEMS} items",
            )
        db.add(WishlistItem(user_id=user.id, product_id=product.id))
        try:
            db.commit()
        except IntegrityError:  # added concurrently - already in the wishlist
            db.rollback()
    return MessageResponse(message="Added to wishlist")


@router.delete("/{product_id}", response_model=MessageResponse)
def remove_from_wishlist(product_id: int, user: CurrentCustomer, db: DbSession) -> MessageResponse:
    db.execute(delete(WishlistItem).where(WishlistItem.user_id == user.id, WishlistItem.product_id == product_id))
    db.commit()
    return MessageResponse(message="Removed from wishlist")
