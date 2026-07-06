"""
main.py — FastAPI application entry point for ResiliShield backend.

Endpoints:
  POST /api/dispatch   — Run the 5-agent pipeline on a distress message
  GET  /api/health     — Health check (Gemini key presence + reachability)
  GET  /api/inventory  — Return the current mock resource inventory
"""

import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Bootstrap: load .env and initialize Gemini before anything else
# ---------------------------------------------------------------------------

from dotenv import load_dotenv

load_dotenv()  # Loads backend/.env if present

# Configure logging early
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

from app.utils.gemini_client import init_gemini, is_initialized, call_flash
from app.agents.graph import run_pipeline, get_graph

# ---------------------------------------------------------------------------
# Lifespan: startup / shutdown
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        init_gemini()
        logger.info("[OK] Gemini client initialized successfully")
    except RuntimeError as exc:
        # Print a clear, human-readable error and exit — not a stack trace
        print("\n" + "=" * 70, file=sys.stderr)
        print(str(exc), file=sys.stderr)
        print("=" * 70 + "\n", file=sys.stderr)
        sys.exit(1)

    # Pre-build the graph (validates agent imports)
    get_graph()
    logger.info("[OK] LangGraph pipeline compiled and ready")

    yield  # App runs here

    # Shutdown (nothing to clean up for this MVP)
    logger.info("ResiliShield backend shutting down")


# ---------------------------------------------------------------------------
# App initialization
# ---------------------------------------------------------------------------

app = FastAPI(
    title="ResiliShield API",
    description="Multi-agent tactical command platform for Emergency Operations Center (EOC) & Computer-Aided Dispatch (CAD)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow the Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------


class DispatchRequest(BaseModel):
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Tulong! Baha na sa aming barangay sa Marikina. Halos 50 tao ang naiipit sa bubong ng kanilang mga bahay."
            }
        }


class AgentStepResponse(BaseModel):
    agent: str
    input_summary: str
    output_summary: str
    timestamp: str


class DispatchResponse(BaseModel):
    status: str                          # "success" | "degraded"
    final_plan: Optional[str]
    validator_verdict: Optional[str]
    emergency_category: Optional[str]
    priority_score: Optional[int]
    extracted_location: Optional[str]
    extracted_lat: Optional[float]
    extracted_lon: Optional[float]
    matched_resources: Optional[list]
    proposed_route: Optional[str]
    route_warnings: Optional[str]
    steps: list[AgentStepResponse]
    retry_count: int
    error: Optional[str]
    processed_at: str


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/api/health")
async def health_check():
    """
    Health endpoint — reports Gemini key status and basic reachability.
    """
    key_present = bool(os.getenv("GEMINI_API_KEY", "").strip())
    initialized = is_initialized()

    # Quick reachability ping — ask Gemini a trivial question
    gemini_reachable = False
    gemini_error: Optional[str] = None
    if initialized:
        try:
            result = call_flash("Reply with the single word: OK", temperature=0.0)
            gemini_reachable = "ok" in result.lower()
        except Exception as exc:
            gemini_error = str(exc)

    return {
        "status": "healthy" if gemini_reachable else "degraded",
        "gemini_key_present": key_present,
        "gemini_initialized": initialized,
        "gemini_reachable": gemini_reachable,
        "gemini_error": gemini_error,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }


@app.get("/api/inventory")
async def get_inventory():
    """
    Return the mock resource inventory.
    """
    data_path = Path(__file__).parent / "data" / "inventory.json"
    try:
        with open(data_path, "r", encoding="utf-8") as f:
            inventory = json.load(f)
        return {"resources": inventory, "count": len(inventory)}
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Inventory file not found")


@app.post("/api/dispatch", response_model=DispatchResponse)
async def dispatch(request: DispatchRequest):
    """
    Accept a raw distress message, run the 5-agent LangGraph pipeline,
    and return the final validated dispatch plan with agent step log.
    """
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(message) > 2000:
        raise HTTPException(status_code=400, detail="Message too long (max 2000 chars)")

    logger.info("Dispatch request received: %s", message[:100])

    try:
        final_state = run_pipeline(message)
    except Exception as exc:
        logger.exception("Pipeline execution failed: %s", exc)
        # Return a degraded response rather than a 500 crash
        return DispatchResponse(
            status="degraded",
            final_plan=f"⚠️ SYSTEM ERROR — Pipeline failed: {exc}\nManual intervention required.",
            validator_verdict="error",
            emergency_category=None,
            priority_score=None,
            extracted_location=None,
            extracted_lat=None,
            extracted_lon=None,
            matched_resources=[],
            proposed_route=None,
            route_warnings=None,
            steps=[],
            retry_count=0,
            error=str(exc),
            processed_at=datetime.now(timezone.utc).isoformat(),
        )

    steps_response = [
        AgentStepResponse(**s) for s in final_state.get("steps", [])
    ]

    return DispatchResponse(
        status="degraded" if final_state.get("error") else "success",
        final_plan=final_state.get("final_plan"),
        validator_verdict=final_state.get("validator_verdict"),
        emergency_category=final_state.get("emergency_category"),
        priority_score=final_state.get("priority_score"),
        extracted_location=final_state.get("extracted_location"),
        extracted_lat=final_state.get("extracted_lat"),
        extracted_lon=final_state.get("extracted_lon"),
        matched_resources=final_state.get("matched_resources", []),
        proposed_route=final_state.get("proposed_route"),
        route_warnings=final_state.get("route_warnings"),
        steps=steps_response,
        retry_count=final_state.get("retry_count", 0),
        error=final_state.get("error"),
        processed_at=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# Dev entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=True,
        log_level="info",
    )
