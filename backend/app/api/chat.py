from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_agent import ask_product_assistant

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def chat_with_gemini(payload: ChatRequest, db: Session = Depends(get_db)):
    try:
        history_dicts = [msg.model_dump() for msg in payload.history]
        result = ask_product_assistant(
            db=db,
            message=payload.message,
            history=history_dicts,
            product_id=payload.product_id,
        )
        return ChatResponse(**result)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate chat response: {exc}",
        ) from exc