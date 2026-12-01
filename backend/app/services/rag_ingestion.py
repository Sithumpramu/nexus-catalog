import os
from typing import List
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.models.product import Product
from app.models.product_document import ProductDocument, DocumentChunk

load_dotenv()


def get_embedding_model() -> GoogleGenerativeAIEmbeddings:
    """Initialize Gemini embedding model configured for 768-dimension pgvector storage."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in environment variables.")

    return GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        google_api_key=api_key,
        output_dimensionality=768,
    )

#two-stage Structure-Aware + Recursive Character chunking
def chunk_markdown_document(markdown_text: str) -> List[dict]:
    """Slice Markdown spec sheets by headings first, then recursively by character size."""
    headers_to_split_on = [
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
    ]
    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on,
        strip_headers=False,
    )
    header_docs = markdown_splitter.split_text(markdown_text)

    recursive_splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=80,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    final_docs = recursive_splitter.split_documents(header_docs)

    structured_chunks = []
    for idx, doc in enumerate(final_docs):
        meta = doc.metadata or {}
        section_header = meta.get("h2") or meta.get("h1") or meta.get("h3")
        structured_chunks.append(
            {
                "chunk_index": idx,
                "section_header": section_header,
                "content": doc.page_content.strip(),
                "metadata": meta,
            }
        )

    return structured_chunks


def upsert_product_document(
    db: Session,
    product: Product,
    title: str,
    markdown_content: str,
) -> ProductDocument:
    """Save or update a product's Markdown spec sheet and regenerate its pgvector chunks."""
    existing_doc = (
        db.query(ProductDocument)
        .filter(ProductDocument.product_id == product.id)
        .first()
    )

    if existing_doc:
        existing_doc.title = title
        existing_doc.markdown_content = markdown_content
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == existing_doc.id
        ).delete()
        doc = existing_doc
    else:
        doc = ProductDocument(
            product_id=product.id,
            title=title,
            markdown_content=markdown_content,
        )
        db.add(doc)

    db.flush()

    chunks = chunk_markdown_document(markdown_content)
    if not chunks:
        db.commit()
        db.refresh(doc)
        return doc

    embedder = get_embedding_model()
    texts_to_embed = [
        f"{product.name} | {c['section_header'] or ''}\n{c['content']}"
        for c in chunks
    ]
    vectors = embedder.embed_documents(texts_to_embed, output_dimensionality=768)

    for chunk_data, vector in zip(chunks, vectors):
        db_chunk = DocumentChunk(
            document_id=doc.id,
            product_id=product.id,
            chunk_index=chunk_data["chunk_index"],
            section_header=chunk_data["section_header"],
            content=chunk_data["content"],
            chunk_metadata={
                **chunk_data["metadata"],
                "product_name": product.name,
            },
            embedding=vector,
        )
        db.add(db_chunk)

    db.commit()
    db.refresh(doc)
    return doc