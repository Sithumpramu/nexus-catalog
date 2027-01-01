from typing import List, Optional
from langsmith import traceable
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.rag_ingestion import get_embedding_model


# Records the query and the chunks found, when tracing is on. The database session is left out.
@traceable(
    name="hybrid_search",
    run_type="retriever",
    process_inputs=lambda inputs: {k: v for k, v in inputs.items() if k != "db"},
)
def hybrid_search_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
    product_id: Optional[int] = None,
    vector_weight: float = 0.7,
    keyword_weight: float = 0.3,
) -> List[dict]:
    """
    Perform hybrid retrieval combining vector search (pgvector) cosine similarity and PostgreSQL
    full-text search(key word search) (tsvector) with weighted score fusion.
    """ 
    embedder = get_embedding_model()
    query_vector = embedder.embed_query(query, output_dimensionality=768)

    # Convert Python float list to pgvector string literal format: '[0.123,-0.456,...]'
    vector_str = "[" + ",".join(f"{x:.8f}" for x in query_vector) + "]"

    product_filter_sql = "AND dc.product_id = :product_id" if product_id is not None else ""

    sql = text(f"""
        WITH scored_chunks AS (
            SELECT
                dc.id AS chunk_id,
                dc.document_id,
                dc.product_id,
                p.name AS product_name,
                p.price AS product_price,
                dc.section_header,
                dc.content,
                (1 - (dc.embedding <=> CAST(:query_vector AS vector))) AS vector_score,
                COALESCE(
                    ts_rank(dc.search_vector, plainto_tsquery('english', :query_text)),
                    0.0
                ) AS raw_keyword_score
            FROM document_chunks dc
            JOIN products p ON p.id = dc.product_id
            WHERE 1 = 1
            {product_filter_sql}
        ),
        normalized AS (
            SELECT
                *,
                CASE
                    WHEN MAX(raw_keyword_score) OVER () > 0
                    THEN raw_keyword_score / MAX(raw_keyword_score) OVER ()
                    ELSE 0.0
                END AS keyword_score
            FROM scored_chunks
        )
        SELECT
            chunk_id,
            document_id,
            product_id,
            product_name,
            product_price,
            section_header,
            content,
            ROUND(CAST(vector_score AS numeric), 4) AS vector_score,
            ROUND(CAST(keyword_score AS numeric), 4) AS keyword_score,
            ROUND(CAST((CAST(:vector_weight AS float8) * vector_score + CAST(:keyword_weight AS float8) * keyword_score) AS numeric), 4) AS hybrid_score
        FROM normalized
        ORDER BY hybrid_score DESC
        LIMIT :top_k
    """)

    params = {
        "query_vector": vector_str,
        "query_text": query,
        "top_k": top_k,
        "vector_weight": vector_weight,
        "keyword_weight": keyword_weight,
    }
    if product_id is not None:
        params["product_id"] = product_id

    rows = db.execute(sql, params).mappings().all()
    return [dict(row) for row in rows]