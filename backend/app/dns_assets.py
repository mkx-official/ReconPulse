"""DNS records and public Certificate Transparency subdomain discovery."""
from __future__ import annotations

import asyncio
from typing import Callable

import aiohttp
import dns.asyncresolver
import dns.exception
import dns.resolver

UA = "ReconPulse/1.0 (defensive posture audit)"
RECORD_TYPES = ("A", "AAAA", "MX", "TXT", "NS", "CAA")


def _resolver() -> dns.asyncresolver.Resolver:
    r = dns.asyncresolver.Resolver()
    r.lifetime = 5.0
    r.timeout = 3.0
    return r


async def _query(res, name: str, rtype: str) -> list[str]:
    try:
        ans = await res.resolve(name, rtype)
    except (dns.exception.DNSException, OSError):
        return []
    out = []
    for r in ans:
        if rtype == "MX":
            host = r.exchange.to_text().rstrip(".")
            out.append(f"{r.preference} {host}" if host else f"{r.preference} . (null MX, no mail accepted)")
        elif rtype == "TXT":
            out.append("".join(p.decode("utf-8", "replace") for p in r.strings))
        elif rtype == "NS":
            out.append(r.target.to_text().rstrip("."))
        else:
            out.append(r.to_text())
    return sorted(out)


def email_auth(records: dict, dmarc: list[str]) -> dict:
    spf = next((t for t in records.get("TXT", []) if t.lower().startswith("v=spf1")), "")
    dm = next((t for t in dmarc if t.lower().startswith("v=dmarc1")), "")
    policy = ""
    for part in dm.split(";"):
        if part.strip().lower().startswith("p="):
            policy = part.strip()[2:].lower()
    return {"spf": bool(spf), "spf_record": spf, "dmarc": bool(dm), "dmarc_policy": policy, "caa": bool(records.get("CAA"))}


async def records(domain: str) -> dict:
    res = _resolver()
    names = [(t, domain, t) for t in RECORD_TYPES] + [("DMARC", f"_dmarc.{domain}", "TXT")]
    results = await asyncio.gather(*(_query(res, n, t) for _, n, t in names))
    data = {k: v for (k, _, _), v in zip(names, results)}
    dmarc = data.pop("DMARC")
    data["email_auth"] = email_auth(data, dmarc)
    return data


async def _fetch_json(session, url: str):
    async with session.get(url) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        return await r.json(content_type=None)


def _clean(names, domain: str) -> list[str]:
    out = set()
    for n in names:
        for line in str(n).splitlines():
            line = line.strip().lower().lstrip("*.")
            if line == domain or line.endswith("." + domain):
                out.add(line)
    return sorted(out)


async def ct_subdomains(domain: str, timeout: float = 20.0, log: Callable[[str, str], None] | None = None) -> dict:
    """crt.sh first, CertSpotter as a fallback when crt.sh is slow or rate-limited."""
    log = log or (lambda level, msg: None)
    cfg = aiohttp.ClientTimeout(total=timeout)
    async with aiohttp.ClientSession(headers={"User-Agent": UA}, timeout=cfg) as s:
        try:
            data = await _fetch_json(s, f"https://crt.sh/?q=%25.{domain}&output=json")
            names = [n for row in data for n in str(row.get("name_value", "")).splitlines()]
            return {"source": "crt.sh", "names": _clean(names, domain), "error": ""}
        except Exception as e:  # noqa: BLE001
            log("warn", f"crt.sh unavailable ({type(e).__name__}), trying CertSpotter")
        try:
            data = await _fetch_json(s, f"https://api.certspotter.com/v1/issuances?domain={domain}"
                                        "&include_subdomains=true&expand=dns_names")
            names = [n for row in data for n in row.get("dns_names", [])]
            return {"source": "certspotter", "names": _clean(names, domain), "error": ""}
        except Exception as e:  # noqa: BLE001
            return {"source": "none", "names": [], "error": f"CT lookup failed: {type(e).__name__}"}


async def resolve_assets(names: list[str], limit: int = 30) -> list[dict]:
    res = _resolver()
    sem = asyncio.Semaphore(10)

    async def one(n: str) -> dict:
        async with sem:
            ips = await _query(res, n, "A")
            return {"name": n, "ips": ips, "live": bool(ips)}

    return await asyncio.gather(*(one(n) for n in names[:limit]))
