from pydantic import BaseModel, Field
from typing import List, Literal

class ChatMessage(BaseModel):#one instance in the history of messages
    role: Literal["user", "model"]
    content: str = Field(..., min_length=1)

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: List[ChatMessage] = Field(default_factory=list)

class ChatResponse(BaseModel):
    reply: str