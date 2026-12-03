"""ReconPulse API."""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .audit import audit_once, run_audit
from .reporter import render_report
from .security import InvalidTarget

app = FastAPI(title="ReconPulse", version="1.0.0",
              description="Passive web security posture and attack surface dashboard.")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
                   allow_methods=["GET"], allow_headers=["*"])

_COOLDOWN_S = 2.0
_last_hit: dict[str, float] = {}
_slots = asyncio.Semaphore(4)


def _throttle(request: Request) -> None:
    """Tiny per-client cooldown so the tool stays polite to targets and CT logs."""
    ip = request.client.host if request.client else "?"
    now = time.monotonic()
    if now - _last_hit.get(ip, 0) < _COOLDOWN_S:
        raise HTTPException(429, "Slow down: one audit every couple of seconds.")
    _last_hit[ip] = now
    if len(_last_hit) > 1000:
        _last_hit.clear()


@app.get("/api/health")
async def health():
    return {"status": "ok", "engine": "ReconPulse", "version": app.version}


@app.get("/api/audit")
async def api_audit(request: Request, domain: str = Query(..., min_length=3, max_length=253)):
    _throttle(request)
    async with _slots:
        try:
            return JSONResponse(await audit_once(domain))
        except InvalidTarget as e:
            raise HTTPException(400, str(e))


@app.get("/api/audit/stream")
async def api_stream(request: Request, domain: str = Query(..., min_length=3, max_length=253)):
    """Server-sent events: live telemetry lines, per-module results, then the final result."""
    _throttle(request)

    async def gen():
        async with _slots:
            try:
                async for ev in run_audit(domain):
                    yield f"data: {json.dumps(ev)}\n\n"
            except InvalidTarget as e:
                yield f"data: {json.dumps({'type': 'error', 'msg': str(e)})}\n\n"
            except Exception as e:  # noqa: BLE001
                yield f"data: {json.dumps({'type': 'error', 'msg': f'Audit failed: {type(e).__name__}'})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/report", response_class=HTMLResponse)
async def api_report(request: Request, domain: str = Query(..., min_length=3, max_length=253)):
    """Standalone HTML report, served as a download."""
    _throttle(request)
    async with _slots:
        try:
            result = await audit_once(domain)
        except InvalidTarget as e:
            raise HTTPException(400, str(e))
    return HTMLResponse(render_report(result), headers={
        "Content-Disposition": f'attachment; filename="reconpulse-{result["domain"]}.html"'})


_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
