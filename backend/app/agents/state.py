"""
state.py — Shared AgentState TypedDict for the LangGraph pipeline.

Every field is Optional so nodes can be run individually in tests without
requiring the full upstream chain to have populated every field first.
"""

from typing import Any, Optional
from typing_extensions import TypedDict


class AgentStep(TypedDict):
    """A single recorded step from one agent in the pipeline."""
    agent: str
    input_summary: str
    output_summary: str
    timestamp: str  # ISO-8601 UTC string


class AgentState(TypedDict):
    # ── Input ──────────────────────────────────────────────────────────────
    raw_input: str                         # Original message verbatim

    # ── Agent 1: Signal Interceptor ────────────────────────────────────────
    detected_language: Optional[str]       # e.g. "Tagalog", "English"
    translated_text: Optional[str]         # English translation
    extracted_location: Optional[str]      # Human-readable location string
    extracted_lat: Optional[float]         # Estimated latitude (None if unknown)
    extracted_lon: Optional[float]         # Estimated longitude (None if unknown)
    extracted_people_count: Optional[int]  # Number of people affected
    urgency_keyword: Optional[str]         # e.g. "critical", "high", "moderate"

    # ── Agent 2: Triage Commander ──────────────────────────────────────────
    emergency_category: Optional[str]      # "Medical" | "Evacuation" | "Supply"
    priority_score: Optional[int]          # 1 (low) – 10 (critical)
    triage_rationale: Optional[str]        # Short explanation

    # ── Agent 3: Logistics Director ───────────────────────────────────────
    matched_resources: Optional[list[dict[str, Any]]]  # list of inventory items
    logistics_notes: Optional[str]         # Coordinator's notes

    # ── Agent 4: Terrain Analyst ──────────────────────────────────────────
    proposed_route: Optional[str]          # Textual route description
    route_warnings: Optional[str]          # e.g. flooded road advisories

    # ── Agent 5: Adversarial Validator ────────────────────────────────────
    validator_verdict: Optional[str]       # "approved" | "rejected" | "approved_with_concerns"
    validator_feedback: Optional[str]      # Critique if rejected
    retry_count: int                       # 0 by default; capped at 2

    # ── Pipeline bookkeeping ───────────────────────────────────────────────
    steps: list[AgentStep]                 # Ordered log of all agent actions
    final_plan: Optional[str]             # Human-readable final dispatch plan
    error: Optional[str]                  # Set if a non-fatal error occurred
