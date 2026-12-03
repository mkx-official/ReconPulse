"""HTML report rendering.

Produces one self-contained HTML file (no JavaScript, no external requests
except an optional web font that falls back to system fonts offline).
"""
from __future__ import annotations

import html
import json
import math

_CSS = """
:root{
  color-scheme:dark;
  --void:#05070A; --ink:#E2E8F0; --mute:#8892A6; --dim:#5B657A;
  --line:rgba(255,255,255,.07); --glass:rgba(255,255,255,.035);
  --indigo:#00B8CC; --indigo2:#00F0FF; --green:#10B981; --amber:#F59E0B; --rose:#F43F5E;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0;color:var(--ink);background:var(--void);
  font-family:'Plus Jakarta Sans',ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
  background-image:
    radial-gradient(1100px 600px at 12% -10%,rgba(0,240,255,.18),transparent 60%),
    radial-gradient(900px 500px at 105% 8%,rgba(16,185,129,.09),transparent 60%),
    radial-gradient(800px 600px at 50% 120%,rgba(244,63,94,.07),transparent 60%);
  background-attachment:fixed;-webkit-font-smoothing:antialiased;line-height:1.55;
}
body::before{
  content:"";position:fixed;inset:0;pointer-events:none;
  background-image:linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px);
  background-size:48px 48px;
  -webkit-mask-image:radial-gradient(ellipse at 50% 0%,#000 15%,transparent 70%);
  mask-image:radial-gradient(ellipse at 50% 0%,#000 15%,transparent 70%);
}
.wrap{position:relative;max-width:1080px;margin:0 auto;padding:44px 24px 56px}
.mono,code{font-family:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.label{font-size:10px;font-weight:700;letter-spacing:.22em;text-transform:uppercase;color:var(--dim)}

/* header */
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:30px}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;letter-spacing:.01em}
.logo{width:30px;height:30px;border-radius:9px;display:grid;place-items:center;
  background:linear-gradient(135deg,#00F0FF,#10B981);box-shadow:0 8px 24px -8px var(--indigo)}
.logo svg{width:16px;height:16px}
.pill{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:var(--glass);
  border-radius:999px;padding:5px 12px;font-size:11px;color:var(--mute);font-weight:600}
.dot{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 10px var(--green)}

.hero{display:grid;grid-template-columns:1fr auto;gap:32px;align-items:center;margin-bottom:22px}
.hero h1{margin:6px 0 8px;font-size:clamp(28px,5vw,46px);line-height:1.08;letter-spacing:-.025em;font-weight:800;word-break:break-word}
.hero h1 span{background:linear-gradient(120deg,#fff 20%,var(--indigo2));-webkit-background-clip:text;background-clip:text;color:transparent}
.meta{color:var(--mute);font-size:13px}
.meta b{color:var(--ink);font-weight:600}

/* grade ring */
.ring{position:relative;width:150px;height:150px;flex:none}
.ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.ring .track{stroke:rgba(255,255,255,.07)}
.ring .center{position:absolute;inset:0;display:grid;place-content:center;text-align:center}
.ring .g{font-size:46px;font-weight:800;line-height:1;letter-spacing:-.03em}
.ring .s{font-size:11px;color:var(--mute);margin-top:4px}
.c-ok{--c:var(--green)} .c-warn{--c:var(--amber)} .c-bad{--c:var(--rose)} .c-na{--c:var(--dim)}
.ring .g,.tile .v.tint{color:var(--c)}

/* stat tiles */
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:0 0 30px}
.glass{border:1px solid var(--line);background:var(--glass);border-radius:18px;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 20px 50px -22px rgba(0,0,0,.75);backdrop-filter:blur(18px)}
.tile{padding:18px 20px;position:relative;overflow:hidden}
.tile::after{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,var(--c,var(--indigo)),transparent);opacity:.7}
.tile .v{font-size:30px;font-weight:800;letter-spacing:-.02em;margin-top:6px}
.tile .h{font-size:12px;color:var(--mute);margin-top:2px}

/* sections */
section{margin-bottom:26px}
.sec-h{display:flex;align-items:center;gap:12px;margin:0 0 12px}
.sec-h h2{margin:0;font-size:17px;font-weight:700;letter-spacing:-.01em}
.sec-h .n{margin-left:auto;font-size:12px;color:var(--mute)}
.sec-h .ico{width:30px;height:30px;border-radius:9px;display:grid;place-items:center;
  background:rgba(0,240,255,.14);border:1px solid rgba(0,240,255,.3);color:var(--indigo2);font-size:14px}
.card{padding:6px 0;overflow:hidden}
.pad{padding:18px 22px}

table{width:100%;border-collapse:collapse;font-size:13.5px}
th{font-size:10px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--dim);text-align:left;padding:12px 22px;border-bottom:1px solid var(--line)}
td{padding:13px 22px;border-bottom:1px solid var(--line);vertical-align:middle}
tr:last-child td{border-bottom:0}
tbody tr:hover td{background:rgba(255,255,255,.02)}
td code{font-size:12.5px;color:#BFF7FF}
.why{color:var(--mute)}
.val{display:block;margin-top:3px;font-size:11.5px;color:var(--dim);word-break:break-all}

.badge{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;font-size:11.5px;font-weight:700;
  color:var(--c);background:color-mix(in srgb,var(--c) 13%,transparent);border:1px solid color-mix(in srgb,var(--c) 32%,transparent)}
.badge::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--c)}

.bar{height:8px;border-radius:99px;background:rgba(255,255,255,.07);overflow:hidden;margin-top:14px}
.bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--c),color-mix(in srgb,var(--c) 55%,#fff))}
.kv{display:grid;grid-template-columns:160px 1fr;gap:0}
.kv>div{padding:13px 22px;border-bottom:1px solid var(--line);font-size:13.5px}
.kv>div:nth-last-child(-n+2){border-bottom:0}
.kv .k{color:var(--dim);font-size:11px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;padding-top:15px}

.note{display:flex;gap:10px;align-items:flex-start;margin:10px 0 0;padding:12px 16px;border-radius:12px;font-size:13px;
  color:var(--ink);background:color-mix(in srgb,var(--c) 9%,transparent);border:1px solid color-mix(in srgb,var(--c) 28%,transparent)}
.note b{color:var(--c);font-weight:700;font-size:11px;letter-spacing:.14em;text-transform:uppercase;padding-top:2px}

.chips{display:flex;flex-wrap:wrap;gap:8px;padding:18px 22px}
.chip{border:1px solid var(--line);background:rgba(255,255,255,.04);border-radius:999px;padding:5px 12px;
  font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:#CBD5E1}
.chip em{font-style:normal;color:var(--dim);margin-left:8px}
.empty{padding:22px;color:var(--mute);font-size:13.5px}
.port{display:inline-block;min-width:54px;text-align:center;padding:3px 10px;border-radius:8px;font-weight:700;
  font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace;font-size:12.5px;color:var(--green);
  background:rgba(16,185,129,.12);border:1px solid rgba(16,185,129,.3)}
.banner{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:var(--mute);word-break:break-all}

footer{margin-top:40px;padding-top:20px;border-top:1px solid var(--line);color:var(--dim);font-size:12px;display:flex;
  justify-content:space-between;gap:16px;flex-wrap:wrap}

@media(max-width:760px){
  .wrap{padding:28px 16px 40px}
  .hero{grid-template-columns:1fr}
  .ring{width:128px;height:128px}
  .tiles{grid-template-columns:repeat(2,1fr)}
  th,td{padding:11px 14px}
  .kv{grid-template-columns:1fr}
  .kv .k{border-bottom:0;padding-bottom:0}
  .scroll{overflow-x:auto}
}
@media print{
  body{background:#fff;color:#111} body::before{display:none}
  .glass{box-shadow:none;background:#fff}
}
"""

_FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
          '<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600'
          '&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">')

_LOGO = ('<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/>'
         '<path d="m20 20-3.5-3.5"/></svg>')


def _e(value) -> str:
    return html.escape(str(value))


def _tone(grade: str) -> str:
    if grade in ("A+", "A", "B"):
        return "c-ok"
    if grade in ("C", "D"):
        return "c-warn"
    if grade == "F":
        return "c-bad"
    return "c-na"


def _badge(tone: str, text: str) -> str:
    return f'<span class="badge {tone}">{_e(text)}</span>'


def _heading(icon: str, title: str, count: str = "") -> str:
    n = f'<span class="n">{_e(count)}</span>' if count else ""
    return f'<div class="sec-h"><span class="ico">{icon}</span><h2>{_e(title)}</h2>{n}</div>'


def _ring(grade: str, score, max_score) -> str:
    tone = _tone(grade)
    r = 62
    circ = 2 * math.pi * r
    frac = (score / max_score) if max_score else 0
    dash = circ * max(0.0, min(1.0, frac))
    sub = f"{score}/{max_score}" if max_score else "no data"
    return f"""<div class="ring {tone}">
<svg viewBox="0 0 150 150"><circle class="track" cx="75" cy="75" r="{r}" fill="none" stroke-width="10"/>
<circle cx="75" cy="75" r="{r}" fill="none" stroke="var(--c)" stroke-width="10" stroke-linecap="round"
 stroke-dasharray="{dash:.1f} {circ:.1f}" style="filter:drop-shadow(0 0 8px var(--c))"/></svg>
<div class="center"><div class="g">{_e(grade)}</div><div class="s">{_e(sub)}</div></div></div>"""


def _tile(label: str, value, hint: str, tone: str = "") -> str:
    tint = " tint" if tone else ""
    return (f'<div class="glass tile {tone}"><div class="label">{_e(label)}</div>'
            f'<div class="v{tint}">{_e(value)}</div><div class="h">{_e(hint)}</div></div>')


def render_html(results: dict) -> str:
    target = _e(results.get("target", ""))
    hdr = results.get("headers") or {}
    sslr = results.get("ssl") or {}
    subs = results.get("subdomains") or []
    ports = results.get("ports")

    grade = hdr.get("grade", "n/a") if hdr.get("checks") else "n/a"
    score = hdr.get("score", 0)
    max_score = hdr.get("max_score", 0)

    # --- summary tiles ---
    tiles = [_tile("Header grade", grade, f"score {score}/{max_score}" if max_score else "not analyzed", _tone(grade))]
    if sslr.get("ok"):
        d = sslr["days_remaining"]
        tiles.append(_tile("Certificate", f"{d} d", "until expiry", "c-ok" if d >= 30 else "c-warn"))
    else:
        tiles.append(_tile("Certificate", "n/a", "not checked or invalid", "c-na"))
    tiles.append(_tile("Subdomains", len(subs), results.get("subdomain_source") or "passive CT logs", "c-ok" if subs else "c-na"))
    if ports is None:
        tiles.append(_tile("Open ports", "off", "passive run (no --active)", "c-na"))
    else:
        open_n = sum(1 for p in ports if p["state"] == "open")
        tiles.append(_tile("Open ports", open_n, f"of {len(ports)} scanned", "c-warn" if open_n else "c-ok"))

    parts = [f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recon report - {target}</title>{_FONTS}<style>{_CSS}</style></head><body><div class="wrap">
<div class="top"><div class="brand"><span class="logo">{_LOGO}</span>web-recon-scanner</div>
<span class="pill"><span class="dot"></span>Scan complete</span></div>
<div class="hero"><div><div class="label">Security recon report</div>
<h1><span>{target}</span></h1>
<div class="meta">Started <b>{_e(results.get('started_at',''))}</b> &middot; finished <b>{_e(results.get('finished_at',''))}</b></div></div>
{_ring(grade, score, max_score)}</div>
<div class="tiles">{''.join(tiles)}</div>
"""]

    # --- headers ---
    parts.append("<section>" + _heading("&#9776;", "HTTP security headers",
                 f"{hdr.get('url','')} \u00b7 HTTP {hdr.get('status','')}" if hdr.get("checks") else ""))
    if hdr.get("checks"):
        tone = _tone(grade)
        pct = round(100 * score / max_score) if max_score else 0
        parts.append(f'<div class="glass card"><div class="pad {tone}"><div class="label">Header coverage</div>'
                     f'<div class="bar"><i style="width:{pct}%"></i></div></div><div class="scroll">'
                     "<table><thead><tr><th>Header</th><th>Status</th><th>Why it matters</th></tr></thead><tbody>")
        for c in hdr["checks"]:
            val = f'<span class="val">{_e(c["value"][:120])}</span>' if c.get("value") else ""
            badge = _badge("c-ok", "present") if c["present"] else _badge("c-bad", "missing")
            parts.append(f"<tr><td><code>{_e(c['header'])}</code>{val}</td><td>{badge}</td>"
                         f'<td class="why">{_e(c["why"])}</td></tr>')
        parts.append("</tbody></table></div></div>")
        for f in hdr.get("findings", []):
            parts.append(f'<div class="note c-warn"><b>Info</b><span>{_e(f)}</span></div>')
    else:
        parts.append(f'<div class="glass empty">Skipped or unreachable. {_e(hdr.get("error",""))}</div>')
    parts.append("</section>")

    # --- ssl ---
    parts.append("<section>" + _heading("&#128274;", "SSL/TLS certificate"))
    if sslr.get("ok"):
        days = sslr["days_remaining"]
        tone = "c-ok" if days >= 30 else "c-warn"
        parts.append(f"""<div class="glass card"><div class="kv">
<div class="k">Subject</div><div>{_e(sslr['subject_cn'])}</div>
<div class="k">Issuer</div><div>{_e(sslr['issuer'])}</div>
<div class="k">Validity</div><div>{_e(sslr['not_before'])} &rarr; {_e(sslr['not_after'])} &nbsp;{_badge(tone, f'{days} days left')}</div>
<div class="k">Protocol</div><div><span class="mono">{_e(sslr['protocol'])}</span> &middot; <span class="mono">{_e(sslr['cipher'])}</span></div>
<div class="k">Alt names</div><div>{sslr['san_count']} <span class="why">(e.g. {_e(', '.join(sslr['sans'][:5]))})</span></div>
</div></div>""")
        for f in sslr.get("findings", []):
            parts.append(f'<div class="note c-warn"><b>Warning</b><span>{_e(f)}</span></div>')
    else:
        parts.append(f'<div class="glass empty">{_e(sslr.get("error", "skipped"))}</div>')
    parts.append("</section>")

    # --- subdomains ---
    parts.append("<section>" + _heading("&#9741;", "Subdomains", f"{len(subs)} found"))
    if subs:
        chips = "".join(
            f'<span class="chip">{_e(s["name"])}' + (f'<em>{_e(s["ip"])}</em>' if s.get("ip") else "") + "</span>"
            for s in subs[:200])
        more = (f'<div class="empty">&hellip; {len(subs) - 200} more in the JSON report.</div>'
                if len(subs) > 200 else "")
        parts.append(f'<div class="glass"><div class="chips">{chips}</div>{more}</div>')
    else:
        parts.append('<div class="glass empty">None found or skipped.</div>')
    parts.append("</section>")

    # --- ports ---
    if ports is None:
        parts.append("<section>" + _heading("&#9889;", "Port scan", "off") +
                     '<div class="glass empty">Skipped (passive run). Re-run with <code>--active</code> on an authorized host.</div></section>')
    else:
        open_ports = [p for p in ports if p["state"] == "open"]
        parts.append("<section>" + _heading("&#9889;", "Port scan", f"{len(open_ports)} open of {len(ports)} scanned"))
        if open_ports:
            parts.append('<div class="glass card"><div class="scroll"><table><thead><tr><th>Port</th><th>Service</th><th>Banner</th></tr></thead><tbody>')
            for p in open_ports:
                parts.append(f'<tr><td><span class="port">{p["port"]}</span></td><td>{_e(p["service"])}</td>'
                             f'<td><span class="banner">{_e(p["banner"][:60])}</span></td></tr>')
            parts.append("</tbody></table></div></div>")
        else:
            parts.append('<div class="glass empty">No open ports found.</div>')
        parts.append("</section>")

    parts.append("""<footer><span>Only scan domains you own or have written permission to test. This report is a starting point, not a full security audit.</span>
<span>web-recon-scanner &middot; MIT</span></footer></div></body></html>""")
    return "\n".join(parts)


def render_json(results: dict) -> str:
    return json.dumps(results, indent=2)
