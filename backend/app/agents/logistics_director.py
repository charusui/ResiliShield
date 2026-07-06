"""
logistics_director.py — Agent 3: Logistics Director

Responsibilities:
  - Load the mock resource inventory
  - Find nearest available resources matching the emergency category
  - Use Haversine distance formula to rank by proximity
  - Accept optional validator feedback for replanning
"""

import json
import logging
import math
import os
from datetime import datetime, timezone
from typing import Optional

from app.agents.state import AgentState
from app.utils.gemini_client import call_pro, parse_json_response_safe

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Haversine distance (km)
# ---------------------------------------------------------------------------

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two points in km."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ---------------------------------------------------------------------------
# Inventory loading
# ---------------------------------------------------------------------------

_INVENTORY: Optional[list[dict]] = None


def _load_inventory() -> list[dict]:
    global _INVENTORY
    if _INVENTORY is not None:
        return _INVENTORY
    # Find the JSON relative to this file's location
    data_path = os.path.join(
        os.path.dirname(__file__), "..", "data", "inventory.json"
    )
    data_path = os.path.normpath(data_path)
    with open(data_path, "r", encoding="utf-8") as f:
        _INVENTORY = json.load(f)
    return _INVENTORY


# ---------------------------------------------------------------------------
# Category → resource type mapping
# ---------------------------------------------------------------------------

CATEGORY_TO_TYPES = {
    "Medical": ["medical"],
    "Evacuation": ["evacuation", "medical"],  # always include medical backup
    "Supply": ["supply", "evacuation"],
}


LOGISTICS_PROMPT = """You are the Logistics Director for the NDRRMC crisis response system.

Emergency details:
- Category: {category}
- Location: {location}
- Priority Score: {priority}/10
- People affected: {people_count}
- Situation: {situation}

Assigned resources (sorted by proximity):
{resources_json}

{feedback_section}

Provide a logistics coordination plan. Respond ONLY with a valid JSON object:
{{
  "selected_resource_ids": ["<id1>", "<id2>"],
  "logistics_notes": "<2-3 sentences describing deployment sequence, estimated arrival, and coordination notes>"
}}

Rules:
- Select 1-3 most appropriate resource IDs from the list above
- Prioritize closest available units of the matching type
- If validator feedback is provided, address the specific concerns raised
"""


def run_logistics_director(state: AgentState) -> AgentState:
    """
    Agent 3: Match resources and create a logistics plan.
    """
    category = state.get("emergency_category", "Evacuation")
    location = state.get("extracted_location", "Unknown location")
    lat = state.get("extracted_lat")
    lon = state.get("extracted_lon")
    priority = state.get("priority_score", 5)
    people_count = state.get("extracted_people_count")
    translated = state.get("translated_text") or state.get("raw_input", "")
    feedback = state.get("validator_feedback")
    retry_count = state.get("retry_count", 0)

    logger.info(
        "[Agent 3] Logistics for %s | category=%s | retry=%d",
        location, category, retry_count,
    )

    inventory = _load_inventory()

    # Filter to relevant resource types
    relevant_types = CATEGORY_TO_TYPES.get(category, ["evacuation", "medical", "supply"])
    available = [r for r in inventory if r.get("status") == "available" and r.get("type") in relevant_types]

    # Sort by distance if we have coordinates; otherwise keep original order
    if lat is not None and lon is not None:
        available.sort(key=lambda r: _haversine(lat, lon, r["lat"], r["lon"]))
    
    # Top 5 candidates for the LLM to choose from
    candidates = available[:5]

    # Build resources JSON for prompt
    resources_desc = []
    for r in candidates:
        dist_str = ""
        if lat is not None and lon is not None:
            dist_km = _haversine(lat, lon, r["lat"], r["lon"])
            dist_str = f", {dist_km:.1f} km away"
        resources_desc.append(
            f"  {r['id']}: {r['name']} ({r['type']}, capacity={r['capacity']}{dist_str})"
        )
    resources_json = "\n".join(resources_desc) if resources_desc else "  No matching resources found in inventory."

    feedback_section = ""
    if feedback and retry_count > 0:
        feedback_section = f"\nVALIDATOR FEEDBACK (address this in your plan):\n{feedback}\n"

    fallback_ids = [c["id"] for c in candidates[:2]]
    fallback = {
        "selected_resource_ids": fallback_ids,
        "logistics_notes": (
            f"Deploying {len(fallback_ids)} nearest available {category.lower()} unit(s) "
            f"to {location}. Estimated response time: 15-30 minutes. "
            "Manual coordination recommended given system degradation."
        ),
    }

    try:
        prompt = LOGISTICS_PROMPT.format(
            category=category,
            location=location,
            priority=priority,
            people_count=people_count or "unknown",
            situation=translated[:500],
            resources_json=resources_json,
            feedback_section=feedback_section,
        )
        response = call_pro(prompt, temperature=0.2)
        data = parse_json_response_safe(response, fallback)
    except Exception as exc:
        logger.error("[Agent 3] Gemini call failed: %s", exc)
        data = fallback
        state["error"] = f"Agent 3 degraded: {exc}"

    # Resolve selected IDs back to full resource objects
    selected_ids = data.get("selected_resource_ids", fallback_ids)
    inv_by_id = {r["id"]: r for r in inventory}
    matched = [inv_by_id[rid] for rid in selected_ids if rid in inv_by_id]

    # Fallback if LLM returned garbage IDs
    if not matched:
        matched = candidates[:2]

    notes_str = data.get("logistics_notes", fallback["logistics_notes"])
    units_desc = "\n  ".join([f"- [{r['id']}] {r['name']} ({r.get('status', 'Available')} @ {r.get('location', 'Base')})" for r in matched])
    output_summary = (
        f"[ RESCUE TEAM AND VEHICLE ASSIGNMENTS ]\n"
        f"Assigned Rescue Units ({len(matched)} active):\n  {units_desc}\n"
        f"Coordinator Notes: {notes_str}"
    )

    step = {
        "agent": "Logistics Director",
        "input_summary": f"Category={category}, Location={location}, Retry={retry_count}",
        "output_summary": output_summary,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        **state,
        "matched_resources": matched,
        "logistics_notes": data.get("logistics_notes", fallback["logistics_notes"]),
        "steps": state.get("steps", []) + [step],
    }
