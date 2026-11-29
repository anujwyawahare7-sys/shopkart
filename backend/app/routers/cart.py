from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

from ..deps import CurrentCustomer, DbSession
from ..models import CartItem, Product, User
from ..schemas import CartItemAdd, CartItemOut, CartItemUpdate, CartOut

router = APIRouter(prefix="/cart", tags=["cart"])

MAX_QTY_PER_ITEM = 100


def build_cart(db: DbSession, user: User) -> CartOut:
    items = db.scalars(
        select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.created_at, CartItem.id)
    ).all()
    out = [CartItemOut.model_validate(i) for i in items]
    return CartOut(
        items=out,
        total=sum((i.subtotal for i in items if i.product.is_active and not i.product.is_blocked), start=0),
        item_count=sum(i.quantity for i in items),
    )


def _get_item(db: DbSession, user: User, item_id: int) -> CartItem:
    item = db.get(CartItem, item_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    return item


def _check_stock(product: Product, quantity: int) -> None:
    if not product.is_active or product.is_blocked:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Product is no longer available")
    if quantity > product.stock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {product.stock} unit(s) of '{product.name}' available",
        )


@router.get("", response_model=CartOut)
def get_cart(user: CurrentCustomer, db: DbSession) -> CartOut:
    return build_cart(db, user)


@router.post("/items", response_model=CartOut, status_code=status.HTTP_201_CREATED)
def add_to_cart(payload: CartItemAdd, user: CurrentCustomer, db: DbSession) -> CartOut:
    product = db.get(Product, payload.product_id)
    if product is None or not product.is_active or product.is_blocked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    item = db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product.id))
    new_qty = payload.quantity + (item.quantity if item else 0)
    if new_qty > MAX_QTY_PER_ITEM:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Maximum {MAX_QTY_PER_ITEM} units per item")
    _check_stock(product, new_qty)

    if item:
        item.quantity = new_qty
    else:
        db.add(CartItem(user_id=user.id, product_id=product.id, quantity=new_qty))
    db.commit()
    return build_cart(db, user)


@router.patch("/items/{item_id}", response_model=CartOut)
def update_cart_item(item_id: int, payload: CartItemUpdate, user: CurrentCustomer, db: DbSession) -> CartOut:
    item = _get_item(db, user, item_id)
    _check_stock(item.product, payload.quantity)
    item.quantity = payload.quantity
    db.commit()
    return build_cart(db, user)


@router.delete("/items/{item_id}", response_model=CartOut)
def remove_cart_item(item_id: int, user: CurrentCustomer, db: DbSession) -> CartOut:
    item = _get_item(db, user, item_id)
    db.delete(item)
    db.commit()
    return build_cart(db, user)


@router.delete("", response_model=CartOut)
def clear_cart(user: CurrentCustomer, db: DbSession) -> CartOut:
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return build_cart(db, user)
