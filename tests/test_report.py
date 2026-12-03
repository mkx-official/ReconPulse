"""Offline tests: no network, no scanning."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from recon import ports, report  # noqa: E402

SAMPLE = {
    "target": "example.test",
    "started_at": "2026-01-01T00:00:00Z",
    "finished_at": "2026-01-01T00:00:05Z",
    "subdomains": [{"name": "www.example.test", "ip": None}],
    "subdomain_source": "crt.sh",
    "headers": {
        "url": "https://example.test", "status": 200, "score": 45, "max_score": 90, "grade": "D",
        "checks": [{"header": "x-frame-options", "present": True, "value": "DENY", "why": "clickjacking"}],
        "findings": ["Server header discloses software: 'nginx'"],
    },
    "ssl": {"ok": True, "subject_cn": "example.test", "issuer": "Test CA", "not_before": "2026-01-01",
            "not_after": "2026-04-01", "days_remaining": 60, "san_count": 1, "sans": ["example.test"],
            "protocol": "TLSv1.3", "cipher": "TLS_AES_256_GCM_SHA384", "findings": []},
    "ports": [{"port": 22, "state": "open", "service": "ssh", "banner": "SSH-2.0-OpenSSH"},
              {"port": 23, "state": "closed", "service": "telnet", "banner": ""}],
}


def test_report_renders_sections():
    out = report.render_html(SAMPLE)
    for needle in ("example.test", "x-frame-options", "SSH-2.0-OpenSSH", "60 days left", "Subdomains"):
        assert needle in out


def test_report_escapes_untrusted_values():
    evil = dict(SAMPLE, subdomains=[{"name": "<script>alert(1)</script>", "ip": None}])
    out = report.render_html(evil)
    assert "<script>alert(1)</script>" not in out


def test_report_passive_run():
    out = report.render_html(dict(SAMPLE, ports=None))
    assert "Skipped (passive run)" in out


def test_parse_ports():
    assert ports.parse_ports("22,80,443") == [22, 80, 443]
    assert len(ports.parse_ports("top20")) == 20
