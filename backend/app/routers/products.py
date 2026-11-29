import math
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from ..deps import DbSession
from ..models import Category, Product
from ..schemas import ProductOut, ProductPage
from ..services import escape_like

router = APIRouter(prefix="/products", tags=["products"])

SORTS = {
    "newest": (Product.created_at.desc(), Product.id.desc()),
    "price_asc": (Product.price.asc(), Product.id.asc()),
    "price_desc": (Product.price.desc(), Product.id.desc()),
    "name": (func.lower(Product.name).asc(), Product.id.asc()),
    "rating": (Product.rating_avg.desc(), Product.rating_count.desc(), Product.id.desc()),
}


@router.get("/categories", response_model=list[str])
def list_categories() -> list[str]:
    return [c.value for c in Category]


@router.get("", response_model=ProductPage)
def list_products(
    db: DbSession,
    q: str | None = Query(default=None, max_length=100),
    category: Category | None = None,
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    in_stock: bool = False,
    seller_id: int | None = None,
    sort: Literal["newest", "price_asc", "price_desc", "name", "rating"] = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
) -> ProductPage:
    filters = [Product.is_active.is_(True), Product.is_blocked.is_(False)]
    if q and q.strip():
        like = f"%{escape_like(q.strip())}%"
        filters.append(or_(Product.name.ilike(like, escape="\\"), Product.description.ilike(like, escape="\\")))
    if category:
        filters.append(Product.category == category.value)
    if min_price is not None:
        filters.append(Product.price >= min_price)
    if max_price is not None:
        filters.append(Product.price <= max_price)
    if in_stock:
        filters.append(Product.stock > 0)
    if seller_id is not None:
        filters.append(Product.seller_id == seller_id)

    total = db.scalar(select(func.count(Product.id)).where(*filters)) or 0
    items = db.scalars(
        select(Product).where(*filters).order_by(*SORTS[sort]).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return ProductPage(
        items=[ProductOut.model_validate(p) for p in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DbSession) -> ProductOut:
    product = db.get(Product, product_id)
    if product is None or not product.is_active or product.is_blocked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return ProductOut.model_validate(product)
