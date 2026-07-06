"""
test_pipeline.py — Phase 3 standalone pipeline test.

Run from backend/ directory:
    python tests/test_pipeline.py

Runs the full 5-agent LangGraph pipeline against 3 sample messages and
prints the full state trace including all agent steps.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

from app.utils.gemini_client import init_gemini
from app.agents.graph import run_pipeline

SAMPLE_MESSAGES = [
    {
        "name": "Tagalog Flood Emergency",
        "message": (
            "Tulong! Baha na sa aming barangay sa Marikina. "
            "Halos 50 tao ang naiipit sa bubong ng kanilang mga bahay. "
            "Kailangan namin ng bangka at rescue team agad!"
        ),
    },
    {
        "name": "English Medical Emergency",
        "message": (
            "URGENT: Multiple casualties at Pasig City near Ortigas area. "
            "Building collapse, at least 15 injured. Need ambulances and "
            "medical teams immediately. Location: Shaw Boulevard corner EDSA."
        ),
    },
    {
        "name": "Mixed Supply Emergency",
        "message": (
            "Makati evacuation center at full capacity. Over 200 displaced "
            "families need food, water, and medicine. Especially need infant "
            "formula and dialysis supplies. Contact: Barangay Poblacion."
        ),
    },
]


def print_state_trace(name: str, state: dict):
    print(f"\n{'#'*70}")
    print(f"  SCENARIO: {name}")
    print('#'*70)

    print(f"\n📥 INPUT: {state.get('raw_input', '')[:120]}...")
    print(f"🌐 Language: {state.get('detected_language')}")
    print(f"📍 Location: {state.get('extracted_location')} "
          f"(lat={state.get('extracted_lat')}, lon={state.get('extracted_lon')})")
    print(f"👥 People:   {state.get('extracted_people_count')}")
    print(f"⚡ Urgency:  {state.get('urgency_keyword')}")

    print(f"\n🚨 Category: {state.get('emergency_category')}")
    print(f"🔢 Priority: {state.get('priority_score')}/10")
    print(f"📋 Rationale: {state.get('triage_rationale', '')[:200]}")

    resources = state.get("matched_resources", [])
    print(f"\n🚒 Resources ({len(resources)}):")
    for r in resources:
        print(f"   • {r.get('name')} [{r.get('type')}] cap={r.get('capacity')}")

    print(f"\n🗺️  Route: {state.get('proposed_route', '')[:200]}")
    print(f"⚠️  Warnings: {state.get('route_warnings', '')[:200]}")

    print(f"\n🔍 Validator: {state.get('validator_verdict')} (retries={state.get('retry_count', 0)})")
    if state.get("validator_feedback"):
        print(f"   Feedback: {state.get('validator_feedback', '')[:200]}")

    print(f"\n📊 AGENT STEP LOG ({len(state.get('steps', []))} steps):")
    for i, step in enumerate(state.get("steps", []), 1):
        print(f"   [{i}] {step['agent']}")
        print(f"       IN:  {step['input_summary'][:80]}")
        print(f"       OUT: {step['output_summary'][:100]}")
        print(f"       TS:  {step['timestamp']}")

    if state.get("error"):
        print(f"\n⚠️  DEGRADED — error: {state['error']}")

    print(f"\n{'─'*70}")
    print("FINAL DISPATCH PLAN:")
    print('─'*70)
    print(state.get("final_plan", "No plan generated"))


if __name__ == "__main__":
    print("\n🛡️  ResiliShield — Pipeline Test Suite")
    print("========================================")

    try:
        init_gemini()
        print("✅ Gemini initialized\n")
    except RuntimeError as e:
        print(f"❌ {e}")
        sys.exit(1)

    for scenario in SAMPLE_MESSAGES:
        try:
            print(f"\n⏳ Running: {scenario['name']}...")
            state = run_pipeline(scenario["message"])
            print_state_trace(scenario["name"], state)
        except Exception as e:
            print(f"❌ Pipeline failed for '{scenario['name']}': {e}")
            import traceback
            traceback.print_exc()

    print("\n\n✅ Pipeline test complete")
