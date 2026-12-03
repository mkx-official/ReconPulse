"""HTTP security header audit (one normal HTTPS GET)."""
from __future__ import annotations

import re
import time
from typing import Callable

import aiohttp

UA = "ReconPulse/1.0 (defensive posture audit)"

# header -> (weight, title, why it matters)
SPEC = {
    "strict-transport-security": (25, "Strict-Transport-Security", "Forces HTTPS and blocks downgrade attacks"),
    "content-security-policy": (30, "Content-Security-Policy", "Restricts script and resource origins (XSS defense)"),
    "x-frame-options": (15, "X-Frame-Options", "Stops clickjacking through iframes"),
    "permissions-policy": (15, "Permissions-Policy", "Limits camera, mic and other browser features"),
    "referrer-policy": (15, "Referrer-Policy", "Controls how much URL data leaks to other sites"),
}


def grade_for(score: int) -> str:
    for floor, g in ((95, "A+"), (85, "A"), (70, "B"), (55, "C"), (40, "D")):
        if score >= floor:
            return g
    return "F"


def _quality(name: str, value: str) -> tuple[float, str]:
    """Return (fraction of weight earned, note) for a present header."""
    v = value.lower()
    if name == "strict-transport-security":
        m = re.search(r"max-age=(\d+)", v)
        age = int(m.group(1)) if m else 0
        if age >= 15552000:
            return 1.0, "max-age is 6 months or more" + ("; includeSubDomains" if "includesubdomains" in v else "")
        return 0.5, f"max-age {age}s is short (aim for 15552000+)"
    if name == "content-security-policy":
        weak = [t for t in ("unsafe-inline", "unsafe-eval") if t in v]
        if "default-src" not in v and "script-src" not in v:
            return 0.5, "no default-src or script-src directive"
        if weak:
            return 0.7, "allows " + ", ".join(weak)
        return 1.0, "restrictive policy"
    if name == "x-frame-options":
        return (1.0, "clickjacking blocked") if v.strip() in ("deny", "sameorigin") else (0.5, "unusual value")
    if name == "referrer-policy":
        return (0.5, "unsafe-url leaks full URLs") if "unsafe-url" in v else (1.0, "limits referrer data")
    return 1.0, "set"


def evaluate(headers: dict[str, str]) -> dict:
    found = {k.lower(): v for k, v in headers.items()}
    checks, score = [], 0.0
    for key, (weight, title, why) in SPEC.items():
        present = key in found
        frac, note = _quality(key, found[key]) if present else (0.0, "header not set")
        # CSP frame-ancestors can replace X-Frame-Options
        if key == "x-frame-options" and not present and "frame-ancestors" in found.get("content-security-policy", "").lower():
            present, frac, note = True, 1.0, "covered by CSP frame-ancestors"
        earned = round(weight * frac, 1)
        score += earned
        status = "pass" if frac >= 0.95 else ("warn" if present else "fail")
        checks.append({"key": key, "name": title, "present": present, "status": status,
                       "value": found.get(key, ""), "note": note, "why": why,
                       "weight": weight, "earned": earned})
    disclosure = []
    if found.get("server"):
        disclosure.append(f"Server: {found['server']}")
    if found.get("x-powered-by"):
        disclosure.append(f"X-Powered-By: {found['x-powered-by']}")
    score_i = int(round(score))
    return {"score": score_i, "grade": grade_for(score_i), "checks": checks, "disclosure": disclosure}


async def audit(domain: str, timeout: float = 10.0, log: Callable[[str, str], None] | None = None) -> dict:
    log = log or (lambda level, msg: None)
    last_error = "unreachable"
    timeout_cfg = aiohttp.ClientTimeout(total=timeout)
    async with aiohttp.ClientSession(headers={"User-Agent": UA}, timeout=timeout_cfg) as session:
        for scheme in ("https", "http"):
            url = f"{scheme}://{domain}"
            t0 = time.perf_counter()
            try:
                async with session.get(url, allow_redirects=True, max_redirects=5) as resp:
                    ms = int((time.perf_counter() - t0) * 1000)
                    result = evaluate(dict(resp.headers))
                    result.update({"ok": True, "url": str(resp.url), "status": resp.status, "latency_ms": ms,
                                   "https": str(resp.url).startswith("https://")})
                    log("info", f"GET {url} -> {resp.status} in {ms}ms")
                    return result
            except Exception as e:  # noqa: BLE001 - report and try the next scheme
                last_error = f"{type(e).__name__}: {e}"
                log("warn", f"{scheme.upper()} request failed: {type(e).__name__}")
    return {"ok": False, "error": last_error, "score": 0, "grade": "n/a", "checks": [], "disclosure": []}
