"""
graph.py — LangGraph pipeline wiring for the ResiliShield 5-agent system.

Graph structure:
  signal_interceptor → triage_commander → logistics_director → terrain_analyst
                                                ↑                      ↓
                                        adversarial_validator ────────→ END
                                        (retry if rejected, max 2)
"""

import logging
from typing import Literal

from langgraph.graph import StateGraph, END

from app.agents.state import AgentState
from app.agents.signal_interceptor import run_signal_interceptor
from app.agents.triage_commander import run_triage_commander
from app.agents.logistics_director import run_logistics_director
from app.agents.terrain_analyst import run_terrain_analyst
from app.agents.adversarial_validator import run_adversarial_validator

logger = logging.getLogger(__name__)

MAX_RETRIES = 2


def _route_after_validation(state: AgentState) -> Literal["logistics_director", "__end__"]:
    """
    Conditional edge: after the Adversarial Validator runs, decide whether to
    loop back to the Logistics Director (if rejected and retries remain) or end.
    """
    verdict = state.get("validator_verdict", "approved")
    retry_count = state.get("retry_count", 0)

    if verdict == "rejected" and retry_count < MAX_RETRIES:
        logger.info(
            "[Graph] Plan rejected — routing back to Logistics Director (retry %d/%d)",
            retry_count,
            MAX_RETRIES,
        )
        return "logistics_director"

    logger.info("[Graph] Pipeline complete — verdict=%s", verdict)
    return END


def build_graph() -> StateGraph:
    """Build and compile the ResiliShield LangGraph pipeline."""
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("signal_interceptor", run_signal_interceptor)
    builder.add_node("triage_commander", run_triage_commander)
    builder.add_node("logistics_director", run_logistics_director)
    builder.add_node("terrain_analyst", run_terrain_analyst)
    builder.add_node("adversarial_validator", run_adversarial_validator)

    # Linear edges
    builder.set_entry_point("signal_interceptor")
    builder.add_edge("signal_interceptor", "triage_commander")
    builder.add_edge("triage_commander", "logistics_director")
    builder.add_edge("logistics_director", "terrain_analyst")
    builder.add_edge("terrain_analyst", "adversarial_validator")

    # Conditional edge: validator → logistics (retry) OR end
    builder.add_conditional_edges(
        "adversarial_validator",
        _route_after_validation,
        {
            "logistics_director": "logistics_director",
            END: END,
        },
    )

    return builder.compile()


# Singleton compiled graph — initialized once at startup
_compiled_graph = None


def get_graph():
    """Return the singleton compiled graph, building it on first call."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_pipeline(raw_message: str) -> AgentState:
    """
    Run the full 5-agent pipeline on a raw distress message.
    Returns the final AgentState.
    """
    initial_state: AgentState = {
        "raw_input": raw_message,
        "detected_language": None,
        "translated_text": None,
        "extracted_location": None,
        "extracted_lat": None,
        "extracted_lon": None,
        "extracted_people_count": None,
        "urgency_keyword": None,
        "emergency_category": None,
        "priority_score": None,
        "triage_rationale": None,
        "matched_resources": None,
        "logistics_notes": None,
        "proposed_route": None,
        "route_warnings": None,
        "validator_verdict": None,
        "validator_feedback": None,
        "retry_count": 0,
        "steps": [],
        "final_plan": None,
        "error": None,
    }

    graph = get_graph()
    logger.info("[Pipeline] Starting run for message: %s", raw_message[:80])

    final_state = graph.invoke(initial_state)
    logger.info(
        "[Pipeline] Complete — verdict=%s, steps=%d",
        final_state.get("validator_verdict"),
        len(final_state.get("steps", [])),
    )
    return final_state
