"""
User Preference Agent: asks follow-up questions for budget, people, dates,
climate, domestic/international, travel style. Stores responses in session memory.
Only asks for missing information.
"""
import json
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.memory.session_memory import SessionMemory
from app.schemas.models import UserPreferences, TravelStyle, Scope
from app.services.openai_client import get_llm


# Fields we collect and their prompt names
PREFERENCE_FIELDS = [
    ("budget_min", "minimum budget in USD (number only)"),
    ("budget_max", "maximum budget in USD (number only)"),
    ("num_people", "number of people traveling (integer)"),
    ("travel_dates", "travel dates or time window (e.g. March 2025, summer)"),
    ("preferred_climate", "preferred climate (e.g. warm, cool, tropical)"),
    ("domestic_or_international", "domestic or international (one word)"),
    ("travel_style", "travel style: luxury, budget, adventure, or relaxed"),
]


def _missing_fields(prefs: UserPreferences) -> list[str]:
    """Return list of field names that are still missing (None)."""
    missing = []
    for name, _ in PREFERENCE_FIELDS:
        if getattr(prefs, name) is None:
            missing.append(name)
    return missing


def _parse_preference_from_response(field: str, text: str) -> Any:
    """Extract a single preference value from LLM response text."""
    text = (text or "").strip().lower()
    if field == "budget_min" or field == "budget_max":
        match = re.search(r"\$?\s*(\d[\d,.]*)", text)
        if match:
            return float(match.group(1).replace(",", ""))
        return None
    if field == "num_people":
        match = re.search(r"(\d+)\s*(?:people|persons|travelers)?", text, re.I)
        if match:
            return int(match.group(1))
        return None
    if field == "travel_dates":
        return text if len(text) < 200 else text[:200]
    if field == "preferred_climate":
        return text if len(text) < 100 else text[:100]
    if field == "domestic_or_international":
        if "domestic" in text or "local" in text:
            return Scope.DOMESTIC
        if "international" in text or "abroad" in text or "foreign" in text:
            return Scope.INTERNATIONAL
        return None
    if field == "travel_style":
        for style in TravelStyle:
            if style.value in text:
                return style
        return None
    return None


def run_preference_agent(
    user_message: str,
    memory: SessionMemory,
) -> tuple[str, bool]:
    """
    Process user input: update preferences from message, then either ask
    follow-up questions for missing fields or signal that we're ready.

    Args:
        user_message: Latest user message.
        memory: Session memory to read/write preferences.

    Returns:
        (response_text, ready_for_research).
        ready_for_research is True when we have enough info to proceed.
    """
    memory.add_message("user", user_message)
    prefs = memory.get_preferences()

    # Store raw request on first message if not set
    if prefs.raw_request is None and user_message.strip():
        memory.update_preferences(raw_request=user_message.strip())

    # Try to extract any mentioned preferences from this message
    llm = get_llm(temperature=0.2)
    sys = """You are a travel assistant. From the user's message, extract travel preferences if mentioned.
Reply with a short JSON object only, with keys: budget_min, budget_max, num_people, travel_dates, preferred_climate, domestic_or_international, travel_style.
Use null for any not mentioned. For domestic_or_international use "domestic" or "international". For travel_style use one of: luxury, budget, adventure, relaxed.
Example: {"budget_min": 1000, "budget_max": 5000, "num_people": 2, "travel_dates": "March 2025", "preferred_climate": "warm", "domestic_or_international": "international", "travel_style": "relaxed"}
If nothing is clearly stated, return {"budget_min": null, "budget_max": null, ...}"""
    try:
        chain = llm | StrOutputParser()
        raw = chain.invoke([SystemMessage(content=sys), HumanMessage(content=user_message)])
        # Find JSON in response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(raw[start:end])
            for key in ["budget_min", "budget_max", "num_people", "travel_dates", "preferred_climate", "domestic_or_international", "travel_style"]:
                val = data.get(key)
                if val is not None and val != "":
                    if key == "domestic_or_international" and isinstance(val, str):
                        val = Scope.DOMESTIC if val.lower() == "domestic" else Scope.INTERNATIONAL
                    if key == "travel_style" and isinstance(val, str):
                        try:
                            val = TravelStyle(val.lower())
                        except ValueError:
                            val = None
                    if val is not None:
                        memory.update_preferences(**{key: val})
    except Exception:
        pass  # Keep existing preferences

    prefs = memory.get_preferences()
    missing = _missing_fields(prefs)

    if not missing:
        memory.add_message(
            "assistant",
            "I have everything I need. Searching for destinations and weather that match your preferences."
        )
        return "I have everything I need. Searching for destinations and weather that match your preferences.", True

    # Ask for one or two missing fields in a friendly way
    field_descriptions = dict(PREFERENCE_FIELDS)
    to_ask = missing[:2]
    ask_prompt = (
        "The user is planning a trip. We still need: "
        + ", ".join(field_descriptions.get(f, f) for f in to_ask)
        + ". Current preferences: "
        + json.dumps(prefs.to_flat_dict(), default=str)
        + ". Reply in 1-2 short, friendly sentences asking only for the missing info. Do not list bullet points."
    )
    chain = llm | StrOutputParser()
    response = chain.invoke([SystemMessage(content="You are a friendly travel assistant."), HumanMessage(content=ask_prompt)])
    response = (response or "").strip()
    memory.add_message("assistant", response)
    return response, False
