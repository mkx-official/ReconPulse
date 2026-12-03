"""Backend tests. Everything runs offline except where a test is marked live."""
import datetime as dt

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from app import dns_assets, headers_audit, scoring, ssl_inspector
from app.reporter import render_report
from app.security import InvalidTarget, normalize_domain


def _make_cert(days_valid=90, age_days=10):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "example.test"),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Test CA")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(1).not_valid_before(now - dt.timedelta(days=age_days))
            .not_valid_after(now + dt.timedelta(days=days_valid))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("example.test"), x509.DNSName("www.example.test")]), False)
            .sign(key, hashes.SHA256()))
    return cert.public_bytes(serialization.Encoding.DER)


def test_normalize_domain():
    assert normalize_domain("https://Example.COM/path?x=1") == "example.com"
    for bad in ("", "localhost", "a b.com", "user@example.com", "example.com:8080", "1.2.3.4", "-x.com"):
        with pytest.raises(InvalidTarget):
            normalize_domain(bad)


def test_headers_all_good():
    r = headers_audit.evaluate({
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY", "Permissions-Policy": "camera=()", "Referrer-Policy": "no-referrer"})
    assert r["score"] == 100 and r["grade"] == "A+"


def test_headers_none_and_weak():
    assert headers_audit.evaluate({})["grade"] == "F"
    weak = headers_audit.evaluate({"Content-Security-Policy": "default-src 'self' 'unsafe-inline'"})
    csp = next(c for c in weak["checks"] if c["key"] == "content-security-policy")
    assert csp["status"] == "warn" and 0 < csp["earned"] < csp["weight"]


def test_csp_frame_ancestors_covers_xfo():
    r = headers_audit.evaluate({"Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'"})
    assert next(c for c in r["checks"] if c["key"] == "x-frame-options")["status"] == "pass"


def test_parse_certificate():
    info = ssl_inspector.parse_certificate(_make_cert(90, 10))
    assert info["subject"] == "example.test" and info["issuer"] == "Test CA"
    assert info["days_remaining"] in (89, 90) and info["san_count"] == 2
    assert info["key"].startswith("EC") and info["elapsed_pct"] in (10, 11)
    assert len(info["fingerprint_sha256"].split(":")) == 32


def test_tls_score():
    assert ssl_inspector.score({"ok": False}) == 0
    assert ssl_inspector.score({"ok": True, "days_remaining": 90, "protocol": "TLSv1.3"}) == 100
    assert ssl_inspector.score({"ok": True, "days_remaining": 5, "protocol": "TLSv1.3"}) == 65


def test_email_auth():
    recs = {"TXT": ["v=spf1 include:_spf.example.test -all"], "CAA": ['0 issue "letsencrypt.org"']}
    ea = dns_assets.email_auth(recs, ["v=DMARC1; p=reject; rua=mailto:d@example.test"])
    assert ea == {"spf": True, "spf_record": recs["TXT"][0], "dmarc": True, "dmarc_policy": "reject", "caa": True}
    assert scoring.dns_score({"email_auth": ea}) == 100


def test_ct_name_cleaning():
    names = ["*.example.com", "WWW.example.com", "mail.example.com\napi.example.com", "evil-example.com", "other.org"]
    assert dns_assets._clean(names, "example.com") == ["api.example.com", "example.com", "mail.example.com", "www.example.com"]


def _fake_result():
    return {"domain": "example.test", "generated_at": "2026-01-01 00:00:00 UTC", "elapsed_s": 1.2,
            "posture": {"score": 72, "grade": "B", "breakdown": {"headers": 60, "tls": 100, "dns": 55}},
            "headers": headers_audit.evaluate({"X-Frame-Options": "DENY"}) | {"ok": True},
            "tls": ssl_inspector.parse_certificate(_make_cert()) | {"ok": True, "protocol": "TLSv1.3", "cipher": "TLS_AES_256_GCM_SHA384", "findings": []},
            "dns": {"ok": True, "records": {"A": ["93.184.216.34"]}, "email_auth": {"spf": True, "dmarc": False, "dmarc_policy": "", "caa": False},
                    "ct_source": "crt.sh", "ct_error": "", "asset_total": 1,
                    "assets": [{"name": "<img src=x onerror=alert(1)>.example.test", "ips": [], "live": False}]}}


def test_report_renders_and_escapes():
    html = render_report(_fake_result())
    assert "example.test" in html and "Strict-Transport-Security" in html and "72" in html
    assert "<img src=x" not in html  # untrusted CT data must be escaped


def test_api_validation_and_health(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "_COOLDOWN_S", 0)
    c = TestClient(main.app)
    assert c.get("/api/health").json()["status"] == "ok"
    assert c.get("/api/audit", params={"domain": "not a domain"}).status_code == 400
    assert c.get("/api/audit", params={"domain": "localhost.localdomain.invalid"}).status_code == 400


def test_api_audit_with_stub(monkeypatch):
    from app import main

    async def stub(domain):
        return _fake_result()

    monkeypatch.setattr(main, "audit_once", stub)
    monkeypatch.setattr(main, "_COOLDOWN_S", 0)
    c = TestClient(main.app)
    j = c.get("/api/audit", params={"domain": "example.test"}).json()
    assert j["posture"]["score"] == 72
    rep = c.get("/api/report", params={"domain": "example.test"})
    assert rep.status_code == 200 and "attachment" in rep.headers["content-disposition"]


@pytest.mark.live
def test_live_audit_example_com():
    """Real network: python -m pytest -m live"""
    import asyncio
    from app.audit import audit_once
    r = asyncio.run(audit_once("example.com"))
    assert r["domain"] == "example.com" and r["tls"]["ok"] and 0 <= r["posture"]["score"] <= 100
