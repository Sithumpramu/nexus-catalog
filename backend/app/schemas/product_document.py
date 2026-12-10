from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ProductDocumentUpsert(BaseModel):
    title: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Optional custom title; defaults to '<Product Name>: Technical Specification'.",
    )
    markdown_content: str = Field(
        ...,
        min_length=10,
        max_length=25000,
        description="Full Markdown specification sheet for the product.",
    )

    @field_validator("markdown_content")
    @classmethod
    def validate_markdown_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("Specification content must contain at least 10 characters.")
        return cleaned

#output schema for product document which is returned to the frontend after GET, POST, or PUT requests
class ProductDocumentResponse(BaseModel):
    id: int
    product_id: int
    title: str
    markdown_content: str
    chunk_count: int
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
