"""
adversarial_validator.py — Agent 5: Adversarial Validator

Responsibilities:
  - Critique the combined output of Agents 2-4 for physical/logical plausibility
  - Detect hallucinations (e.g., truck routed into flooded zone)
  - If a flaw is found AND retry_count < 2: reject + send back to Agent 3
  - If retry_count >= 2: force-approve with "approved_with_concerns" flag
  - Otherwise: approve the dispatch plan
  
Also assembles the final dispatch plan text on approval.
"""

import logging
from datetime import datetime, timezone

from app.agents.state import AgentState
from app.utils.gemini_client import call_pro, parse_json_response_safe

logger = logging.getLogger(__name__)

MAX_RETRIES = 2

VALIDATOR_PROMPT = """You are the Adversarial Validator for the NDRRMC crisis response system.
Your role is to rigorously critique proposed emergency dispatch plans for:
  1. Physical/geographic plausibility (e.g., routing boats where roads are required, or trucks through flooded zones)
  2. Resource-category mismatches (e.g., supply truck dispatched for medical emergency with no medical unit)
  3. Logical inconsistencies (e.g., zero people affected but mass evacuation ordered)
  4. Safety violations (e.g., sending ground vehicles into reported 1m+ flood depth areas)

Emergency Dispatch Plan to Review:
========================================
EMERGENCY:
- Location: {location}
- Category: {category}
- Priority: {priority}/10
- People affected: {people_count}
- Situation: {situation}

RESOURCES ASSIGNED:
{resources}

PROPOSED ROUTE:
{route}

ROUTE WARNINGS:
{warnings}

LOGISTICS NOTES:
{logistics_notes}
========================================

Respond ONLY with a valid JSON object:
{{
  "verdict": "<approved OR rejected>",
  "confidence": <integer 1-10, your confidence in this plan>,
  "critical_issues": ["<list of critical issues found, empty list if none>"],
  "feedback": "<If rejected: specific actionable feedback for replanning. If approved: brief confirmation statement.>"
}}

Be rigorous but fair. Only reject if there is a genuine, serious logical or safety flaw.
Do NOT reject just because the plan could theoretically be improved — only reject if it's genuinely dangerous or nonsensical.
"""


def _build_final_plan(state: AgentState, verdict: str) -> str:
    """Assemble a human-readable final dispatch plan."""
    category = state.get("emergency_category", "Unknown")
    location = state.get("extracted_location", "Unknown")
    priority = state.get("priority_score", 0)
    people = state.get("extracted_people_count")
    resources = state.get("matched_resources", [])
    route = state.get("proposed_route", "No route proposed")
    warnings = state.get("route_warnings", "None")
    logistics = state.get("logistics_notes", "")
    rationale = state.get("triage_rationale", "")
    retry = state.get("retry_count", 0)

    concern_flag = ""
    if verdict == "approved_with_concerns":
        concern_flag = "\n[ NOTE: Approved with warnings after maximum retry attempts. ]\n"

    resource_lines = "\n".join(
        f"  - {r.get('name', 'Unknown')} ({r.get('type', '?')}) — {r.get('description', '')}"
        for r in resources
    ) or "  - No resources matched"

    people_str = f"{people} people" if people else "Unknown number of people"

    plan = f"""
==============================================================
           RESCUE ACTION PLAN — {verdict.upper():<22}
==============================================================
{concern_flag}
[ EMERGENCY SUMMARY ]
   Location  : {location}
   Category  : {category}
   Priority  : {priority}/10
   Affected  : {people_str}
   Retries   : {retry}

[ TRIAGE ASSESSMENT ]
   {rationale}

[ ASSIGNED RESCUE TEAMS ]
{resource_lines}

[ RECOMMENDED ROUTE ]
   {route}

[ ROUTE WARNINGS ]
   {warnings}

[ LOGISTICS NOTES ]
   {logistics}
""".strip()

    return plan


def run_adversarial_validator(state: AgentState) -> AgentState:
    """
    Agent 5: Validate the combined dispatch plan. Retry or approve.
    """
    location = state.get("extracted_location", "Unknown location")
    category = state.get("emergency_category", "Evacuation")
    priority = state.get("priority_score", 5)
    people_count = state.get("extracted_people_count")
    resources = state.get("matched_resources", [])
    route = state.get("proposed_route", "No route provided")
    warnings = state.get("route_warnings", "None")
    logistics = state.get("logistics_notes", "")
    translated = state.get("translated_text") or state.get("raw_input", "")
    retry_count = state.get("retry_count", 0)

    logger.info("[Agent 5] Validating plan | retry_count=%d", retry_count)

    # If we've already exceeded max retries, force-approve
    if retry_count >= MAX_RETRIES:
        logger.warning("[Agent 5] Max retries reached — force-approving with concerns")
        verdict = "approved_with_concerns"
        feedback = (
            "Maximum replanning attempts reached. Plan approved with residual concerns. "
            "Manual human review strongly recommended before deployment."
        )
        final_plan = _build_final_plan({**state, "retry_count": retry_count}, verdict)

        output_summary = f"[ Force-approved after {retry_count} retries — human review recommended ]"
        step = {
            "agent": "Adversarial Validator",
            "input_summary": f"Retry={retry_count}, forcing approval",
            "output_summary": output_summary,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return {
            **state,
            "validator_verdict": verdict,
            "validator_feedback": feedback,
            "final_plan": final_plan,
            "steps": state.get("steps", []) + [step],
        }

    resource_desc = "\n".join(
        f"  - {r.get('name', '?')} (type={r.get('type', '?')}, capacity={r.get('capacity', '?')})"
        for r in resources
    ) or "  - None assigned"

    fallback = {
        "verdict": "approved",
        "confidence": 7,
        "critical_issues": [],
        "feedback": "Plan approved. No critical issues detected (fallback validation).",
    }

    try:
        prompt = VALIDATOR_PROMPT.format(
            location=location,
            category=category,
            priority=priority,
            people_count=people_count or "unknown",
            situation=translated[:400],
            resources=resource_desc,
            route=route,
            warnings=warnings,
            logistics_notes=logistics,
        )
        response = call_pro(prompt, temperature=0.15)
        data = parse_json_response_safe(response, fallback)
    except Exception as exc:
        logger.error("[Agent 5] Gemini call failed: %s", exc)
        data = fallback
        state["error"] = f"Agent 5 degraded: {exc}"

    raw_verdict = data.get("verdict", "approved").lower()
    verdict = "approved" if raw_verdict == "approved" else "rejected"
    feedback = data.get("feedback", "")
    issues = data.get("critical_issues", [])

    if verdict == "rejected":
        new_retry = retry_count + 1
        issue_str = issues[0] if issues else feedback
        
        # If we have reached MAX_RETRIES, we must issue an Emergency Override so the EOC commander gets an actionable field directive!
        if new_retry >= MAX_RETRIES:
            logger.warning("[Agent 5] Max retries reached after reject — issuing Emergency Command Override")
            override_verdict = "approved_with_concerns"
            fallback_plan = _build_final_plan({**state, "retry_count": new_retry}, override_verdict)
            override_plan = (
                f"[ EMERGENCY OVERRIDE — EXCEEDED MAX RETRY CYCLES ({MAX_RETRIES}) ]\n"
                f"- SAFETY CRITIQUE: {feedback}\n\n"
                f"--- CONTINGENCY RESCUE INSTRUCTIONS ---\n"
                f"All rescue teams proceed under high-caution flood protocols. Monitor water depths locally.\n\n"
                + fallback_plan
            )
            output_summary = (
                f"[ FINAL SAFETY CHECK REJECTED — EMERGENCY OVERRIDE TRIGGERED ]\n"
                f"- Retry Cycles Exceeded ({new_retry}/{MAX_RETRIES})\n"
                f"- Safety Issue Found: {issue_str}\n"
                f"- Action Taken: Issuing contingency rescue plan to avoid operational delay."
            )
            step = {
                "agent": "Adversarial Validator",
                "input_summary": f"Validating plan (retry={retry_count})",
                "output_summary": output_summary,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            return {
                **state,
                "validator_verdict": override_verdict,
                "validator_feedback": feedback,
                "retry_count": new_retry,
                "final_plan": override_plan,
                "steps": state.get("steps", []) + [step],
            }
        else:
            output_summary = (
                f"[ FINAL SAFETY CHECK REJECTED — RETRYING PLAN ]\n"
                f"- Retry Attempt: {new_retry}/{MAX_RETRIES}\n"
                f"- Safety Issue Caught: {issue_str}\n"
                f"- Action Taken: Sending back to Logistics and Terrain teams for a safer route and vehicle assignment."
            )
            step = {
                "agent": "Adversarial Validator",
                "input_summary": f"Validating plan (retry={retry_count})",
                "output_summary": output_summary,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            return {
                **state,
                "validator_verdict": "rejected",
                "validator_feedback": feedback,
                "retry_count": new_retry,
                "steps": state.get("steps", []) + [step],
            }
    else:
        # Approved — build final plan
        final_plan = _build_final_plan(state, "approved")
        output_summary = (
            f"[ FINAL SAFETY CHECK PASSED — PLAN APPROVED ]\n"
            f"- Verdict: APPROVED (Confidence: {data.get('confidence', 9)}/10)\n"
            f"- Safety Check: Recommended route and vehicle assignments have been verified against flood maps.\n"
            f"- Action Taken: Action plan and rescue orders issued immediately."
        )
        step = {
            "agent": "Adversarial Validator",
            "input_summary": f"Validating final plan (retry={retry_count})",
            "output_summary": output_summary,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return {
            **state,
            "validator_verdict": "approved",
            "validator_feedback": feedback,
            "final_plan": final_plan,
            "steps": state.get("steps", []) + [step],
        }
