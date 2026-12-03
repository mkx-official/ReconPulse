"""Passive subdomain enumeration from public certificate transparency logs.

This module makes no connections to the target. It queries public CT logs,
which record certificates that Certificate Authorities have issued for the
domain and its subdomains. It tries crt.sh first (with retries, since that
service rate-limits often) and falls back to the CertSpotter API.
"""
from __future__ import annotations

import asyncio

import aiohttp

CRT_SH_URL = "https://crt.sh/?q=%25.{domain}&output=json"
CERTSPOTTER_URL = "https://api.certspotter.com/v1/issuances?domain={domain}&include_subdomains=true&expand=dns_names"


def _extract(domain: str, names: set[str]) -> list[dict]:
    clean = {
        n.strip().lower()
        for n in names
        if n.strip() and "*" not in n and n.strip().lower().endswith(domain)
    }
    return [{"name": n, "ip": None} for n in sorted(clean)]


async def _crt_sh(session: aiohttp.ClientSession, domain: str, attempts: int = 3) -> set[str]:
    for attempt in range(attempts):
        try:
            async with session.get(
                CRT_SH_URL.format(domain=domain),
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    names: set[str] = set()
                    for entry in data:
                        names.update(str(entry.get("name_value", "")).splitlines())
                    return names
                if resp.status in (429, 502, 503):
                    await asyncio.sleep(2 * (attempt + 1))
                    continue
                return set()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            await asyncio.sleep(2 * (attempt + 1))
    raise RuntimeError("crt.sh did not answer")


async def _certspotter(session: aiohttp.ClientSession, domain: str) -> set[str]:
    async with session.get(
        CERTSPOTTER_URL.format(domain=domain),
        timeout=aiohttp.ClientTimeout(total=30),
    ) as resp:
        if resp.status != 200:
            raise RuntimeError(f"certspotter returned HTTP {resp.status}")
        data = await resp.json(content_type=None)
        names: set[str] = set()
        for entry in data:
            names.update(entry.get("dns_names", []))
        return names


async def enumerate(domain: str, resolve: bool = False, timeout: float = 5.0) -> dict:
    """Return {'subdomains': [{'name','ip'}...], 'source': str, 'error': str|None}."""
    names: set[str] = set()
    source = ""
    error = None
    async with aiohttp.ClientSession() as session:
        try:
            names = await _crt_sh(session, domain)
            source = "crt.sh"
        except Exception:
            try:
                names = await _certspotter(session, domain)
                source = "certspotter"
            except Exception as e:
                error = f"certificate transparency lookup failed: {e}"

    results = _extract(domain, names)
    if resolve and results:
        ips = await asyncio.gather(*(_resolve(r["name"], timeout) for r in results))
        for r, ip in zip(results, ips):
            r["ip"] = ip
    return {"subdomains": results, "source": source, "error": error}


async def _resolve(name: str, timeout: float) -> str | None:
    loop = asyncio.get_event_loop()
    try:
        infos = await asyncio.wait_for(loop.getaddrinfo(name, None), timeout)
        return sorted({i[4][0] for i in infos})[0]
    except Exception:
        return None
