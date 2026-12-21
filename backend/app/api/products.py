import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.models.product import Product
from app.models.product_document import ProductDocument
from app.models.user import User
from app.schemas.product import ProductCreate, ProductResponse
from app.schemas.product_document import (
    ProductDocumentResponse,
    ProductDocumentUpsert,
)
from app.services.rag_ingestion import upsert_product_document
from sqlalchemy.exc import SQLAlchemyError
from app.api.deps import require_admin

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/products", tags=["Products"])


@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    product_in: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    db_product = Product(
        name=product_in.name,
        price=product_in.price,
        quantity=product_in.quantity,
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@router.get("/", response_model=List[ProductResponse])
def get_products(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    try:
        products = db.query(Product).offset(skip).limit(limit).all()
        return products
    except SQLAlchemyError as exc:
        # Log the internal exc here in production logs
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database service unavailable. Please try again later."
        )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )
    return product


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    product_in: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )

    product.name = product_in.name
    product.price = product_in.price
    product.quantity = product_in.quantity

    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found",
        )

    db.delete(product)
    db.commit()
    return None


@router.get(
    "/{product_id}/document",
    response_model=ProductDocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_product_document(product_id: int, db: Session = Depends(get_db)):
    """Fetch the full Markdown specification sheet for the modal viewer or admin editor."""
    doc = (
        db.query(ProductDocument)
        .filter(ProductDocument.product_id == product_id)
        .first()
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No specification document found for this product.",
        )

    return ProductDocumentResponse(
        id=doc.id,
        product_id=doc.product_id,
        title=doc.title,
        markdown_content=doc.markdown_content,
        chunk_count=len(doc.chunks),
        updated_at=getattr(doc, "updated_at", None),
    )


@router.post(
    "/{product_id}/document",
    response_model=ProductDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_document(
    product_id: int,
    payload: ProductDocumentUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create initial specification sheet, slice chunks, and generate pgvector embeddings."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    existing = (
        db.query(ProductDocument)
        .filter(ProductDocument.product_id == product_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Specification document already exists. Use PUT to update it.",
        )

    title = (
        payload.title.strip()
        if payload.title and payload.title.strip()
        else f"{product.name}: Technical Specification"
    )
    try:
        doc = upsert_product_document(
            db=db,
            product=product,
            title=title,
            markdown_content=payload.markdown_content,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Spec sheet ingestion failed for product %s", product_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to ingest and embed the specification document. Please try again.",
        ) from exc

    return ProductDocumentResponse(
        id=doc.id,
        product_id=doc.product_id,
        title=doc.title,
        markdown_content=doc.markdown_content,
        chunk_count=len(doc.chunks),
        updated_at=getattr(doc, "updated_at", None),
    )


@router.put(
    "/{product_id}/document",
    response_model=ProductDocumentResponse,
    status_code=status.HTTP_200_OK,
)
def update_product_document(
    product_id: int,
    payload: ProductDocumentUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update specification sheet, replace old chunks, and regenerate pgvector embeddings."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    existing = (
        db.query(ProductDocument)
        .filter(ProductDocument.product_id == product_id)
        .first()
    )
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existing specification document found. Use POST to create one first.",
        )

    title = (
        payload.title.strip()
        if payload.title and payload.title.strip()
        else existing.title
    )
    try:
        doc = upsert_product_document(
            db=db,
            product=product,
            title=title,
            markdown_content=payload.markdown_content,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Spec sheet update failed for product %s", product_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to update and re-embed the specification document. Please try again.",
        ) from exc

    return ProductDocumentResponse(
        id=doc.id,
        product_id=doc.product_id,
        title=doc.title,
        markdown_content=doc.markdown_content,
        chunk_count=len(doc.chunks),
        updated_at=getattr(doc, "updated_at", None),
    )