#!/usr/bin/env python3
"""
web-recon-scanner — automated web recon & security scanner.

Runs an initial security assessment against a domain:
  1. Subdomain enumeration (passive, via crt.sh certificate transparency logs)
  2. Port scanning (active, gated behind --active)
  3. HTTP security header analysis
  4. SSL/TLS certificate check
  5. HTML + JSON report

Only scan domains you own or have written permission to test.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

from recon import subdomains, ports, headers, ssl_check, report


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="scanner",
        description="Automated web recon & security scanner. "
                    "Scan only domains you own or have written permission to test.",
    )
    p.add_argument("domain", help="Target domain, e.g. example.com")
    p.add_argument(
        "--active",
        action="store_true",
        help="Enable active checks (port scanning). Only use on hosts you are "
             "authorized to scan, e.g. scanme.nmap.org or your own servers.",
    )
    p.add_argument(
        "--ports",
        default="top50",
        help="Ports to scan: 'top20', 'top50', 'top100', or a comma list like 22,80,443 (default: top50)",
    )
    p.add_argument(
        "--resolve",
        action="store_true",
        help="Resolve discovered subdomains to IPs (makes DNS queries).",
    )
    p.add_argument("--concurrency", type=int, default=50, help="Max concurrent connections (default: 50)")
    p.add_argument("--timeout", type=float, default=5.0, help="Per-connection timeout in seconds (default: 5)")
    p.add_argument("--delay", type=float, default=0.05, help="Delay between connection attempts, seconds (default: 0.05)")
    p.add_argument("-o", "--output", default="report", help="Output file prefix (default: report -> report.html / report.json)")
    p.add_argument("--no-subdomains", action="store_true", help="Skip subdomain enumeration")
    p.add_argument("--no-headers", action="store_true", help="Skip HTTP security header analysis")
    p.add_argument("--no-ssl", action="store_true", help="Skip SSL certificate check")
    return p.parse_args()


async def run(args: argparse.Namespace) -> dict:
    results: dict = {"target": args.domain, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    if not args.no_subdomains:
        print(f"[*] Enumerating subdomains for {args.domain} (passive, CT logs)...")
        sub_info = await subdomains.enumerate(args.domain, resolve=args.resolve, timeout=args.timeout)
        results["subdomains"] = sub_info["subdomains"]
        results["subdomain_source"] = sub_info["source"]
        if sub_info["error"]:
            print(f"    [!] {sub_info['error']}")
        else:
            print(f"    -> {len(results['subdomains'])} subdomains found ({sub_info['source']})")
    else:
        results["subdomains"] = []

    if not args.no_headers:
        print(f"[*] Analyzing HTTP security headers on https://{args.domain} ...")
        results["headers"] = await headers.analyze(args.domain, timeout=args.timeout)
        grade = results["headers"].get("grade", "n/a")
        print(f"    -> grade {grade}")
    else:
        results["headers"] = {}

    if not args.no_ssl:
        print(f"[*] Checking SSL/TLS certificate for {args.domain}:443 ...")
        loop = asyncio.get_event_loop()
        results["ssl"] = await loop.run_in_executor(
            None, ssl_check.check, args.domain, 443, args.timeout
        )
        if results["ssl"].get("ok"):
            print(f"    -> valid, {results['ssl'].get('days_remaining')} days remaining")
        else:
            print(f"    -> {results['ssl'].get('error', 'no certificate')}")
    else:
        results["ssl"] = {}

    if args.active:
        port_list = ports.parse_ports(args.ports)
        print(f"[*] Scanning {len(port_list)} ports on {args.domain} "
              f"(concurrency={args.concurrency}, delay={args.delay}s)...")
        results["ports"] = await ports.scan(
            args.domain, port_list,
            concurrency=args.concurrency, timeout=args.timeout, delay=args.delay,
        )
        open_count = sum(1 for r in results["ports"] if r["state"] == "open")
        print(f"    -> {open_count} open ports")
    else:
        results["ports"] = None
        print("[i] Port scanning skipped. Re-run with --active on a host you are authorized to scan.")

    results["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return results


def main() -> int:
    args = parse_args()
    started = time.time()
    try:
        results = asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\n[!] Interrupted", file=sys.stderr)
        return 130

    json_path = Path(args.output).with_suffix(".json")
    html_path = Path(args.output).with_suffix(".html")
    json_path.write_text(json.dumps(results, indent=2))
    html_path.write_text(report.render_html(results))
    print(f"\n[+] Done in {time.time() - started:.1f}s")
    print(f"[+] JSON report: {json_path}")
    print(f"[+] HTML report: {html_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
