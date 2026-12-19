import os
from typing import List, Optional, TypedDict
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, StateGraph

from app.services.mcp_tools import call_tool, list_tools
from app.services.rag_retrieval import hybrid_search_chunks

load_dotenv()

# Stops the model from calling tools forever
MAX_TOOL_ROUNDS = 2


class RAGState(TypedDict):
    message: str
    history: List[dict]
    product_id: Optional[int]
    retrieved_chunks: List[dict]
    reply: str
    messages: list
    tool_rounds: int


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
    """Build the LangGraph workflow: retrieve, generate, and MCP tools when the model asks."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY in environment variables.")

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
        temperature=0.2,
    )
    llm_with_tools = llm.bind_tools(list_tools())

    def retrieve_node(state: RAGState) -> dict:#grabe top 5chunks from rag_retrieval.py
        chunks = hybrid_search_chunks(
            db=db,
            query=state["message"],
            top_k=5,
            product_id=state.get("product_id"),
        )
        return {"retrieved_chunks": chunks}

    def build_messages(state: RAGState) -> list:
        """The system prompt, the last 6 turns, then the spec chunks and the question."""
        context_blocks = []
        for idx, c in enumerate(state.get("retrieved_chunks", []), start=1):
            header = c.get("section_header") or "General"
            context_blocks.append(
                f"[Source {idx}: {c['product_name']} (${c['product_price']}) | Section: {header}]\n{c['content']}"
            )
        context_text = "\n\n---\n\n".join(context_blocks) or "No matching specification sheets."

        system_prompt = (
            "You are the Nexus Catalog AI Product Specialist. Answer the user's question accurately "
            "using ONLY the provided product specification context and the results of your tools. "
            "Stock quantities are not in the specification sheets, so use get_stock for any question "
            "about stock or availability, with the product name shown in the source headings. "
            "Include exact numbers, specs, and product names when relevant. "
            "If neither the context nor the tools contain the answer, state clearly that you do not have that information. "
            "Do not invent features, prices or stock."
        )

        messages = [SystemMessage(content=system_prompt)]

        # Include up to the last 6 conversation turns for multi-turn follow-ups
        for turn in state.get("history", [])[-6:]:
            if turn.get("role") == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn.get("role") == "model":
                messages.append(AIMessage(content=turn["content"]))

        messages.append(HumanMessage(content=(
            f"Product Specification Context:\n\n{context_text}\n\n"
            f"User Question: {state['message']}"
        )))
        return messages

    def generate_node(state: RAGState) -> dict:
        messages = state.get("messages") or build_messages(state)
        # After the last allowed round, call Gemini without tools so it has to answer
        model = llm_with_tools if state["tool_rounds"] < MAX_TOOL_ROUNDS else llm
        response = model.invoke(messages)
        return {
            "messages": messages + [response],
            "reply": extract_text_content(response.content),
        }

    def tools_node(state: RAGState) -> dict:
        """Run the tools Gemini asked for through MCP and add the results to the conversation."""
        results = [
            ToolMessage(
                content=call_tool(request["name"], request["args"]),
                name=request["name"],
                tool_call_id=request["id"],
            )
            for request in state["messages"][-1].tool_calls
        ]
        return {"messages": state["messages"] + results, "tool_rounds": state["tool_rounds"] + 1}

    def next_step(state: RAGState) -> str:
        return "tools" if state["messages"][-1].tool_calls else END

    workflow = StateGraph(RAGState)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("generate", generate_node)
    workflow.add_node("tools", tools_node)

    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_conditional_edges("generate", next_step, ["tools", END])
    workflow.add_edge("tools", "generate")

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
            "messages": [],
            "tool_rounds": 0,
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