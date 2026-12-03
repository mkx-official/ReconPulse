"""Terminal presentation.

Uses `rich` when available for a polished console look; falls back to plain
text automatically (or with --plain) so the tool still works anywhere,
including in pipes and CI logs.
"""
from __future__ import annotations

try:
    from rich import box
    from rich.console import Console, Group
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    _RICH = True
except ImportError:  # pragma: no cover
    _RICH = False

ACCENT = "#00f0ff"
OK = "#10b981"
WARN = "#f59e0b"
BAD = "#f43f5e"
DIM = "#64748b"

def grade_style(grade: str) -> str:
    if grade in ("A+", "A", "B"):
        return OK
    if grade in ("C", "D"):
        return WARN
    if grade == "F":
        return BAD
    return DIM


class UI:
    def __init__(self, plain: bool = False):
        self.rich = _RICH and not plain
        self.console = Console(highlight=False) if self.rich else None

    # ---- generic ----
    def banner(self, target: str, active: bool) -> None:
        if not self.rich:
            print(f"web-recon-scanner -> {target}")
            return
        mode = Text("ACTIVE", style=f"bold {WARN}") if active else Text("PASSIVE", style=f"bold {OK}")
        body = Group(
            Text.assemble(("◉ ", f"bold {ACCENT}"), ("WEB RECON SCANNER", "bold white"), ("   passive-first security recon", DIM)),
            Text.assemble(("target  ", DIM), (target, "bold white"), ("    mode  ", DIM), mode),
        )
        self.console.print(Panel(body, border_style=ACCENT, box=box.ROUNDED, padding=(0, 2)))

    def step(self, n: int, total: int, text: str):
        """Context-free step header; returns nothing."""
        if not self.rich:
            print(f"[*] {text}")
            return
        self.console.print(Text.assemble((f" {n}/{total} ", f"bold black on {ACCENT}"), (f"  {text}", "bold white")))

    def result(self, text: str, level: str = "ok") -> None:
        if not self.rich:
            print(f"    -> {text}")
            return
        color = {"ok": OK, "warn": WARN, "bad": BAD, "info": DIM}[level]
        mark = {"ok": "✓", "warn": "!", "bad": "✗", "info": "·"}[level]
        self.console.print(Text.assemble(("      ", ""), (mark, f"bold {color}"), (f" {text}", color if level != "info" else DIM)))

    def info(self, text: str) -> None:
        if not self.rich:
            print(f"[i] {text}")
            return
        self.console.print(Text.assemble((" i ", f"bold white on {DIM}"), (f"  {text}", DIM)))

    # ---- final summary ----
    def summary(self, results: dict, elapsed: float, json_path, html_path) -> None:
        hdr = results.get("headers") or {}
        sslr = results.get("ssl") or {}
        subs = results.get("subdomains") or []
        ports = results.get("ports")
        if not self.rich:
            print(f"\n[+] Done in {elapsed:.1f}s")
            print(f"[+] JSON report: {json_path}")
            print(f"[+] HTML report: {html_path}")
            return

        grade = hdr.get("grade", "n/a") if hdr.get("checks") else "n/a"
        t = Table(box=box.SIMPLE_HEAD, border_style=DIM, header_style=f"bold {DIM}", pad_edge=False, expand=False)
        t.add_column("CHECK", style="white", no_wrap=True)
        t.add_column("RESULT", no_wrap=True)
        t.add_column("DETAIL", style=DIM)
        t.add_row("Security headers", Text(grade, style=f"bold {grade_style(grade)}"),
                  f"score {hdr.get('score', 0)}/{hdr.get('max_score', 0)}" if hdr.get("checks") else "skipped")
        if sslr.get("ok"):
            d = sslr["days_remaining"]
            t.add_row("TLS certificate", Text("valid", style=f"bold {OK if d >= 30 else WARN}"),
                      f"{d} days left · {sslr.get('protocol', '')} · {sslr.get('issuer', '')}")
        else:
            t.add_row("TLS certificate", Text("n/a", style=f"bold {DIM}"), sslr.get("error", "skipped"))
        t.add_row("Subdomains", Text(str(len(subs)), style=f"bold {ACCENT}"), results.get("subdomain_source") or "skipped")
        if ports is None:
            t.add_row("Port scan", Text("off", style=f"bold {DIM}"), "passive run (use --active on authorized hosts)")
        else:
            open_ports = [p for p in ports if p["state"] == "open"]
            t.add_row("Port scan", Text(f"{len(open_ports)} open", style=f"bold {WARN if open_ports else OK}"),
                      f"{len(ports)} ports scanned")
        parts = [t]
        if ports:
            open_ports = [p for p in ports if p["state"] == "open"]
            if open_ports:
                pt = Table(box=box.SIMPLE_HEAD, border_style=DIM, header_style=f"bold {DIM}", pad_edge=False)
                pt.add_column("PORT", style=f"bold {OK}", justify="right")
                pt.add_column("SERVICE", style="white")
                pt.add_column("BANNER", style=DIM, overflow="ellipsis", max_width=44)
                for p in open_ports:
                    pt.add_row(str(p["port"]), p["service"], p["banner"][:44])
                parts += [Text(""), pt]
        parts += [
            Text(""),
            Text.assemble(("html  ", DIM), (str(html_path), "underline white")),
            Text.assemble(("json  ", DIM), (str(json_path), "underline white")),
        ]
        self.console.print(Panel(Group(*parts), title=f"[bold {OK}]✓ scan complete[/] [dim]· {elapsed:.1f}s[/]",
                                 title_align="left", border_style=OK, box=box.ROUNDED, padding=(0, 2)))
