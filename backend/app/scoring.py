"""Overall Security Posture Score (0-100).

headers 55% + TLS 30% + DNS / email authentication 15%.
"""
from __future__ import annotations

from . import ssl_inspector
from .headers_audit import grade_for


def dns_score(dns: dict) -> int:
    ea = (dns or {}).get("email_auth", {})
    s = 0
    s += 35 if ea.get("spf") else 0
    if ea.get("dmarc"):
        s += 45 if ea.get("dmarc_policy") in ("reject", "quarantine") else 20
    s += 20 if ea.get("caa") else 0
    return s


def posture(headers: dict, tls: dict, dns: dict) -> dict:
    h = headers.get("score", 0) if headers.get("ok") else 0
    t = ssl_inspector.score(tls)
    d = dns_score(dns)
    total = int(round(0.55 * h + 0.30 * t + 0.15 * d))
    return {"score": total, "grade": grade_for(total),
            "breakdown": {"headers": h, "tls": t, "dns": d},
            "weights": {"headers": 55, "tls": 30, "dns": 15}}
