"""SSL/TLS certificate inspection.

Opens one TLS connection to the host on port 443 (the same handshake any
browser makes) and reports the certificate's validity, issuer and expiry.
"""
from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone


def _parse_time(value: str) -> datetime:
    return datetime.strptime(value, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)


def check(domain: str, port: int = 443, timeout: float = 5.0) -> dict:
    ctx = ssl.create_default_context()
    try:
        infos = socket.getaddrinfo(domain, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        return {"ok": False, "error": f"DNS lookup failed: {e}"}

    cert = cipher = version = None
    last_error: Exception | None = None
    for family, socktype, proto, _, addr in infos:
        sock = socket.socket(family, socktype, proto)
        sock.settimeout(timeout)
        try:
            sock.connect(addr)
            with ctx.wrap_socket(sock, server_hostname=domain) as tls:
                cert = tls.getpeercert()
                cipher = tls.cipher()
                version = tls.version()
            break
        except ssl.SSLCertVerificationError as e:
            sock.close()
            return {"ok": False, "error": f"certificate verification failed: {e}"}
        except ConnectionRefusedError:
            sock.close()
            return {"ok": False, "error": f"connection refused on port {port} (no TLS service?)"}
        except Exception as e:  # try the next address (e.g. IPv6 unreachable)
            last_error = e
            sock.close()
    if cert is None:
        return {"ok": False, "error": str(last_error or "could not connect")}

    not_before = _parse_time(cert["notBefore"])
    not_after = _parse_time(cert["notAfter"])
    days_remaining = (not_after - datetime.now(timezone.utc)).days

    subject = dict(x[0] for x in cert.get("subject", []))
    issuer = dict(x[0] for x in cert.get("issuer", []))
    sans = [v for t, v in cert.get("subjectAltName", []) if t == "DNS"]

    findings = []
    if days_remaining < 0:
        findings.append("Certificate is EXPIRED")
    elif days_remaining < 30:
        findings.append(f"Certificate expires soon ({days_remaining} days)")
    if version and version.startswith("TLSv1.") and version in ("TLSv1", "TLSv1.1"):
        findings.append(f"Outdated protocol negotiated: {version}")

    return {
        "ok": True,
        "subject_cn": subject.get("commonName", ""),
        "issuer": issuer.get("organizationName", issuer.get("commonName", "")),
        "not_before": not_before.strftime("%Y-%m-%d"),
        "not_after": not_after.strftime("%Y-%m-%d"),
        "days_remaining": days_remaining,
        "san_count": len(sans),
        "sans": sans[:20],
        "protocol": version,
        "cipher": cipher[0] if cipher else "",
        "findings": findings,
    }
