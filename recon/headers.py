"""HTTP security header analysis.

Fetches the site's homepage once (a normal HTTPS request, like any browser)
and grades its security headers.
"""
from __future__ import annotations

import aiohttp

# header name -> (points when present, short explanation)
CHECKS = {
    "strict-transport-security": (20, "Forces HTTPS (HSTS)"),
    "content-security-policy": (25, "Restricts where scripts/styles can load from (XSS defense)"),
    "x-frame-options": (15, "Stops clickjacking via iframes"),
    "x-content-type-options": (10, "Stops MIME-type sniffing"),
    "referrer-policy": (10, "Controls what the Referer header leaks"),
    "permissions-policy": (10, "Restricts browser features (camera, mic, ...)"),
}

GRADES = [(90, "A+"), (80, "A"), (65, "B"), (50, "C"), (35, "D"), (0, "F")]


def _grade(score: int) -> str:
    for threshold, grade in GRADES:
        if score >= threshold:
            return grade
    return "F"


async def analyze(domain: str, timeout: float = 10.0) -> dict:
    urls = [f"https://{domain}", f"http://{domain}"]
    last_error = None
    async with aiohttp.ClientSession() as session:
        for url in urls:
            try:
                async with session.get(
                    url,
                    timeout=aiohttp.ClientTimeout(total=timeout),
                    allow_redirects=True,
                    headers={"User-Agent": "web-recon-scanner/0.1 (security self-check)"},
                ) as resp:
                    found = {k.lower(): v for k, v in resp.headers.items()}
                    checks = []
                    score = 0
                    for name, (points, why) in CHECKS.items():
                        present = name in found
                        score += points if present else 0
                        checks.append({
                            "header": name,
                            "present": present,
                            "value": found.get(name, ""),
                            "why": why,
                        })
                    server = found.get("server", "")
                    findings = []
                    if server:
                        findings.append(f"Server header discloses software: {server!r}")
                    if "x-powered-by" in found:
                        findings.append(f"X-Powered-By discloses technology: {found['x-powered-by']!r}")
                    return {
                        "url": str(resp.url),
                        "status": resp.status,
                        "score": score,
                        "max_score": sum(p for p, _ in CHECKS.values()),
                        "grade": _grade(score),
                        "checks": checks,
                        "findings": findings,
                    }
            except Exception as e:  # try next scheme
                last_error = str(e)
    return {"error": last_error or "unreachable", "grade": "n/a", "checks": [], "findings": []}
