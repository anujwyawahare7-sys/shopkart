from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select, update

from ..deps import CurrentCustomer, DbSession
from ..models import Address
from ..schemas import AddressIn, AddressOut, MessageResponse

router = APIRouter(prefix="/addresses", tags=["addresses"])

MAX_ADDRESSES = 10


def _own_address(db: DbSession, user_id: int, address_id: int) -> Address:
    address = db.get(Address, address_id)
    if address is None or address.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    return address


def _make_default(db: DbSession, user_id: int, address: Address) -> None:
    db.execute(
        update(Address)
        .where(Address.user_id == user_id, Address.id != address.id)
        .values(is_default=False)
        .execution_options(synchronize_session=False)
    )
    address.is_default = True


def _list(db: DbSession, user_id: int) -> list[AddressOut]:
    addresses = db.scalars(
        select(Address).where(Address.user_id == user_id).order_by(Address.is_default.desc(), Address.id.desc())
    ).all()
    return [AddressOut.model_validate(a) for a in addresses]


@router.get("", response_model=list[AddressOut])
def list_addresses(user: CurrentCustomer, db: DbSession) -> list[AddressOut]:
    return _list(db, user.id)


@router.post("", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def create_address(payload: AddressIn, user: CurrentCustomer, db: DbSession) -> AddressOut:
    count = db.scalar(select(func.count(Address.id)).where(Address.user_id == user.id)) or 0
    if count >= MAX_ADDRESSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You can save up to {MAX_ADDRESSES} addresses. Delete one to add another.",
        )
    address = Address(user_id=user.id, **payload.model_dump(exclude={"is_default"}))
    db.add(address)
    db.flush()
    if payload.is_default or count == 0:
        _make_default(db, user.id, address)
    db.commit()
    db.refresh(address)
    return AddressOut.model_validate(address)


@router.put("/{address_id}", response_model=AddressOut)
def update_address(address_id: int, payload: AddressIn, user: CurrentCustomer, db: DbSession) -> AddressOut:
    address = _own_address(db, user.id, address_id)
    for key, value in payload.model_dump(exclude={"is_default"}).items():
        setattr(address, key, value)
    if payload.is_default:
        _make_default(db, user.id, address)
    db.commit()
    db.refresh(address)
    return AddressOut.model_validate(address)


@router.post("/{address_id}/default", response_model=list[AddressOut])
def set_default(address_id: int, user: CurrentCustomer, db: DbSession) -> list[AddressOut]:
    _make_default(db, user.id, _own_address(db, user.id, address_id))
    db.commit()
    return _list(db, user.id)


@router.delete("/{address_id}", response_model=MessageResponse)
def delete_address(address_id: int, user: CurrentCustomer, db: DbSession) -> MessageResponse:
    address = _own_address(db, user.id, address_id)
    was_default = address.is_default
    db.delete(address)
    db.flush()
    if was_default:
        newest = db.scalar(select(Address).where(Address.user_id == user.id).order_by(Address.id.desc()).limit(1))
        if newest is not None:
            newest.is_default = True
    db.commit()
    return MessageResponse(message="Address deleted")
