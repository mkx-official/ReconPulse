"""X.509 / TLS inspection: one verified handshake, certificate parsed with `cryptography`."""
from __future__ import annotations

import asyncio
import socket
import ssl
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import ExtensionOID, NameOID


def _name(n: x509.Name, oid) -> str:
    attrs = n.get_attributes_for_oid(oid)
    return attrs[0].value if attrs else ""


def parse_certificate(der: bytes, now: datetime | None = None) -> dict:
    cert = x509.load_der_x509_certificate(der)
    now = now or datetime.now(timezone.utc)
    nb = cert.not_valid_before_utc if hasattr(cert, "not_valid_before_utc") else cert.not_valid_before.replace(tzinfo=timezone.utc)
    na = cert.not_valid_after_utc if hasattr(cert, "not_valid_after_utc") else cert.not_valid_after.replace(tzinfo=timezone.utc)
    total = max((na - nb).days, 1)
    left = (na - now).days
    try:
        sans = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        sans = []
    pub = cert.public_key()
    if isinstance(pub, rsa.RSAPublicKey):
        key = f"RSA {pub.key_size}"
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        key = f"EC {pub.curve.name}"
    else:
        key = type(pub).__name__
    return {
        "subject": _name(cert.subject, NameOID.COMMON_NAME),
        "issuer": _name(cert.issuer, NameOID.ORGANIZATION_NAME) or _name(cert.issuer, NameOID.COMMON_NAME),
        "issuer_cn": _name(cert.issuer, NameOID.COMMON_NAME),
        "not_before": nb.strftime("%Y-%m-%d"),
        "not_after": na.strftime("%Y-%m-%d"),
        "days_remaining": left,
        "lifetime_days": total,
        "elapsed_pct": max(0, min(100, round(100 * (total - left) / total))),
        "san_count": len(sans),
        "sans": sans[:12],
        "key": key,
        "signature": cert.signature_hash_algorithm.name if cert.signature_hash_algorithm else "",
        "fingerprint_sha256": cert.fingerprint(hashes.SHA256()).hex(":").upper(),
    }


def _handshake(domain: str, port: int, timeout: float) -> dict:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((domain, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as tls:
                der = tls.getpeercert(binary_form=True)
                version, cipher = tls.version(), tls.cipher()
    except ssl.SSLCertVerificationError as e:
        return {"ok": False, "error": f"Certificate verification failed: {e.verify_message}"}
    except (OSError, ssl.SSLError) as e:
        return {"ok": False, "error": f"TLS connection failed: {type(e).__name__}"}
    info = parse_certificate(der)
    findings = []
    if info["days_remaining"] < 0:
        findings.append("Certificate is expired")
    elif info["days_remaining"] < 30:
        findings.append(f"Certificate expires in {info['days_remaining']} days")
    if version in ("TLSv1", "TLSv1.1"):
        findings.append(f"Outdated protocol negotiated: {version}")
    info.update({"ok": True, "protocol": version, "cipher": cipher[0] if cipher else "",
                 "cipher_bits": cipher[2] if cipher else 0, "findings": findings})
    return info


async def inspect(domain: str, port: int = 443, timeout: float = 8.0) -> dict:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _handshake, domain, port, timeout)


def score(info: dict) -> int:
    """0-100 TLS sub-score."""
    if not info.get("ok"):
        return 0
    s = 100
    d = info["days_remaining"]
    s -= 100 if d < 0 else (35 if d < 14 else (15 if d < 30 else 0))
    if info.get("protocol") in ("TLSv1", "TLSv1.1"):
        s -= 40
    elif info.get("protocol") == "TLSv1.2":
        s -= 5
    return max(0, s)
