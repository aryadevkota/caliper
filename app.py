"""Caliper HTTP boundary: typed sewing results, bounded execution and streamed activity."""
from __future__ import annotations
import asyncio
import json
import logging
import math
import os
import re
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, Queue
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError
from dotenv import load_dotenv
from caliper.hardware_db import list_all_machines, get_machine, load_machines
from caliper.agent import run_agent
from caliper.guardrails import evaluate_input, MAX_INPUT_LENGTH, sanitize_output
from caliper.contracts import DialProposal, ToolText, Safety, Artifact, artifact_adapter
from caliper.events import activity_sink, cancel_event, checkpoint, AgentCancelled
from caliper.studio import draft_pattern, estimate_yardage, lookup_fabric
from caliper.pattern_engine import catalog_data, draft_garment_pattern
from caliper.fabric_search import analyze_custom_fabric, catalog_photo, local_catalog, search_fabric_web, validate_fabric_query
from caliper.swatch_render import render_swatch_svg
from caliper.tools import TOOLS, verify_safety_constraints

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / '.env')
load_machines()
app = FastAPI(title='Caliper Sewing Companion', version='2.0.0')
app.mount('/static', StaticFiles(directory=BASE/'static'), name='static')
log = logging.getLogger('caliper.api')

@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, _exc: RequestValidationError):
    # Pydantic's default error detail can echo request inputs, including keys.
    return JSONResponse(status_code=422, content={'error':'Invalid request fields or measurements.'})

class RequestModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Turn(RequestModel):
    role: Literal['user','assistant']
    content: str = Field(max_length=8000)

class CalibrateRequest(RequestModel):
    message: str = Field(max_length=12000)
    machine_id: str | None = Field(default='brother_sm3701', max_length=160)
    provider: str | None = Field(default='auto', max_length=40)
    api_key: str | None = Field(default='', max_length=400)
    history: list[Turn] | None = Field(default_factory=list, max_length=6)
    current_dials: dict[str, Any] | None = None

class PatternRequest(RequestModel):
    waist: FiniteFloat
    length: FiniteFloat
    fullness: Literal['quarter','half','full']
    ease: FiniteFloat
    seam_allowance: FiniteFloat
    hem_allowance: FiniteFloat
    unit: Literal['cm','in']

class YardageRequest(RequestModel):
    pattern_width: FiniteFloat
    pattern_height: FiniteFloat
    fabric_width: FiniteFloat
    pieces: int = Field(ge=1,le=20,strict=True)
    unit: Literal['cm','in']

class FabricRequest(RequestModel):
    fabric: str = Field(min_length=1,max_length=100)

class AgentResponse(BaseModel):
    final_answer: str
    trace: list[dict[str, Any]]
    dials: DialProposal | None
    safety: Safety
    stopped_reason: str
    machine_specs: dict[str, Any]
    provider: str
    artifacts: list[Artifact]

@app.get('/assets/Logo/Caliper Logo.svg')
def logo_svg():
    return FileResponse(BASE/'assets/Logo/Caliper Logo.svg', media_type='image/svg+xml')

@app.get('/assets/Logo/Caliper Logo.png')
def logo_png():
    return FileResponse(BASE/'assets/Logo/Caliper Logo.png', media_type='image/png')

app.mount('/assets', StaticFiles(directory=BASE/'assets'), name='assets')

@app.get('/', response_class=HTMLResponse)
def serve_index():
    built = BASE/'static/app/index.html'
    if built.is_file():
        return FileResponse(built, headers={'Cache-Control':'no-cache'})
    return HTMLResponse('<h1>Caliper frontend has not been built</h1><p>Run npm ci --prefix frontend and npm run build --prefix frontend, then reload.</p>', status_code=503)

@app.get('/api/health')
def health():
    return {'status':'ok','frontend_built':(BASE/'static/app/index.html').is_file(),
            'commit':os.getenv('RENDER_GIT_COMMIT','local'),'machines':len(list_all_machines())}

@app.get('/api/machines')
def machines():
    records=list_all_machines()
    return {'count':len(records),'machines':records}

@app.get('/api/machine/{machine_id}')
def machine(machine_id: str):
    specs=get_machine(machine_id)
    if not specs or specs['machine_id']!=machine_id:
        raise HTTPException(404,'Machine not found')
    return specs

@app.get('/api/providers')
def providers():
    return {'gemini_configured':bool(os.getenv('GEMINI_API_KEY')),
            'local_ollama':not bool(os.getenv('RENDER'))}


def _safe_activity(trace):
    # Public API reports tool identity/status, not raw chain-of-thought or arguments.
    result=[]
    for item in trace:
        name=item.get('tool_name')
        if name not in TOOLS and name!='guardrail_check': continue
        obs=str(item.get('observation') or '')
        status='rejected' if name=='guardrail_check' or obs.startswith(('SECURITY BLOCKED','Invalid or missing','Expected ')) else 'failed' if obs.startswith(('ERROR','MachineNotFound')) else 'completed'
        result.append({'step':len(result)+1,'tool_name':name,'status':status})
    return result


def _scrub(value, secrets):
    if isinstance(value,str):
        value=sanitize_output(value)
        for secret in secrets:
            if secret: value=value.replace(secret,'[REDACTED]')
        return value
    if isinstance(value, list): return [_scrub(v,secrets) for v in value]
    if isinstance(value,dict): return {k:_scrub(v,secrets) for k,v in value.items()}
    return value


def _explicit_hazard(query):
    # Independent advisory check for explicitly specified material weight and needle.
    weight=re.search(r'\b(\d+(?:\.\d+)?)\s*(gsm|oz)\b',query,re.I)
    needle=re.search(r'\b(\d{2,3})\s*/\s*\d{1,2}\s*(?:\w+\s+)?needle\b',query,re.I)
    if weight and needle:
        gsm=float(weight[1])*(33.906 if weight[2].lower()=='oz' else 1)
        eu=int(needle[1])
        if 40<=eu<=160 and 1<=gsm<=2000:
            return verify_safety_constraints(needle_size_eu=eu,fabric_gsm=gsm,fabric_type='User-reported fabric')
    return None


def run_calibration(req: CalibrateRequest):
    query=req.message.strip()
    if not query: return JSONResponse(status_code=400,content={'error':'Message cannot be empty'})
    specs=get_machine(req.machine_id or 'brother_sm3701')
    if not specs or specs['machine_id']!=(req.machine_id or 'brother_sm3701'):
        return JSONResponse(status_code=400,content={'error':'Select a supported machine.'})
    history=[t.model_dump() for t in req.history or []]
    current={}
    for key,val in (req.current_dials or {}).items():
        canonical={'length':'stitch_length','width':'stitch_width'}.get(key,key)
        bounds={'tension':('tension_min','tension_max'),'stitch_length':('stitch_length_min_mm','stitch_length_max_mm'),'stitch_width':('stitch_width_min_mm','stitch_width_max_mm')}.get(canonical)
        if bounds and type(val) in (int,float) and math.isfinite(val) and specs[bounds[0]]<=val<=specs[bounds[1]]:
            current[{'stitch_length':'length','stitch_width':'width'}.get(canonical,canonical)]=val
    for turn in history:
        if turn['role']=='user':
            hist_gate=evaluate_input(turn['content'].strip())
            if not hist_gate.allowed:
                return AgentResponse(final_answer=hist_gate.refusal_message,trace=[{'step':1,'tool_name':'guardrail_check','status':'rejected'}],dials=None,safety=Safety(severity='WARNING',message='Request blocked by Caliper safety or scope checks.'),stopped_reason='blocked_by_guardrail',machine_specs=specs,provider='none',artifacts=[]).model_dump(mode='json')
    gate=evaluate_input(query.strip())
    if not gate.allowed and gate.category=='out_of_scope' and history:
        last_user=next((t['content'].strip() for t in reversed(history) if t['role']=='user' and t['content'].strip()),'')
        if last_user and len(query.split())<=8 and not re.search(r'\b(poem|recipe|capital|calculus|integral|joke|song|story|code|python|javascript|weather)\b',query,re.I):
            gate=evaluate_input(f'{last_user} {query}'.strip())
    if not gate.allowed:
        return AgentResponse(final_answer=gate.refusal_message,trace=[{'step':1,'tool_name':'guardrail_check','status':'rejected'}],dials=None,safety=Safety(severity='WARNING',message='Request blocked by Caliper safety or scope checks.'),stopped_reason='blocked_by_guardrail',machine_specs=specs,provider='none',artifacts=[]).model_dump(mode='json')
    p=(req.provider or 'auto').lower()
    provider,model={'auto':('auto',None),'gemini':('gemini',None),'deterministic':('deterministic',None),'ollama':('ollama',None),'llama3.1':('ollama','llama3.1:latest'),'qwen2.5':('ollama','qwen2.5:0.5b')}.get(p,(None,None))
    if provider is None:
        return JSONResponse(status_code=400,content={'error':'Unsupported provider.'})
    # A hosted service cannot run the user's laptop Ollama daemon.
    if os.getenv('RENDER') and provider=='ollama':
        return JSONResponse(status_code=400,content={'error':'Ollama is available only when Caliper runs locally.'})
    if os.getenv('RENDER') and provider=='auto' and not (req.api_key or os.getenv('GEMINI_API_KEY')):
        provider='deterministic'
    key=(req.api_key or '').strip() or None
    name=f"{specs['brand']} {specs['model_name']}"
    suffix=f' on my {name}'
    goal=query if re.search(r'\b(brother|singer|janome|juki|bernette|baby lock)\b',query,re.I) or len(query)+len(suffix)>MAX_INPUT_LENGTH else query+suffix
    checkpoint()
    result=run_agent(goal=goal,provider=provider,model=model,max_steps=6,machine_override=specs['machine_id'],api_key=key,history=history,current_dials=current)
    checkpoint()
    safety=Safety(severity='UNVERIFIED',message='Advisory starting points only. Test on matching scrap fabric and follow your machine manual.')
    selected=result.machine_context or specs
    proposal=None
    allowed=result.stopped_reason=='completed' or result.stopped_reason.startswith('fallback_executed')
    trace=result.trace
    candidates=[t['observation'] for t in trace if t.get('tool_name') in ('calculate_fabric_calibration','diagnose_stitch_defect') and isinstance(t.get('observation'),ToolText)]
    if allowed and candidates:
        last=candidates[-1]
        if last.machine_id==selected.get('machine_id')==specs['machine_id']:
            proposal=last.proposal
            if proposal and any(not specs[low]<=getattr(proposal,field)<=specs[high] for field,low,high in [('tension','tension_min','tension_max'),('stitch_length','stitch_length_min_mm','stitch_length_max_mm'),('stitch_width','stitch_width_min_mm','stitch_width_max_mm')]): proposal=None
    observations=[t.get('observation') for t in trace]+[_explicit_hazard(query)]
    for obs in observations:
        if getattr(obs,'safety',None)=='CRITICAL' or '[CRITICAL]' in str(obs):
            safety=Safety(severity='CRITICAL',message='Stop sewing and resolve the reported hazard before proceeding.');break
        if getattr(obs,'safety',None)=='WARNING' or '[WARNING]' in str(obs):
            safety=Safety(severity='WARNING',message='Review the reported compatibility warning before sewing.')
    if safety.severity!='UNVERIFIED' or not allowed: proposal=None
    artifacts=[]
    kinds={'draft_pattern':'pattern','draft_garment_tool':'garment','lookup_fabric':'fabric','estimate_yardage':'yardage'}
    if allowed:
        for step in trace:
            expected=kinds.get(step.get('tool_name'))
            if expected:
                try:
                    a=artifact_adapter.validate_json(step['observation'])
                    if a.kind==expected: artifacts.append(a)
                except (ValueError,TypeError,KeyError,ValidationError): pass
    answer=result.final_answer or 'No complete response was returned. Try a smaller sewing question.'
    if selected.get('machine_id')!=specs['machine_id']:
        answer+='\n\nThe requested machine differs from the selected machine. Select it before reviewing any dial proposal.'
    if safety.severity=='CRITICAL':
        answer='Stop sewing and resolve the reported needle or material hazard before proceeding. Refer to your machine manual.\n\n'+answer
    data=AgentResponse(final_answer=answer,trace=_safe_activity(trace),dials=proposal,safety=safety,stopped_reason=result.stopped_reason,machine_specs=selected,provider=result.provider,artifacts=artifacts).model_dump(mode='json')
    return _scrub(data,(key,os.getenv('GEMINI_API_KEY')))

# In-process protections, deliberately conservative for one free-tier worker.
# Rate limit counts are global rather than trusting user-supplied proxy IP headers.
_slots=threading.BoundedSemaphore(2)
_rate_lock=threading.Lock()
_recent=deque()
_workers=ThreadPoolExecutor(max_workers=2,thread_name_prefix='caliper-agent')

def _reserve():
    if not _slots.acquire(blocking=False): raise HTTPException(429,'Caliper is busy. Try again shortly.',headers={'Retry-After':'10'})
    with _rate_lock:
        now=time.monotonic()
        while _recent and _recent[0]<now-60: _recent.popleft()
        if len(_recent)>=30:
            _slots.release();raise HTTPException(429,'Request limit reached. Try again in a minute.',headers={'Retry-After':'60'})
        _recent.append(now)

@app.post('/api/calibrate',response_model=AgentResponse)
def calibrate_http(req: CalibrateRequest):
    _reserve()
    try: return run_calibration(req)
    finally: _slots.release()

@app.post('/api/agent/stream')
async def stream_agent(req: CalibrateRequest, request: Request):
    _reserve()
    q=Queue();cancel=threading.Event()
    def work():
        e=cancel_event.set(cancel);s=activity_sink.set(q.put)
        try:
            data=run_calibration(req)
            if isinstance(data,JSONResponse):
                q.put({'type':'error','message':json.loads(data.body).get('error','Request rejected')})
            else: q.put({'type':'result','data':data})
        except AgentCancelled: pass
        except Exception:
            log.error('Agent request failed')
            q.put({'type':'error','message':'Agent request failed. Try again or choose offline guidance.'})
        finally:
            activity_sink.reset(s);cancel_event.reset(e);q.put({'type':'done'});_slots.release()
    try: _workers.submit(work)
    except Exception:
        _slots.release();raise
    async def events():
        deadline=time.monotonic()+150
        try:
            yield json.dumps({'type':'status','message':'Request accepted'})+'\n'
            while True:
                if await request.is_disconnected(): break
                if time.monotonic()>deadline:
                    yield json.dumps({'type':'error','message':'Request timed out; try a smaller question.'})+'\n';break
                try: event=q.get_nowait()
                except Empty:
                    await asyncio.sleep(.1);continue
                if event['type']=='done': break
                yield json.dumps(event,ensure_ascii=False)+'\n'
        finally: cancel.set()
    return StreamingResponse(events(),media_type='application/x-ndjson',headers={'Cache-Control':'no-cache, no-transform','X-Accel-Buffering':'no'})


def _artifact(fn, req):
    try:
        a=artifact_adapter.validate_json(fn(**req.model_dump()))
        return a.model_dump(mode='json',exclude_none=True)
    except (ValueError,TypeError,ValidationError):
        return JSONResponse(status_code=422,content={'error':'Check measurements, units and supported ranges.'})

@app.post('/api/pattern')
def pattern(req:PatternRequest): return _artifact(draft_pattern,req)

class GarmentDraftRequest(RequestModel):
    garment_id: str = Field(min_length=1,max_length=80)
    size_preset: str = Field(default='M',max_length=12)
    custom_measurements_cm: dict[str,FiniteFloat] = Field(default_factory=dict,max_length=20)

@app.get('/api/pattern/catalog')
def garment_catalog(): return catalog_data()

@app.post('/api/pattern/draft')
def garment_draft(req:GarmentDraftRequest):
    try:
        return artifact_adapter.validate_python(draft_garment_pattern(**req.model_dump())).model_dump(mode='json')
    except (ValueError,TypeError,ValidationError) as exc:
        return JSONResponse(status_code=422,content={'error':str(exc) if type(exc) is ValueError else 'Check your measurements.'})

class FabricAnalyzeRequest(RequestModel):
    name: str = Field(min_length=1, max_length=80)
    construction: str | None = Field(default=None, max_length=32)
    weight: str | None = Field(default=None, max_length=32)
    stretch: str | None = Field(default=None, max_length=32)

@app.get('/api/fabrics')
def fabrics_catalog(): return {'items':local_catalog()}

@app.get('/api/fabrics/photo')
def fabric_photo(q: str=Query(min_length=1,max_length=80)):
    photo = catalog_photo(q.lower())
    if photo is None:
        return JSONResponse(status_code=404,content={'error':'Choose a fabric in the library.'})
    return photo

@app.get('/api/fabrics/swatch')
def fabric_swatch(name: str=Query(min_length=1,max_length=80), weave: str=Query(default='woven',max_length=32)):
    return Response(content=render_swatch_svg(name, weave), media_type='image/svg+xml', headers={'Cache-Control':'public, max-age=86400'})

@app.post('/api/fabrics/analyze')
def fabric_analyze(req: FabricAnalyzeRequest):
    try:
        clean = validate_fabric_query(req.name)
        profile = analyze_custom_fabric(clean, construction=req.construction, weight=req.weight, stretch=req.stretch)
        return artifact_adapter.validate_python(profile).model_dump(mode='json')
    except ValueError as exc:
        return JSONResponse(status_code=422,content={'error':str(exc)})

@app.get('/api/fabrics/search')
def fabrics_search(q: str=Query(min_length=1,max_length=80), web: bool=Query(default=True)):
    try: return search_fabric_web(q, include_web=web)
    except ValueError as exc: return JSONResponse(status_code=422,content={'error':str(exc)})

@app.post('/api/yardage')
def yardage(req:YardageRequest): return _artifact(estimate_yardage,req)

@app.post('/api/fabric')
def fabric(req:FabricRequest): return _artifact(lookup_fabric,req)

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host=os.getenv('HOST','0.0.0.0' if os.getenv('RENDER') or os.getenv('PORT') or os.getenv('LAN') else '127.0.0.1'),port=int(os.getenv('PORT','7860')))
