from fastapi import APIRouter, Depends

from .. import chatbot
from ..deps import DbSession, OptionalUser, chat_rate_limit
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/welcome", response_model=ChatResponse)
def welcome(user: OptionalUser) -> ChatResponse:
    """Opening message and quick replies tailored to the visitor (guest, customer or seller)."""
    return chatbot.welcome(user)


@router.post("", response_model=ChatResponse, dependencies=[Depends(chat_rate_limit)])
def chat(payload: ChatRequest, user: OptionalUser, db: DbSession) -> ChatResponse:
    """Ask the shopping assistant a question. Works for guests; answers are personalised when logged in."""
    return chatbot.answer(db, user, payload.message, payload.history)
