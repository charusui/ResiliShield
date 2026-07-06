"""
signal_interceptor.py — Agent 1: Signal Interceptor

Responsibilities:
  - Detect the language of the incoming distress message
  - Translate to English (handles Tagalog/Filipino and English natively)
  - Extract structured entities: location, lat/lon estimate, people count, urgency
"""

import logging
from datetime import datetime, timezone

from app.agents.state import AgentState
from app.utils.gemini_client import call_flash, parse_json_response_safe

logger = logging.getLogger(__name__)

# Known Metro Manila area coordinates for location fuzzy-matching
LOCATION_HINTS: dict[str, tuple[float, float]] = {
    "manila": (14.5995, 120.9842),
    "quezon city": (14.6760, 121.0437),
    "marikina": (14.6507, 121.1029),
    "pasig": (14.5764, 121.0851),
    "makati": (14.5547, 121.0244),
    "taguig": (14.5243, 121.0794),
    "caloocan": (14.6500, 120.9667),
    "paranaque": (14.4793, 121.0198),
    "valenzuela": (14.7011, 120.9830),
    "las pinas": (14.4453, 120.9833),
    "malabon": (14.6625, 120.9578),
    "navotas": (14.6650, 120.9422),
    "pasay": (14.5378, 120.9935),
    "pateros": (14.5456, 121.0683),
    "san juan": (14.6007, 121.0349),
    "mandaluyong": (14.5794, 121.0359),
    "muntinlupa": (14.4082, 121.0413),
    "antipolo": (14.6286, 121.1760),
    "cavite": (14.4791, 120.8980),
    "bacoor": (14.4624, 120.9374),
}


def _fuzzy_latlon(location_str: str) -> tuple[float | None, float | None]:
    """
    Try to resolve a lat/lon from location string by checking known Metro Manila
    place names. Returns (None, None) if not recognized.
    """
    if not location_str:
        return None, None
    lower = location_str.lower()
    for place, coords in LOCATION_HINTS.items():
        if place in lower:
            return coords
    return None, None


EXTRACTION_PROMPT = """You are an emergency signal interceptor for the Philippines disaster response system.

Analyze the following distress message and respond ONLY with a valid JSON object (no markdown, no prose):

{{
  "detected_language": "<language name>",
  "english_translation": "<English translation of the message, or the original if already in English>",
  "location": "<specific location string extracted from message, or 'Unknown location'>",
  "people_count": <integer number of people affected, or null if not mentioned>,
  "urgency_keyword": "<one of: critical, high, moderate, low — based on message tone and content>",
  "summary": "<one sentence summary of the emergency in English>"
}}

Rules:
- detected_language: use the actual language name (e.g. "Tagalog", "English", "Cebuano")
- For Tagalog/Filipino, provide a clean English translation
- people_count must be an integer or null, never a string
- urgency_keyword must be one of the four options listed

Distress message:
\"\"\"
{message}
\"\"\"
"""


def run_signal_interceptor(state: AgentState) -> AgentState:
    """
    Agent 1: Translate and extract entities from the raw distress message.
    """
    raw = state["raw_input"]
    logger.info("[Agent 1] Processing: %s", raw[:100])

    fallback = {
        "detected_language": "Unknown",
        "english_translation": raw,
        "location": "Unknown location",
        "people_count": None,
        "urgency_keyword": "high",
        "summary": raw[:200],
    }

    try:
        prompt = EXTRACTION_PROMPT.replace("{message}", raw)
        response = call_flash(prompt, temperature=0.1)
        data = parse_json_response_safe(response, fallback)
    except Exception as exc:
        logger.error("[Agent 1] Gemini call failed: %s", exc)
        data = fallback
        state["error"] = f"Agent 1 degraded: {exc}"

    # Resolve lat/lon
    location_str = data.get("location", "Unknown location")
    lat, lon = _fuzzy_latlon(location_str)

    translated_str = data.get('english_translation', raw)
    output_summary = (
        f"[ TRANSLATION AND EMERGENCY DETAILS ]\n"
        f"- Detected Language: {data.get('detected_language', 'Unknown')}\n"
        f"- Location: {location_str}\n"
        f"- People Affected: {data.get('people_count', 'Unknown')} individuals\n"
        f"- Urgency Level: {str(data.get('urgency_keyword', 'moderate')).upper()}\n"
        f"- English Translation: \"{translated_str}\""
    )

    step = {
        "agent": "Signal Interceptor",
        "input_summary": f"Raw message ({len(raw)} chars)",
        "output_summary": output_summary,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        **state,
        "detected_language": data.get("detected_language", "Unknown"),
        "translated_text": data.get("english_translation", raw),
        "extracted_location": location_str,
        "extracted_lat": lat,
        "extracted_lon": lon,
        "extracted_people_count": data.get("people_count"),
        "urgency_keyword": data.get("urgency_keyword", "high"),
        "steps": state.get("steps", []) + [step],
    }
