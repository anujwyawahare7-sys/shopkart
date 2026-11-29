from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from ..config import settings
from ..deps import CurrentCustomer, CurrentUser, DbSession
from ..models import NotificationType, WalletTransaction
from ..payments import PaymentDeclined, charge
from ..schemas import TopUpRequest, WalletOut, WalletTransactionOut
from ..services import credit_wallet, format_inr, notify

router = APIRouter(prefix="/wallet", tags=["wallet"])


def _wallet(db: DbSession, user_id: int, balance, limit: int) -> WalletOut:
    txns = db.scalars(
        select(WalletTransaction)
        .where(WalletTransaction.user_id == user_id)
        .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id.desc())
        .limit(limit)
    ).all()
    return WalletOut(balance=balance, transactions=[WalletTransactionOut.model_validate(t) for t in txns])


@router.get("", response_model=WalletOut)
def get_wallet(user: CurrentUser, db: DbSession, limit: int = Query(default=50, ge=1, le=200)) -> WalletOut:
    return _wallet(db, user.id, user.wallet_balance, limit)


@router.post("/topup", response_model=WalletOut)
def top_up(payload: TopUpRequest, user: CurrentCustomer, db: DbSession) -> WalletOut:
    """Adds money through the simulated payment gateway."""
    if payload.amount > settings.max_topup_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum top-up per transaction is {format_inr(settings.max_topup_amount)}",
        )
    try:
        result = charge(payload.payment, payload.amount)
    except PaymentDeclined as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from None
    credit_wallet(db, user.id, payload.amount, f"Added money via {result.summary}", result.reference)
    notify(
        db,
        user.id,
        "Money added to wallet",
        f"{format_inr(payload.amount)} added via {result.summary}.",
        NotificationType.WALLET,
        "/wallet",
    )
    db.commit()
    db.refresh(user)
    return _wallet(db, user.id, user.wallet_balance, 50)
