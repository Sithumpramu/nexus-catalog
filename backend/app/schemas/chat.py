from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):  # one instance in the history of messages
    role: Literal["user", "model"]
    content: str = Field(..., min_length=1, max_length=8000)


class SourceCitation(BaseModel):
    product_id: int
    product_name: str
    section_header: Optional[str] = None
    hybrid_score: float


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    history: List[ChatMessage] = Field(default_factory=list, max_length=20)
    product_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("message")
    @classmethod
    def strip_and_validate_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty or whitespace only.")
        return cleaned


class ChatResponse(BaseModel):
    reply: str
    sources: List[SourceCitation] = Field(default_factory=list)