"""TCP connect port scanner (active check).

Only run this against hosts you own or are explicitly authorized to scan,
such as scanme.nmap.org. Rate-limited with a concurrency cap and a small
delay between attempts.
"""
from __future__ import annotations

import asyncio

TOP20 = [21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 993, 995, 1723, 3306, 3389, 5900, 8080]
TOP50 = TOP20 + [
    20, 69, 79, 88, 106, 113, 119, 179, 199, 389, 427, 465, 512, 513, 514,
    515, 543, 544, 548, 554, 587, 631, 646, 873, 990, 1025, 1026, 1027, 1028, 1029,
]
TOP100 = TOP50 + [
    1080, 1099, 1433, 1443, 1521, 1720, 2000, 2001, 2049, 2121, 2375, 2376,
    3000, 3128, 3268, 3269, 3333, 4000, 4444, 4848, 5000, 5001, 5060, 5061,
    5432, 5555, 5601, 5672, 5901, 5985, 5986, 6000, 6379, 7001, 8000, 8008,
    8081, 8082, 8443, 8888, 9000, 9090, 9200, 9300, 9443, 10000, 11211, 27017,
]

COMMON_SERVICES = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http",
    110: "pop3", 143: "imap", 443: "https", 445: "smb", 465: "smtps",
    587: "smtp", 993: "imaps", 995: "pop3s", 3306: "mysql", 3389: "rdp",
    5432: "postgres", 5900: "vnc", 6379: "redis", 8080: "http-proxy",
    8443: "https-alt", 9200: "elasticsearch", 27017: "mongodb",
}


def parse_ports(spec: str) -> list[int]:
    spec = spec.strip().lower()
    if spec == "top20":
        return TOP20
    if spec == "top50":
        return TOP50
    if spec == "top100":
        return TOP100
    ports = sorted({int(p) for p in spec.split(",") if p.strip()})
    if not ports or any(p < 1 or p > 65535 for p in ports):
        raise ValueError(f"Invalid port list: {spec!r}")
    return ports


async def _check(host: str, port: int, timeout: float, sem: asyncio.Semaphore, delay: float) -> dict:
    async with sem:
        await asyncio.sleep(delay)
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
            banner = ""
            try:
                data = await asyncio.wait_for(reader.read(64), 1.0)
                banner = data.decode("utf-8", "replace").strip()
            except (asyncio.TimeoutError, Exception):
                pass
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            return {
                "port": port,
                "state": "open",
                "service": COMMON_SERVICES.get(port, "unknown"),
                "banner": banner[:64],
            }
        except Exception:
            return {"port": port, "state": "closed", "service": COMMON_SERVICES.get(port, ""), "banner": ""}


async def scan(host: str, port_list: list[int], concurrency: int = 50, timeout: float = 5.0, delay: float = 0.05) -> list[dict]:
    sem = asyncio.Semaphore(concurrency)
    results = await asyncio.gather(*(_check(host, p, timeout, sem, delay) for p in port_list))
    return sorted(results, key=lambda r: r["port"])
