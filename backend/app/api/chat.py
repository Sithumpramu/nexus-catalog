from fastapi import APIRouter, HTTPException, status
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.core.config import settings
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["Chat"])

# Initialize the Gemini client
client = genai.Client(
    api_key=settings.GEMINI_API_KEY,
    http_options=types.HttpOptions(api_version="v1beta"),
)

SYSTEM_PROMPT = """
You are the helpful AI assistant for Nexus Catalog.
Answer user questions clearly, politely, and concisely.
If you do not know something about the catalog, say so honestly rather than guessing.
"""

@router.post("/", response_model=ChatResponse)
def chat_with_gemini(payload: ChatRequest):
    # 1. Context Window Management: keep only the last 10 turns
    recent_history = payload.history[-10:]

    # 2. Format conversation history into Gemini Content objects
    contents = [
        types.Content(
            role=msg.role,
            parts=[types.Part.from_text(text=msg.content)]
        )
        for msg in recent_history
    ]

    # 3. Append the user's newest message
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=payload.message)]
        )
    )

    try:
        # 4. Call Gemini 2.5 Flash with system instructions and low temperature
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.2,
                max_output_tokens=500,
            ),
        )
        return ChatResponse(reply=response.text)

    except APIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Gemini API error: {exc.message}",
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate chat response.",
        )