"""Standalone dark HUD HTML report (single file, no JavaScript)."""
from __future__ import annotations

import math

from jinja2 import Environment, select_autoescape

_env = Environment(autoescape=select_autoescape(default=True, default_for_string=True))
_env.filters["tone"] = lambda g: {"A+": "ok", "A": "ok", "B": "ok", "C": "warn", "D": "warn"}.get(g, "bad" if g == "F" else "na")

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ReconPulse report - {{ r.domain }}</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:dark;--void:#05070A;--panel:rgba(10,15,26,.85);--cy:#00F0FF;--ok:#10B981;--warn:#F59E0B;--bad:#F43F5E;--mute:#8A97AD;--dim:#566175;--line:rgba(0,240,255,.15)}
*{box-sizing:border-box}
body{margin:0;background:var(--void);color:#E5EDF7;font-family:'Space Grotesk',system-ui,sans-serif;line-height:1.5;
background-image:radial-gradient(rgba(0,240,255,.12) 1px,transparent 1px),radial-gradient(900px 500px at 15% -10%,rgba(0,240,255,.10),transparent 60%),radial-gradient(800px 500px at 100% 0,rgba(16,185,129,.06),transparent 60%);
background-size:26px 26px,auto,auto;background-attachment:fixed}
.mono,code{font-family:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}
.wrap{max-width:1120px;margin:0 auto;padding:28px 22px 50px}
.bar{display:flex;justify-content:space-between;align-items:center;margin-bottom:24px}
.brand{font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:14px}.brand b{color:var(--cy)}
.badge{display:inline-flex;align-items:center;gap:7px;font-size:11px;letter-spacing:.12em;text-transform:uppercase;padding:5px 12px;border-radius:99px;border:1px solid var(--line);color:var(--mute)}
.badge i{width:7px;height:7px;border-radius:50%;background:var(--ok);box-shadow:0 0 10px var(--ok)}
.grid{display:grid;grid-template-columns:repeat(12,1fr);gap:16px}
.card{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px 22px;backdrop-filter:blur(14px)}
.card::before,.card::after{content:"";position:absolute;width:14px;height:14px;border:2px solid var(--cy);opacity:.8}
.card::before{top:-1px;left:-1px;border-right:0;border-bottom:0;border-top-left-radius:14px}
.card::after{bottom:-1px;right:-1px;border-left:0;border-top:0;border-bottom-right-radius:14px}
.lbl{font-size:10px;letter-spacing:.24em;text-transform:uppercase;color:var(--dim);font-weight:600;margin-bottom:12px}
.c4{grid-column:span 4}.c5{grid-column:span 5}.c7{grid-column:span 7}.c8{grid-column:span 8}.c12{grid-column:span 12}
h1{margin:0 0 4px;font-size:clamp(26px,4.4vw,40px);letter-spacing:-.02em}
.meta{color:var(--mute);font-size:13px}
.gauge{display:grid;place-items:center;position:relative}
.gauge svg{width:190px;height:190px;transform:rotate(-90deg)}
.gauge .c{position:absolute;text-align:center}.gauge .n{font-size:52px;font-weight:700;line-height:1}.gauge .g{font-size:12px;color:var(--mute);letter-spacing:.2em;margin-top:6px}
.ok{--c:var(--ok)}.warn{--c:var(--warn)}.bad{--c:var(--bad)}.na{--c:var(--dim)}
.tint{color:var(--c)}
table{width:100%;border-collapse:collapse;font-size:13px}
th{font-size:10px;letter-spacing:.18em;text-transform:uppercase;color:var(--dim);text-align:left;padding:8px 10px;border-bottom:1px solid var(--line)}
td{padding:10px;border-bottom:1px solid rgba(255,255,255,.05);vertical-align:top}tr:last-child td{border-bottom:0}
.pill{display:inline-block;font-size:11px;font-weight:700;padding:2px 10px;border-radius:99px;color:var(--c);border:1px solid color-mix(in srgb,var(--c) 40%,transparent);background:color-mix(in srgb,var(--c) 12%,transparent)}
.note{color:var(--mute);font-size:12px;display:block;margin-top:2px}.val{display:block;color:var(--dim);font-size:11px;word-break:break-all;margin-top:2px}
.prog{height:10px;border-radius:9px;background:rgba(255,255,255,.07);overflow:hidden;margin:10px 0 6px}.prog i{display:block;height:100%;background:linear-gradient(90deg,var(--cy),var(--c));border-radius:9px}
.kv{display:grid;grid-template-columns:120px 1fr;gap:8px 12px;font-size:13px}.kv .k{color:var(--dim);font-size:11px;letter-spacing:.14em;text-transform:uppercase}
.kv .v{word-break:break-all}
.tags span{display:inline-block;margin:0 6px 6px 0;padding:3px 9px;border-radius:7px;border:1px solid var(--line);font-size:12px;color:#BFD0E4}
.empty{color:var(--mute);font-size:13px}
footer{margin-top:28px;color:var(--dim);font-size:12px;border-top:1px solid var(--line);padding-top:16px}
@media(max-width:820px){.c4,.c5,.c7,.c8{grid-column:span 12}.kv{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<div class="bar"><div class="brand">Recon<b>Pulse</b></div><span class="badge"><i></i>Audit complete</span></div>
<div class="grid">
<div class="card c8"><div class="lbl">Attack surface intelligence report</div><h1 class="mono">{{ r.domain }}</h1>
<div class="meta">Generated {{ r.generated_at }} &middot; {{ r.elapsed_s }}s &middot; passive, defensive checks only</div>
<div style="margin-top:20px" class="kv">
<div class="k">Headers</div><div class="v">{{ r.posture.breakdown.headers }}/100 <span class="pill {{ r.headers.grade|tone }}">{{ r.headers.grade }}</span></div>
<div class="k">TLS</div><div class="v">{{ r.posture.breakdown.tls }}/100</div>
<div class="k">DNS / email</div><div class="v">{{ r.posture.breakdown.dns }}/100</div>
<div class="k">Assets</div><div class="v">{{ r.dns.asset_total or 0 }} public subdomains via {{ r.dns.ct_source or 'n/a' }}</div></div></div>
<div class="card c4 {{ r.posture.grade|tone }}"><div class="lbl">Security posture score</div><div class="gauge">
<svg viewBox="0 0 190 190"><circle cx="95" cy="95" r="80" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="12"/>
<circle cx="95" cy="95" r="80" fill="none" stroke="var(--c)" stroke-width="12" stroke-linecap="round" stroke-dasharray="{{ dash }} {{ circ }}" style="filter:drop-shadow(0 0 8px var(--c))"/></svg>
<div class="c"><div class="n tint">{{ r.posture.score }}</div><div class="g">GRADE {{ r.posture.grade }}</div></div></div></div>

<div class="card c12"><div class="lbl">HTTP security headers matrix</div>
{% if r.headers.ok %}<table><tr><th>Header</th><th>Status</th><th>Assessment</th><th>Points</th></tr>
{% for c in r.headers.checks %}<tr class="{{ {'pass':'ok','warn':'warn','fail':'bad'}[c.status] }}"><td><code>{{ c.name }}</code>{% if c.value %}<span class="val mono">{{ c.value[:140] }}</span>{% endif %}</td>
<td><span class="pill">{{ c.status|upper }}</span></td><td>{{ c.note }}<span class="note">{{ c.why }}</span></td><td class="mono">{{ c.earned }}/{{ c.weight }}</td></tr>{% endfor %}</table>
{% for d in r.headers.disclosure %}<p class="note mono">Info disclosure &middot; {{ d }}</p>{% endfor %}
{% else %}<div class="empty">Headers unavailable: {{ r.headers.error }}</div>{% endif %}</div>

<div class="card c5 {{ 'ok' if (r.tls.days_remaining or 0) >= 30 else 'warn' }}"><div class="lbl">X.509 certificate</div>
{% if r.tls.ok %}<div class="mono tint" style="font-size:30px;font-weight:600">{{ r.tls.days_remaining }} <span style="font-size:13px;color:var(--mute)">days left</span></div>
<div class="prog"><i style="width:{{ r.tls.elapsed_pct }}%"></i></div><div class="note">{{ r.tls.not_before }} &rarr; {{ r.tls.not_after }}</div>
<div class="kv" style="margin-top:14px"><div class="k">Subject</div><div class="v mono">{{ r.tls.subject }}</div><div class="k">Issuer</div><div class="v">{{ r.tls.issuer }}</div>
<div class="k">Protocol</div><div class="v mono">{{ r.tls.protocol }}</div><div class="k">Cipher</div><div class="v mono">{{ r.tls.cipher }}</div>
<div class="k">Key</div><div class="v mono">{{ r.tls.key }} / {{ r.tls.signature }}</div></div>
{% for f in r.tls.findings %}<p class="note" style="color:var(--warn)">{{ f }}</p>{% endfor %}
{% else %}<div class="empty">{{ r.tls.error }}</div>{% endif %}</div>

<div class="card c7"><div class="lbl">DNS records</div>
{% if r.dns.ok %}<div class="kv">{% for t in ['A','AAAA','MX','NS','TXT','CAA'] %}<div class="k">{{ t }}</div><div class="v mono">{% for v in r.dns.records.get(t, [])[:4] %}{{ v[:90] }}<br>{% else %}<span class="empty">none</span>{% endfor %}</div>{% endfor %}
<div class="k">Email auth</div><div class="v"><span class="pill {{ 'ok' if r.dns.email_auth.spf else 'bad' }}">SPF</span> <span class="pill {{ 'ok' if r.dns.email_auth.dmarc else 'bad' }}">DMARC{% if r.dns.email_auth.dmarc_policy %} p={{ r.dns.email_auth.dmarc_policy }}{% endif %}</span> <span class="pill {{ 'ok' if r.dns.email_auth.caa else 'warn' }}">CAA</span></div></div>
{% else %}<div class="empty">DNS unavailable: {{ r.dns.error }}</div>{% endif %}</div>

<div class="card c12"><div class="lbl">Certificate transparency asset table &middot; {{ r.dns.asset_total or 0 }} found</div>
{% if r.dns.assets %}<table><tr><th>Subdomain</th><th>Status</th><th>IPv4</th></tr>
{% for a in r.dns.assets %}<tr><td class="mono">{{ a.name }}</td><td><span class="pill {{ 'ok' if a.live else 'na' }}">{{ 'LIVE' if a.live else 'NO A RECORD' }}</span></td><td class="mono">{{ a.ips|join(', ') }}</td></tr>{% endfor %}</table>
{% if r.dns.asset_total > r.dns.assets|length %}<p class="note">Showing {{ r.dns.assets|length }} of {{ r.dns.asset_total }}.</p>{% endif %}
{% else %}<div class="empty">No public subdomains found{% if r.dns.ct_error %} ({{ r.dns.ct_error }}){% endif %}.</div>{% endif %}</div>
</div>
<footer>ReconPulse performs passive, defensive checks only. Audit domains you own or are authorized to assess. Not a full security audit.</footer>
</div></body></html>"""

_tpl = _env.from_string(TEMPLATE)


def render_report(result: dict) -> str:
    circ = 2 * math.pi * 80
    dash = circ * max(0, min(100, result["posture"]["score"])) / 100
    return _tpl.render(r=_Obj(result), dash=f"{dash:.1f}", circ=f"{circ:.1f}")


class _Obj(dict):
    """dict with attribute access so templates read naturally (r.tls.ok)."""

    def __getattr__(self, k):
        try:
            v = self[k]
        except KeyError:
            return None
        return _Obj(v) if isinstance(v, dict) else v
