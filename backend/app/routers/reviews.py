import math

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..deps import CurrentCustomer, DbSession
from ..models import ItemStatus, NotificationType, Order, OrderItem, Product, Review
from ..schemas import MessageResponse, ReviewEligibility, ReviewIn, ReviewOut, ReviewPage
from ..services import notify, refresh_product_rating

router = APIRouter(prefix="/products/{product_id}/reviews", tags=["reviews"])


def _visible_product(db: DbSession, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or not product.is_active or product.is_blocked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


def _has_received(db: DbSession, user_id: int, product_id: int) -> bool:
    """Only verified buyers (item delivered, even if later returned) may review."""
    return (
        db.scalar(
            select(OrderItem.id)
            .join(Order)
            .where(
                Order.buyer_id == user_id,
                OrderItem.product_id == product_id,
                OrderItem.status.in_([ItemStatus.DELIVERED, ItemStatus.RETURNED]),
            )
            .limit(1)
        )
        is not None
    )


def _my_review(db: DbSession, user_id: int, product_id: int) -> Review | None:
    return db.scalar(select(Review).where(Review.product_id == product_id, Review.user_id == user_id))


@router.get("", response_model=ReviewPage)
def list_reviews(
    product_id: int,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
) -> ReviewPage:
    _visible_product(db, product_id)
    distribution = {star: 0 for star in range(5, 0, -1)}
    for rating, count in db.execute(
        select(Review.rating, func.count(Review.id)).where(Review.product_id == product_id).group_by(Review.rating)
    ).all():
        distribution[rating] = count
    total = sum(distribution.values())
    average = sum(star * n for star, n in distribution.items()) / total if total else 0.0
    reviews = db.scalars(
        select(Review)
        .where(Review.product_id == product_id)
        .order_by(Review.updated_at.desc(), Review.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ReviewPage(
        items=[ReviewOut.model_validate(r) for r in reviews],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / page_size)),
        average=round(average, 2),
        count=total,
        distribution=distribution,
    )


@router.get("/me", response_model=ReviewEligibility)
def my_review(product_id: int, user: CurrentCustomer, db: DbSession) -> ReviewEligibility:
    _visible_product(db, product_id)
    review = _my_review(db, user.id, product_id)
    return ReviewEligibility(
        can_review=_has_received(db, user.id, product_id),
        review=ReviewOut.model_validate(review) if review else None,
    )


@router.put("/me", response_model=ReviewOut)
def save_review(product_id: int, payload: ReviewIn, user: CurrentCustomer, db: DbSession) -> ReviewOut:
    product = _visible_product(db, product_id)
    if not _has_received(db, user.id, product_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can review this product once it has been delivered to you",
        )
    review = _my_review(db, user.id, product_id)
    is_new = review is None
    if is_new:
        review = Review(product_id=product_id, user_id=user.id)
        db.add(review)
    review.rating = payload.rating
    review.title = payload.title
    review.comment = payload.comment or ""
    try:
        refresh_product_rating(db, product_id)
        if is_new:
            notify(
                db,
                product.seller_id,
                "New product review",
                f"{user.full_name} rated '{product.name}' {payload.rating}/5."[:500],
                NotificationType.PRODUCT,
                f"/products/{product_id}",
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already reviewed this product") from None
    db.refresh(review)
    return ReviewOut.model_validate(review)


@router.delete("/me", response_model=MessageResponse)
def delete_review(product_id: int, user: CurrentCustomer, db: DbSession) -> MessageResponse:
    review = _my_review(db, user.id, product_id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="You have not reviewed this product")
    db.delete(review)
    refresh_product_rating(db, product_id)
    db.commit()
    return MessageResponse(message="Review deleted")
