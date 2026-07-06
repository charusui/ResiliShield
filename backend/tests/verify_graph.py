"""Verify LangGraph pipeline compiles correctly (no API key needed)."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.agents.graph import build_graph

graph = build_graph()
print(f"OK LangGraph compiled: {type(graph).__name__}")
print(f"OK Nodes: {list(graph.nodes.keys())}")
print("\nGraph structure verified!")
