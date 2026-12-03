<div align="center">

# ReconPulse

**Web security posture and attack surface intelligence dashboard**

Passive, defensive checks. One command, one dashboard, one report.

![Python](https://img.shields.io/badge/python-3.10%2B-00F0FF?style=flat-square&labelColor=05070A)
![FastAPI](https://img.shields.io/badge/FastAPI-async-10B981?style=flat-square&labelColor=05070A)
![React](https://img.shields.io/badge/React-TypeScript-00F0FF?style=flat-square&labelColor=05070A)
![License](https://img.shields.io/badge/license-MIT-10B981?style=flat-square&labelColor=05070A)

![ReconPulse dashboard](docs/dashboard.png)

</div>

> **Audit only domains you own or have written permission to assess.**
> See [Legal and ethical use](#legal-and-ethical-use).

## What it does

Enter a domain and ReconPulse runs four defensive modules in parallel, streams the telemetry live, and rolls everything into a 0-100 **Security Posture Score**.

| Module | What it checks | Request it makes |
| --- | --- | --- |
| `backend/app/headers_audit.py` | Grades Strict-Transport-Security, Content-Security-Policy, X-Frame-Options, Permissions-Policy and Referrer-Policy. Checks value quality, not just presence. | One normal HTTPS `GET` |
| `backend/app/ssl_inspector.py` | X.509 issuer, subject, validity and days remaining, key type, TLS version and cipher suite (parsed with `cryptography`). | One TLS handshake |
| `backend/app/dns_assets.py` | A, AAAA, MX, TXT, NS, CAA, SPF and DMARC, plus public subdomains from Certificate Transparency (crt.sh, CertSpotter fallback). | DNS lookups and one public CT query |
| `backend/app/reporter.py` | Standalone dark HUD `.html` report that matches the UI. | None |

**Score:** headers 55%, TLS 30%, DNS and email authentication 15%.

### Interface

- Sticky glass top bar with a live engine status badge and **Export Report**
- Target command bar with the **Initiate Audit** trigger
- Bento grid: posture gauge, live telemetry console, headers matrix, certificate expiry bar, CT asset table, DNS records
- Responsive down to phone width

<p align="center"><img src="docs/dashboard-mobile.png" alt="Mobile layout" width="300"></p>

### Standalone report

`Export Report` (or `GET /api/report?domain=...`) downloads a single self-contained HTML file. A sample is in [`reports/`](reports/sample-report-example.com.html).

![Report](docs/report.png)

## Quick start

Requires Python 3.10+ and Node.js 18+.

```bash
git clone https://github.com/mkx-official/web-recon-scanner.git
cd web-recon-scanner

# backend
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r backend/requirements-dev.txt
cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev          # http://127.0.0.1:5173 (proxies /api to :8000)
```

Or build once and let FastAPI serve the UI on a single port:

```bash
cd frontend && npm install && npm run build
cd ../backend && uvicorn app.main:app --host 127.0.0.1 --port 8000   # http://127.0.0.1:8000
```

### Docker

```bash
docker build -t reconpulse .
docker run --rm -p 8000:8000 reconpulse        # http://localhost:8000
```

## API

| Endpoint | Description |
| --- | --- |
| `GET /api/audit?domain=example.com` | Full audit as JSON |
| `GET /api/audit/stream?domain=example.com` | Server-sent events: live log lines, then the result |
| `GET /api/report?domain=example.com` | Standalone HTML report (download) |
| `GET /api/health` | Engine status |
| `GET /docs` | Interactive OpenAPI docs |

```bash
curl -s 'http://127.0.0.1:8000/api/audit?domain=example.com' | jq '.posture'
```

## Tests

```bash
pytest                 # offline unit and API tests
pytest -m live         # adds a real-network audit of example.com
```

## CLI scanner

The original command-line scanner still lives in `scanner.py` and `recon/`. It adds an opt-in TCP connect scan for authorized hosts, a rich terminal UI, and an HTML and JSON report.

```bash
pip install -r requirements-cli.txt
python scanner.py example.com                                  # passive checks only
python scanner.py scanme.nmap.org --active --ports top100      # port scan, authorized host
```

![CLI](docs/cli.png)

Options: `--active`, `--ports`, `--resolve`, `--concurrency`, `--delay`, `--timeout`, `-o PREFIX`, `--no-subdomains`, `--no-headers`, `--no-ssl`, `--plain`. Port scanning is **off by default**.

## Project layout

```
.
├── backend/app/        FastAPI app: headers_audit, ssl_inspector, dns_assets, scoring, reporter, security
├── frontend/           Vite + React + TypeScript + Tailwind HUD
├── reports/            Generated and sample HTML reports
├── tests/              pytest suite
├── recon/, scanner.py  CLI scanner
├── docs/               README images
└── Dockerfile
```

## Safety design

- The dashboard never port-scans, fuzzes or brute-forces. Every audit is passive.
- Targets are validated, and hosts that resolve to private, loopback or link-local addresses are refused (SSRF guard).
- Per-client cooldown and a concurrency cap keep the tool polite to targets and to CT logs.
- Data from third parties (CT names, headers) is HTML-escaped in the UI and the report.
- Known limit: the SSRF check resolves the name once before the audit, so it does not defend against DNS rebinding. Do not expose the API to the public internet.

## Legal and ethical use

Security testing without authorization is illegal in most countries, including Egypt (Anti-Cyber and Information Technology Crimes Law 175/2018) and under laws like the US CFAA and the UK Computer Misuse Act. Use ReconPulse on systems you own or have explicit written permission to assess. [scanme.nmap.org](https://nmap.org/scanme) is maintained by the Nmap project as an authorized test host for the CLI port scanner. This is a learning and self-assessment tool, not a full security audit.

## License

MIT
