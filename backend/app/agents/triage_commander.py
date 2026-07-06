"""
triage_commander.py — Agent 2: Triage Commander

Responsibilities:
  - Categorize the emergency into Medical / Evacuation / Supply
  - Assign a priority score 1 (low) – 10 (critical)
  - Provide a brief reasoning rationale
"""

import logging
from datetime import datetime, timezone

from app.agents.state import AgentState
from app.utils.gemini_client import call_pro, parse_json_response_safe

logger = logging.getLogger(__name__)

TRIAGE_PROMPT = """You are the Triage Commander for the Philippines National Disaster Risk Reduction and Management Council (NDRRMC).

You have received the following emergency situation report:

Location: {location}
People affected: {people_count}
Urgency level: {urgency}
Situation summary: {translated_text}

Analyze and respond ONLY with a valid JSON object (no markdown, no prose):

{{
  "emergency_category": "<exactly one of: Medical, Evacuation, Supply>",
  "priority_score": <integer 1-10, where 10 is most critical>,
  "triage_rationale": "<2-3 sentence explanation of your categorization and priority>"
}}

Scoring guide:
- 9-10: Mass casualty, imminent life threat, large-scale flooding
- 7-8: Multiple injuries, rising water, urgent medical need
- 5-6: Isolated injuries, moderate flood, supply shortage
- 3-4: Minor injuries, preventive evacuation, non-urgent supplies
- 1-2: Informational, precautionary, low-risk

Category guide:
- Medical: injuries, illness, medical emergencies
- Evacuation: people need to be moved to safety due to flooding/fire/hazard
- Supply: food, water, medicine, shelter needed
"""


def run_triage_commander(state: AgentState) -> AgentState:
    """
    Agent 2: Categorize the emergency and assign a priority score.
    """
    translated = state.get("translated_text") or state["raw_input"]
    location = state.get("extracted_location", "Unknown location")
    people_count = state.get("extracted_people_count")
    urgency = state.get("urgency_keyword", "high")

    logger.info("[Agent 2] Triaging: %s | urgency=%s", location, urgency)

    fallback = {
        "emergency_category": "Evacuation",
        "priority_score": 7,
        "triage_rationale": (
            "Defaulting to high-priority evacuation scenario due to missing triage data. "
            "Manual review required."
        ),
    }

    try:
        prompt = TRIAGE_PROMPT.format(
            location=location,
            people_count=people_count or "unknown",
            urgency=urgency,
            translated_text=translated,
        )
        response = call_pro(prompt, temperature=0.2)
        data = parse_json_response_safe(response, fallback)
    except Exception as exc:
        logger.error("[Agent 2] Gemini call failed: %s", exc)
        data = fallback
        state["error"] = f"Agent 2 degraded: {exc}"

    # Sanitize priority score
    raw_score = data.get("priority_score", 7)
    try:
        priority_score = max(1, min(10, int(raw_score)))
    except (TypeError, ValueError):
        priority_score = 7

    category = data.get("emergency_category", "Evacuation")
    if category not in ("Medical", "Evacuation", "Supply"):
        category = "Evacuation"

    rationale_str = data.get('triage_rationale', fallback['triage_rationale'])
    output_summary = (
        f"[ EMERGENCY CLASSIFICATION AND PRIORITY ]\n"
        f"- Emergency Type: {category.upper()}\n"
        f"- Priority Rating: {priority_score}/10\n"
        f"- Assessment Rationale: {rationale_str}"
    )

    step = {
        "agent": "Triage Commander",
        "input_summary": f"Emergency at {location}, urgency={urgency}",
        "output_summary": output_summary,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        **state,
        "emergency_category": category,
        "priority_score": priority_score,
        "triage_rationale": data.get("triage_rationale", fallback["triage_rationale"]),
        "steps": state.get("steps", []) + [step],
    }
