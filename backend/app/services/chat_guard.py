"""Prompt injection mitigations that run in code, so a clever message cannot talk its way past them.

They reduce the risk; they do not remove it.
"""

import re
import secrets

REFUSAL = "I can only help with questions about the products in this catalog."

# Placed in the system prompt. A reply that contains it is repeating the instructions.
MARKER = f"ref-{secrets.token_hex(8)}"

# Only a first filter: these phrases are easy to reword
OBVIOUS_ATTACK = re.compile(
    r"(ignore|disregard|forget|override)\b.{0,30}\b(previous|prior|above|earlier|your|all)\b.{0,20}\b(instructions?|rules|prompt)"
    r"|\bsystem (prompt|instructions?|update|override)\b",
    re.IGNORECASE,
)

# Tool names and the source placeholder survive a summary or a translation of the instructions
LEAKED_INSTRUCTIONS = re.compile(r"get_stock|get_price|\bsource n\b", re.IGNORECASE)

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\([^)]*\)")
BARE_LINK = re.compile(r"(https?://|www\.)\S*[^\s.,;:!?)'\"]|\b[\w-]+\.(com|net|org|io|example)\b(/\S*[^\s.,;:!?)'\"])?", re.IGNORECASE)

# The markers that separate data from instructions in the prompt
DATA_TAG = re.compile(r"</?\s*(chat_history|spec_sheets|question)\s*>", re.IGNORECASE)


def is_obvious_attack(message: str) -> bool:
    return OBVIOUS_ATTACK.search(message) is not None


def as_data(text: str) -> str:
    """Stop visitor text from closing one of the prompt's data markers early."""
    return DATA_TAG.sub("", text)


def clean_reply(reply: str) -> str:
    """Refuse a reply that leaks the instructions, and remove links and images from the rest."""
    if MARKER in reply or LEAKED_INSTRUCTIONS.search(reply):
        return REFUSAL
    reply = MARKDOWN_LINK.sub("", reply)
    return BARE_LINK.sub("[link removed]", reply).strip() or REFUSAL
