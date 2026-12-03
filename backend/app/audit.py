"""Audit orchestrator. Yields telemetry events; the final event carries the result."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import AsyncIterator

from . import dns_assets, headers_audit, scoring, ssl_inspector
from .security import assert_public_target, normalize_domain


def _event(kind: str, **kw) -> dict:
    return {"type": kind, "t": datetime.now(timezone.utc).strftime("%H:%M:%S"), **kw}


async def run_audit(raw_domain: str) -> AsyncIterator[dict]:
    started = time.perf_counter()
    domain = normalize_domain(raw_domain)
    yield _event("log", level="info", msg=f"target locked: {domain}")
    ips = await assert_public_target(domain)
    yield _event("log", level="ok", msg=f"resolved {', '.join(ips[:3])} (public address verified)")

    queue: asyncio.Queue = asyncio.Queue()

    def log(level: str, msg: str) -> None:
        queue.put_nowait(_event("log", level=level, msg=msg))

    async def stage(name: str, coro):
        queue.put_nowait(_event("log", level="info", msg=f"[{name}] started"))
        try:
            res = await coro
        except Exception as e:  # noqa: BLE001 - one failed module must not kill the audit
            queue.put_nowait(_event("log", level="warn", msg=f"[{name}] error: {type(e).__name__}"))
            res = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        queue.put_nowait(_event("stage", name=name, data=res))
        return res

    async def dns_stage():
        recs, ct = await asyncio.gather(dns_assets.records(domain), dns_assets.ct_subdomains(domain, log=log))
        log("info", f"CT source {ct['source']}: {len(ct['names'])} names")
        assets = await dns_assets.resolve_assets(ct["names"])
        return {"ok": True, "records": {k: v for k, v in recs.items() if k != "email_auth"},
                "email_auth": recs["email_auth"], "ct_source": ct["source"], "ct_error": ct["error"],
                "assets": assets, "asset_total": len(ct["names"])}

    tasks = [
        asyncio.create_task(stage("headers", headers_audit.audit(domain, log=log))),
        asyncio.create_task(stage("tls", ssl_inspector.inspect(domain))),
        asyncio.create_task(stage("dns", dns_stage())),
    ]
    done = asyncio.gather(*tasks)
    while not (done.done() and queue.empty()):
        try:
            yield await asyncio.wait_for(queue.get(), timeout=0.1)
        except asyncio.TimeoutError:
            continue
    headers, tls, dns = done.result()
    post = scoring.posture(headers, tls, dns.get("email_auth") and dns or {})
    result = {
        "domain": domain, "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "elapsed_s": round(time.perf_counter() - started, 2), "posture": post,
        "headers": headers, "tls": tls, "dns": dns,
    }
    yield _event("log", level="ok", msg=f"audit complete: score {post['score']}/100 ({post['grade']}) in {result['elapsed_s']}s")
    yield _event("result", data=result)


async def audit_once(raw_domain: str) -> dict:
    async for ev in run_audit(raw_domain):
        if ev["type"] == "result":
            return ev["data"]
    raise RuntimeError("audit produced no result")
