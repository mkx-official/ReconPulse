"""Input validation and SSRF guard.

ReconPulse is a *defensive* tool: every audit makes the same requests a normal
browser or mail server would (one HTTPS GET, one TLS handshake, a few DNS
lookups, one public CT-log query). It never port-scans or fuzzes.
"""
from __future__ import annotations

import asyncio
import ipaddress
import re
import socket

_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


class InvalidTarget(ValueError):
    pass


def normalize_domain(raw: str) -> str:
    d = (raw or "").strip().lower()
    d = re.sub(r"^[a-z]+://", "", d)
    d = d.split("/")[0].split("?")[0].split("#")[0].rstrip(".")
    if "@" in d or ":" in d:
        raise InvalidTarget("Enter a bare domain such as example.com (no port, user or path).")
    if not d or len(d) > 253 or "." not in d:
        raise InvalidTarget("Enter a valid domain such as example.com.")
    labels = d.split(".")
    if not all(_LABEL.match(l) for l in labels) or labels[-1].isdigit():
        raise InvalidTarget("Enter a valid domain such as example.com.")
    return d


def _is_public(ip: str) -> bool:
    return ipaddress.ip_address(ip).is_global


async def assert_public_target(domain: str) -> list[str]:
    """Resolve the domain and refuse private, loopback and link-local targets."""
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise InvalidTarget(f"{domain} does not resolve ({e.strerror or e}).") from e
    ips = sorted({i[4][0] for i in infos})
    bad = [ip for ip in ips if not _is_public(ip)]
    if bad:
        raise InvalidTarget(f"{domain} resolves to a non-public address; only public hosts can be audited.")
    return ips
