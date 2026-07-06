"""
terrain_analyst.py — Agent 4: Terrain Analyst

Responsibilities:
  - Analyze terrain and environmental conditions (flood-aware)
  - Propose a route that avoids flooded main highways
  - Provide route warnings for responders
  
Note: This is a simulated/mocked geospatial analysis via LLM prompt.
Real implementation would use OSM routing + elevation APIs.
"""

import logging
from datetime import datetime, timezone

from app.agents.state import AgentState
from app.utils.gemini_client import call_pro, parse_json_response_safe

logger = logging.getLogger(__name__)

TERRAIN_PROMPT = """You are the Terrain Analyst for the NDRRMC crisis response system in the Philippines.

ASSUMPTION: Active typhoon conditions — significant flooding reported across Metro Manila.
Main highways (EDSA, C-5, MacArthur Highway) have reported 0.5–1.5 meter flood depth.

Emergency details:
- Destination: {location}
- Emergency category: {category}
- Resources to deploy: {resources}
- Current conditions: Typhoon flooding, heavy rain, reduced visibility

Propose an alternative flood-safe route and provide route warnings for response teams.
Respond ONLY with a valid JSON object:
{{
  "proposed_route": "<A specific, realistic route description for Metro Manila avoiding flooded main highways. Name actual streets/roads/landmarks. 2-4 sentences.>",
  "route_warnings": "<Specific warnings: flooded roads to avoid, estimated travel time, special equipment needed. 2-3 sentences.>",
  "estimated_travel_time_minutes": <integer>
}}

Make the route realistic for Metro Manila geography. Use local road names, landmarks, and barangays.
"""


def run_terrain_analyst(state: AgentState) -> AgentState:
    """
    Agent 4: Propose a flood-aware route and issue route warnings.
    """
    location = state.get("extracted_location", "Unknown location")
    category = state.get("emergency_category", "Evacuation")
    resources = state.get("matched_resources", [])

    resource_names = ", ".join(r.get("name", "Unknown") for r in resources[:3])
    if not resource_names:
        resource_names = "Unspecified response units"

    logger.info("[Agent 4] Terrain analysis for route to %s", location)

    fallback = {
        "proposed_route": (
            f"Route to {location}: Proceed via Circumferential Road 4 (C-4) "
            "to avoid EDSA flooding. Use Marcos Highway as secondary approach. "
            "Deploy boat units via Marikina River system for direct access."
        ),
        "route_warnings": (
            "EDSA and C-5 report severe flooding (1+ meter depth) — avoid completely. "
            "Use elevated C-4 and R-7 corridors. Expect 45-60 minute travel time under "
            "current flood conditions. Rescue boats required for final approach."
        ),
        "estimated_travel_time_minutes": 45,
    }

    try:
        prompt = TERRAIN_PROMPT.format(
            location=location,
            category=category,
            resources=resource_names,
        )
        response = call_pro(prompt, temperature=0.3)
        data = parse_json_response_safe(response, fallback)
    except Exception as exc:
        logger.error("[Agent 4] Gemini call failed: %s", exc)
        data = fallback
        state["error"] = f"Agent 4 degraded: {exc}"

    travel_time = data.get("estimated_travel_time_minutes", 45)
    try:
        travel_time = int(travel_time)
    except (TypeError, ValueError):
        travel_time = 45

    route_str = data.get("proposed_route", fallback["proposed_route"])
    warn_str = data.get("route_warnings", "No major flood warnings along corridor")
    output_summary = (
        f"[ ROUTE AND FLOOD SAFETY ANALYSIS ]\n"
        f"- Recommended Route (Estimated Time: ~{travel_time} mins): {route_str}\n"
        f"- Flood and Road Warnings: {warn_str}"
    )

    step = {
        "agent": "Terrain Analyst",
        "input_summary": f"Destination={location}, Category={category}",
        "output_summary": output_summary,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        **state,
        "proposed_route": data.get("proposed_route", fallback["proposed_route"]),
        "route_warnings": data.get("route_warnings", fallback["route_warnings"]),
        "steps": state.get("steps", []) + [step],
    }
