from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    Computed,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import VECTOR

from app.db.session import base


class ProductDocument(base):
    __tablename__ = "product_documents"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"), # delete the document if the product is deleted
        unique=True,
        nullable=False,
        index=True,
    )
    title = Column(String(255), nullable=False)
    markdown_content = Column(Text, nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    product = relationship("Product", back_populates="document")
    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentChunk.chunk_index",
    )


class DocumentChunk(base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(
        Integer,
        ForeignKey("product_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id = Column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index = Column(Integer, nullable=False)
    section_header = Column(String(255), nullable=True)
    content = Column(Text, nullable=False)
    chunk_metadata = Column(JSONB, default=dict, nullable=False)

    # 768-dimension embedding vector stored via pgvector
    embedding = Column(VECTOR(768), nullable=False)

    # Auto-computed PostgreSQL full-text search vector for Hybrid Search
    search_vector = Column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(section_header, '') || ' ' || content)",
            persisted=True,
        ),
    )

    document = relationship("ProductDocument", back_populates="chunks")

    __table_args__ = (
        Index("ix_document_chunks_search_vector", "search_vector", postgresql_using="gin"),
        Index(
            "ix_document_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )