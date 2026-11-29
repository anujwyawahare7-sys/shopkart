from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from ..config import settings
from ..deps import DbSession, auth_rate_limit
from ..models import NotificationType, User, UserRole
from ..schemas import LoginRequest, TokenResponse, UserCreate, UserOut
from ..security import create_access_token, hash_password, verify_password
from ..services import credit_wallet, format_inr, notify

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(auth_rate_limit)])


def _token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role.value),
        user=UserOut.model_validate(user),
    )


def _authenticate(db: DbSession, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")
    return user


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, db: DbSession) -> TokenResponse:
    email = payload.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        role=payload.role,
        store_name=payload.store_name,
    )
    db.add(user)
    db.flush()

    if user.role == UserRole.CUSTOMER and settings.initial_wallet_balance > 0:
        credit_wallet(db, user.id, settings.initial_wallet_balance, "Welcome bonus", "signup")
        notify(
            db,
            user.id,
            "Welcome to ShopKart!",
            f"We've added {format_inr(settings.initial_wallet_balance)} to your wallet. Happy shopping!",
            NotificationType.WALLET,
            "/wallet",
        )
    else:
        notify(
            db,
            user.id,
            "Welcome to ShopKart Seller Hub!",
            "Start by adding your first product from the seller dashboard.",
            NotificationType.SYSTEM,
            "/seller/products/new",
        )
    db.commit()
    db.refresh(user)
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    user = _authenticate(db, payload.email, payload.password)
    if payload.role is not None and user.role != payload.role:
        if user.role == UserRole.ADMIN:
            detail = "Admin accounts must sign in from the admin login page."
        else:
            detail = f"This account is registered as a {user.role.value}. Please log in as {user.role.value}."
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
    return _token_response(user)


@router.post("/token", include_in_schema=True, summary="OAuth2 password flow (for Swagger UI)")
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession) -> dict:
    user = _authenticate(db, form.username, form.password)
    return {"access_token": create_access_token(user.id, user.role.value), "token_type": "bearer"}
