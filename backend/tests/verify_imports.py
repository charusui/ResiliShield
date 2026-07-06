"""Quick import and logic verification script (no API key needed)."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def test_imports():
    from app.agents.state import AgentState
    print("OK state.py imports")

    from app.utils.gemini_client import parse_json_response_safe
    print("OK gemini_client.py imports")

    # Test JSON parsing without API key
    result = parse_json_response_safe('```json\n{"test": 123}\n```', {"test": 0})
    assert result["test"] == 123, f"Expected 123, got {result}"
    print("OK JSON parsing (fenced markdown)")

    result2 = parse_json_response_safe("garbage text with no json", {"fallback": True})
    assert result2.get("fallback") is True
    print("OK JSON fallback works")

    from app.agents.logistics_director import _haversine, _load_inventory
    d = _haversine(14.5995, 120.9842, 14.6507, 121.1029)
    print(f"OK Haversine: Manila to Marikina = {d:.1f} km")
    assert 12 < d < 18, f"Expected ~14km, got {d}"

    inv = _load_inventory()
    print(f"OK Inventory loaded: {len(inv)} units")
    assert len(inv) == 10

    from app.agents.signal_interceptor import _fuzzy_latlon
    lat, lon = _fuzzy_latlon("flooding in Marikina River area")
    print(f"OK Fuzzy geocode: Marikina = ({lat}, {lon})")
    assert lat is not None

    print("\nAll imports and unit logic verified!")

if __name__ == "__main__":
    test_imports()
