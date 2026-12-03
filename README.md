# web-recon-scanner

Automated web recon & security scanner. Point it at a domain and it runs an
initial security assessment in one command, then writes a clean HTML and JSON
report.

> **Use it only on domains you own or have written permission to test.**
> See [Legal & ethical use](#legal--ethical-use) below.

![terminal demo](demo/terminal-demo.png)

## What it does

| Module | Check | Type |
| --- | --- | --- |
| `recon/subdomains.py` | Subdomain enumeration from crt.sh certificate-transparency logs | Passive |
| `recon/headers.py` | Grades HTTP security headers (HSTS, CSP, X-Frame-Options, ...) A+ to F | Single request |
| `recon/ssl_check.py` | SSL/TLS certificate validity, issuer, expiry, protocol and cipher | Single handshake |
| `recon/ports.py` | TCP connect scan of common ports with banner grabbing, **off by default** | Active |
| `recon/report.py` | Renders the findings as HTML and JSON reports | - |

Everything runs concurrently with `asyncio` + `aiohttp`, with a concurrency
cap and a small delay between connection attempts, so the tool stays polite
to the target.

## Install

```bash
git clone https://github.com/mkx-official/web-recon-scanner.git
cd web-recon-scanner
pip install -r requirements.txt
```

## Usage

Passive checks only (safe default, no port scanning):

```bash
python scanner.py example.com
```

Full assessment on a host you are authorized to scan:

```bash
python scanner.py scanme.nmap.org --active --ports top100 --resolve -o report
```

This writes `report.html` and `report.json`.

### Options

```
--active            enable port scanning (authorized hosts only)
--ports SPEC        top20 | top50 | top100 | comma list like 22,80,443
--resolve           resolve discovered subdomains to IPs (DNS queries)
--concurrency N     max concurrent connections (default 50)
--delay SECONDS     delay between connection attempts (default 0.05)
--timeout SECONDS   per-connection timeout (default 5)
-o, --output PREFIX output file prefix (default: report)
--no-subdomains     skip subdomain enumeration
--no-headers        skip header analysis
--no-ssl            skip the SSL check
```

## Docker

```bash
docker build -t web-recon-scanner .
docker run --rm web-recon-scanner example.com
docker run --rm web-recon-scanner scanme.nmap.org --active
```

To keep the reports, mount a volume:

```bash
docker run --rm -v "$PWD/out:/out" web-recon-scanner example.com -o /out/report
```

## Example report

![HTML report](demo/html-report.png)

## Project layout

```
web-recon-scanner/
├── scanner.py            # CLI entry point, orchestrates the checks
├── recon/
│   ├── subdomains.py     # crt.sh certificate-transparency lookup
│   ├── ports.py          # async TCP connect scanner (active, opt-in)
│   ├── headers.py        # security header grader
│   ├── ssl_check.py      # certificate / TLS inspector
│   └── report.py         # HTML + JSON report rendering
├── demo/                 # screenshots used in this README
├── Dockerfile
└── requirements.txt
```

## Legal & ethical use

Port scanning and security testing without authorization is illegal in most
countries, including Egypt (Anti-Cyber and Information Technology Crimes Law
175/2018) and under laws like the US CFAA and the UK Computer Misuse Act.

- Run the default passive mode freely: it only queries public
  certificate-transparency logs and makes the same HTTPS requests a browser
  would.
- Use `--active` **only** on systems you own or have explicit written
  permission to test. [scanme.nmap.org](https://nmap.org/scanme) is a host
  the Nmap project maintains exactly for this purpose.
- This tool is a starting point for learning and self-assessment, not a full
  security audit.

## License

MIT
