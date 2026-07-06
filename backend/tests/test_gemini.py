"""
test_gemini.py — Phase 2 standalone Gemini sanity test.

Run from backend/ directory:
    python tests/test_gemini.py

Checks that the API key is set, both models respond, and JSON parsing works.
"""

import os
import sys

# Allow running from backend/ directory
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

from app.utils.gemini_client import init_gemini, call_flash, call_pro, parse_json_response_safe

def sep(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)


def test_flash():
    sep("Test 1: Gemini Flash — Simple response")
    result = call_flash("Say 'ResiliShield online' and nothing else.", temperature=0.0)
    print(f"Response: {result.strip()}")
    assert result.strip(), "Empty response"
    print("✅ PASS")


def test_pro():
    sep("Test 2: Gemini Pro — Reasoning response")
    result = call_pro(
        "What is 7 + 8? Reply with ONLY the number.",
        temperature=0.0,
    )
    print(f"Response: {result.strip()}")
    assert "15" in result, f"Expected '15' in response, got: {result}"
    print("✅ PASS")


def test_json_parsing():
    sep("Test 3: Defensive JSON parsing")

    # Simulate a response with markdown fences (common LLM behavior)
    wrapped = '```json\n{"status": "ok", "value": 42}\n```'
    result = parse_json_response_safe(wrapped, {"status": "fallback"})
    print(f"Parsed from fenced markdown: {result}")
    assert result.get("status") == "ok", f"Expected 'ok', got: {result}"
    print("✅ PASS (fenced markdown)")

    # Simulate prose + JSON
    prose = 'Here is the JSON you requested: {"status": "embedded", "code": 99} Hope that helps!'
    result2 = parse_json_response_safe(prose, {"status": "fallback"})
    print(f"Parsed from embedded prose: {result2}")
    assert result2.get("status") == "embedded", f"Expected 'embedded', got: {result2}"
    print("✅ PASS (embedded in prose)")

    # Simulate complete garbage → fallback
    garbage = "I cannot provide a JSON response at this time."
    result3 = parse_json_response_safe(garbage, {"status": "fallback"})
    print(f"Parsed from garbage (expected fallback): {result3}")
    assert result3.get("status") == "fallback"
    print("✅ PASS (fallback used)")


def test_translation():
    sep("Test 4: Tagalog emergency translation (Flash)")
    prompt = """Translate this Tagalog distress message to English and extract the location.
Respond ONLY with JSON: {"translation": "...", "location": "..."}

Message: "Tulong! Baha na sa Marikina. Halos 30 pamilya ang naiipit!"
"""
    result = call_flash(prompt, temperature=0.1)
    data = parse_json_response_safe(result, {"translation": "", "location": ""})
    print(f"Translation: {data.get('translation')}")
    print(f"Location: {data.get('location')}")
    assert "marikina" in data.get("location", "").lower() or "marikina" in data.get("translation", "").lower(), \
        "Expected Marikina in output"
    print("✅ PASS")


if __name__ == "__main__":
    print("\n🧪 ResiliShield — Gemini Client Test Suite")
    print("==========================================")

    try:
        init_gemini()
        print("✅ Gemini initialized")
    except RuntimeError as e:
        print(f"❌ {e}")
        sys.exit(1)

    passed = 0
    failed = 0
    for test_fn in [test_flash, test_pro, test_json_parsing, test_translation]:
        try:
            test_fn()
            passed += 1
        except Exception as e:
            print(f"❌ FAIL: {e}")
            failed += 1

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed")
    print('='*60)
    sys.exit(0 if failed == 0 else 1)
