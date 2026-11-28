"""
Caliper: Universal Sewing Machine Setup & Calibration Agent
Localhost Web Application (FastAPI & Uvicorn)

Milestone I Working Prototype
Aesthetic Craft-Inspired Atelier UI with Tactile Rotary Dials & Rolling Yarn Loader
"""

import os
import sys
import json
import math
import re
from typing import Optional, Dict, Any, List
from pydantic import BaseModel
from fastapi import FastAPI, Request
from caliper.studio import draft_pattern, lookup_fabric, estimate_yardage
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import uvicorn

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except ImportError:
    pass

from caliper.hardware_db import list_all_machines, get_machine, load_machines
from caliper.agent import run_agent, extract_dial_settings
from caliper.guardrails import evaluate_input, MAX_INPUT_LENGTH

# Pre-load the 50-machine hardware database
load_machines()

app = FastAPI(title="Caliper: Sewing Machine Calibration Companion")

# Mount static directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

templates = Jinja2Templates(directory=TEMPLATES_DIR)

class CalibrateRequest(BaseModel):
    message: str
    machine_id: Optional[str] = "brother_sm3701"
    provider: Optional[str] = "auto"
    api_key: Optional[str] = ""
    history: Optional[List[Dict[str, str]]] = []
    current_dials: Optional[Dict[str, Any]] = None

@app.get("/assets/caliper_logo.png")
async def get_logo():
    logo_path = os.path.join(ASSETS_DIR, "caliper_logo.png")
    if os.path.exists(logo_path):
        return FileResponse(logo_path, media_type="image/png")
    return JSONResponse(status_code=404, content={"error": "Logo not found"})

@app.get("/assets/caliper_logo.svg")
async def get_logo_svg():
    logo_path = os.path.join(ASSETS_DIR, "caliper_logo.svg")
    if os.path.exists(logo_path):
        return FileResponse(logo_path, media_type="image/svg+xml")
    return JSONResponse(status_code=404, content={"error": "Logo not found"})

INDEX_FILE = os.path.join(TEMPLATES_DIR, "index.html")

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/api/machines")
async def get_all_machines():
    """Return all 50 verified sewing machine hardware profiles."""
    machines = list_all_machines()
    return {"count": len(machines), "machines": machines}

@app.get("/api/machine/{machine_id}")
async def get_machine_specs(machine_id: str):
    """Return hardware specifications for a specific sewing machine."""
    specs = get_machine(machine_id)
    if not specs:
        return JSONResponse(status_code=404, content={"error": f"Machine '{machine_id}' not found"})
    return specs

@app.post("/api/calibrate")
def run_calibration(req: CalibrateRequest):
    """Run Caliper Agent with multi-provider routing and return reasoning trace + dial values."""
    query = req.message.strip()
    if not query:
        return JSONResponse(status_code=400, content={"error": "Message cannot be empty"})

    if req.history and (len(req.history) > 6 or any(t.get("role") not in ("user", "assistant") or len(t.get("content", "")) > 8000 for t in req.history)):
        return JSONResponse(status_code=400, content={"error":"Invalid conversation history"})
    if req.current_dials:
        req.current_dials = {k:v for k,v in req.current_dials.items() if k in ("tension","length","width","stitch_length","stitch_width") and type(v) in (int,float) and math.isfinite(v) and 0 <= v <= 20}
    # Attach machine context if not in query
    specs = get_machine(req.machine_id or "brother_sm3701") or {}
    if not specs or specs.get("machine_id") != (req.machine_id or "brother_sm3701"):
        return JSONResponse(status_code=400, content={"error":"Select a supported machine."})
    machine_name = f"{specs.get('brand', '')} {specs.get('model_name', '')}".strip()

    # Pre-flight input evaluation on raw query and history user turns BEFORE appending machine context
    guardrail_decision = evaluate_input(query)
    if guardrail_decision.allowed and req.history:
        for turn in req.history:
            if isinstance(turn, dict) and turn.get("role") == "user":
                h_content = (turn.get("content") or "").strip()
                if h_content:
                    h_dec = evaluate_input(h_content)
                    if not h_dec.allowed:
                        guardrail_decision = h_dec
                        break
    if not guardrail_decision.allowed:
        dials = {
            "tension": specs.get("tension_default", 4.0),
            "stitch_length": 2.5,
            "stitch_width": 0.0,
            "needle": "Default / Baseline",
            "foot": "Standard Presser Foot",
            "stitch_type": "Straight",
        }
        safety = {
            "severity": "WARNING",
            "message": "Request blocked by Caliper security & safety guardrails.",
        }
        return {
            "final_answer": guardrail_decision.refusal_message,
            "trace": [{
                "step": 1,
                "thought": f"Guardrail intercepted {guardrail_decision.category}: {guardrail_decision.reason}",
                "tool_name": "guardrail_check",
                "tool_args": {"category": guardrail_decision.category},
                "observation": "BLOCKED",
                "answer": guardrail_decision.refusal_message,
            }],
            "dials": None,
            "safety": safety,
            "stopped_reason": "blocked_by_guardrail",
            "machine_specs": specs,
            "provider": "none",
            "artifacts": [],
        }

    # Safely attach machine context if not already in query without exceeding MAX_INPUT_LENGTH
    brand_keywords = ["brother", "singer", "janome", "juki", "bernette", "baby lock"]
    machine_suffix = f" on my {machine_name}" if machine_name else ""
    if machine_suffix and not any(k in query.lower() for k in brand_keywords):
        if len(query) + len(machine_suffix) <= MAX_INPUT_LENGTH:
            query_with_context = f"{query}{machine_suffix}"
        else:
            query_with_context = query
    else:
        query_with_context = query

    # Provider and model resolution
    engine_provider = "auto"
    engine_model = None

    p = (req.provider or "auto").lower()
    if "gemini" in p:
        engine_provider = "gemini"
    elif "deterministic" in p:
        engine_provider = "deterministic"
    elif "llama" in p:
        engine_provider = "ollama"
        engine_model = "llama3.1:latest"
    elif "qwen" in p:
        engine_provider = "ollama"
        engine_model = "qwen2.5:0.5b"
    else:
        engine_provider = "auto"

    api_key_clean = req.api_key.strip() if req.api_key and req.api_key.strip() else None

    # Execute Caliper Agent with strict MAX_STEPS = 6 guard and clean api_key
    result = run_agent(
        goal=query_with_context,
        provider=engine_provider,
        model=engine_model,
        max_steps=6,
        machine_override=req.machine_id,
        api_key=api_key_clean,
        history=req.history,
        current_dials=req.current_dials,
    )

    # Intercept guardrail rejections with safe baseline dials and warning status
    if result.stopped_reason == "blocked_by_guardrail":
        dials = {
            "tension": specs.get("tension_default", 4.0),
            "stitch_length": 2.5,
            "stitch_width": 0.0,
            "needle": "Default / Baseline",
            "foot": "Standard Presser Foot",
            "stitch_type": "Straight",
        }
        safety = {
            "severity": "WARNING",
            "message": "Request blocked by Caliper security & safety guardrails.",
        }
        return {
            "final_answer": result.final_answer,
            "trace": result.trace,
            "dials": None,
            "safety": safety,
            "stopped_reason": result.stopped_reason,
            "machine_specs": specs,
            "provider": "none",
            "artifacts": [],
        }

    # If clarifying question needed, preserve current dial positions
    if result.stopped_reason == "needs_clarification":
        curr = req.current_dials or {}
        dials = {
            "tension": curr.get("tension") if curr.get("tension") is not None else specs.get("tension_default", 4.0),
            "stitch_length": curr.get("length") if curr.get("length") is not None else curr.get("stitch_length", 2.5),
            "stitch_width": curr.get("width") if curr.get("width") is not None else curr.get("stitch_width", 0.0),
            "needle": curr.get("needle") or "Current Needle",
            "foot": curr.get("foot") or "Current Presser Foot",
            "stitch_type": curr.get("stitch_type") or "Current Stitch",
        }
        safety = {
            "severity": "UNVERIFIED",
            "message": "Awaiting fabric and setup clarification before adjusting dials.",
        }
        return {
            "final_answer": result.final_answer,
            "trace": result.trace,
            "dials": None,
            "safety": safety,
            "stopped_reason": result.stopped_reason,
            "machine_specs": specs,
            "provider": result.provider,
            "artifacts": [],
        }

    # Only tool observations, never generated prose, drive proposed settings.
    proposals = [step for step in result.trace if step.get("tool_name") in ("calculate_fabric_calibration", "diagnose_stitch_defect") and str(step.get("observation", "")).startswith(("CALIBRATION RECOMMENDATIONS", "DEFECT DIAGNOSTIC"))]
    # Restrict parsing to canonical tool output fields, not echoed user text or narrative.
    canonical = "\n".join(line for line in str(proposals[-1]["observation"]).splitlines() if re.match(r"^- (Upper Tension Dial|Stitch Length|Stitch Width|Stitch Type|Needle Recommendation|Presser Foot):", line)) if proposals else ""
    dials = extract_dial_settings(canonical) if canonical else None
    if result.stopped_reason not in ("completed",) and not result.stopped_reason.startswith("fallback_executed"):
        dials = None
    selected = result.machine_context or specs
    if proposals:
        named = proposals[-1].get("tool_args",{}).get("machine_query")
        matched = get_machine(named) if named else None
        if not matched or matched.get("machine_id") != selected.get("machine_id"):
            dials = None
    if dials:
        for field, low, high in (("tension","tension_min","tension_max"),("stitch_length","stitch_length_min_mm","stitch_length_max_mm"),("stitch_width","stitch_width_min_mm","stitch_width_max_mm")):
            val = dials.get(field)
            if val is None or not selected.get(low,0) <= val <= selected.get(high,0):
                dials = None
                break
    safety = {"severity":"UNVERIFIED", "message":"Recommendations are starting points; test on matching scrap fabric."}
    for step in result.trace:
        obs = str(step.get("observation") or "")
        if "[CRITICAL]" in obs:
            safety = {"severity":"CRITICAL","message":"Stop and resolve the reported hazard before sewing."}
            dials = None
            break
        if "[WARNING]" in obs:
            safety = {"severity":"WARNING","message":"Review the reported compatibility warning before sewing."}
            dials = None
    artifacts = []
    for step in result.trace:
        if step.get("tool_name") in ("draft_pattern","lookup_fabric","estimate_yardage"):
            try:
                artifact = json.loads(step["observation"])
                if isinstance(artifact, dict) and artifact.get("kind") in ("pattern","fabric","yardage"):
                    artifacts.append(artifact)
            except (ValueError, TypeError, KeyError):
                pass
    from caliper.guardrails import sanitize_output
    def scrub(value):
        if isinstance(value, str):
            value = sanitize_output(value)
            for secret in (api_key_clean, os.environ.get("GEMINI_API_KEY")):
                if secret: value = value.replace(secret, "[REDACTED]")
        elif isinstance(value, list): value = [scrub(v) for v in value]
        elif isinstance(value, dict): value = {k:scrub(v) for k,v in value.items()}
        return value
    return scrub({"final_answer":result.final_answer,"trace":result.trace,"dials":dials,"safety":safety,"stopped_reason":result.stopped_reason,"machine_specs":selected,"provider":result.provider,"artifacts":artifacts})

class PatternRequest(BaseModel):
    waist: float
    length: float
    fullness: str
    ease: float
    seam_allowance: float
    hem_allowance: float
    unit: str

@app.post("/api/pattern")
def pattern(req: PatternRequest):
    try:
        return json.loads(draft_pattern(**req.model_dump()))
    except (ValueError, TypeError):
        return JSONResponse(status_code=422, content={"error":"Check measurements, units and allowances."})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    host = os.environ.get("HOST", "0.0.0.0" if (os.environ.get("LAN") or os.environ.get("RENDER") or "PORT" in os.environ) else "127.0.0.1")
    print(f"[Caliper] Starting Caliper Atelier Web Application on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="info")
