import os
from typing import List, Optional, TypedDict
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph

from app.services.rag_retrieval import hybrid_search_chunks

load_dotenv()


class RAGState(TypedDict):
    message: str
    history: List[dict]
    product_id: Optional[int]
    retrieved_chunks: List[dict]
    reply: str


def extract_text_content(content) -> str:
    """Normalize LangChain AIMessage.content (str or list of content blocks) into plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type", "text") == "text" and "text" in block:
                parts.append(str(block["text"]))
        return "\n".join(parts).strip()
    return str(content)


def build_rag_graph(db: Session):
    """Build and compile a 2-node LangGraph workflow for grounded product Q&A."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in environment variables.")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
        temperature=0.2,
    )

    def retrieve_node(state: RAGState) -> dict:#grabe top 5chunks from rag_retrieval.py
        chunks = hybrid_search_chunks(
            db=db,
            query=state["message"],
            top_k=5,
            product_id=state.get("product_id"),
        )
        return {"retrieved_chunks": chunks}

    def generate_node(state: RAGState) -> dict:#Pastes those 5 chunks + the last 6 chat messages + the user's question into a prompt, sends it to gemini-2.5-flash
        chunks = state.get("retrieved_chunks", [])
        if not chunks:
            return {
                "reply": "I could not find any matching product specifications in the catalog for that question."
            }

        context_blocks = []
        for idx, c in enumerate(chunks, start=1):
            header = c.get("section_header") or "General"
            context_blocks.append(
                f"[Source {idx}: {c['product_name']} (${c['product_price']}) | Section: {header}]\n{c['content']}"
            )
        context_text = "\n\n---\n\n".join(context_blocks)

        system_prompt = (
            "You are the Nexus Catalog AI Product Specialist. Answer the user's question accurately "
            "using ONLY the provided product specification context below. "
            "Include exact numbers, specs, and product names when relevant. "
            "If the context does not contain the answer, state clearly that the specification sheet does not mention it. "
            "Do not invent features or prices."
        )

        messages = [SystemMessage(content=system_prompt)]

        # Include up to the last 6 conversation turns for multi-turn follow-ups
        recent_history = state.get("history", [])[-6:]
        for turn in recent_history:
            if turn.get("role") == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn.get("role") == "model":
                messages.append(AIMessage(content=turn["content"]))

        user_prompt = (
            f"Product Specification Context:\n\n{context_text}\n\n"
            f"User Question: {state['message']}"
        )
        messages.append(HumanMessage(content=user_prompt))

        response = llm.invoke(messages)
        return {"reply": extract_text_content(response.content)}

    workflow = StateGraph(RAGState)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("generate", generate_node)

    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()


def ask_product_assistant(
    db: Session,
    message: str,
    history: Optional[List[dict]] = None,
    product_id: Optional[int] = None,
) -> dict:
    """Run the compiled LangGraph RAG pipeline and return reply plus source citations."""
    graph = build_rag_graph(db)
    result = graph.invoke(
        {
            "message": message,
            "history": history or [],
            "product_id": product_id,
            "retrieved_chunks": [],
            "reply": "",
        }
    )

    sources = [
        {
            "product_id": c["product_id"],
            "product_name": c["product_name"],
            "section_header": c["section_header"],
            "hybrid_score": float(c["hybrid_score"]),
        }
        for c in result["retrieved_chunks"]
    ]

    return {
        "reply": result["reply"],
        "sources": sources,
    }