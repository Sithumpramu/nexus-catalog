import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_chat_limits
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_agent import ask_product_assistant

router = APIRouter(prefix="/chat", tags=["Chat"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def chat_with_gemini(payload: ChatRequest, request: Request, db: Session = Depends(get_db)):
    # Runs after the body is validated and before any Gemini call
    enforce_chat_limits(request)

    try:
        history_dicts = [msg.model_dump() for msg in payload.history]
        result = ask_product_assistant(
            db=db,
            message=payload.message,
            history=history_dicts,
            product_id=payload.product_id,
        )
        return ChatResponse(**result)

    # Log the detail on the server; visitors only get a general message
    except ValueError as exc:
        logger.exception("Chat is misconfigured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The assistant is not available right now.",
        ) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate a chat response. Please try again.",
        ) from exc