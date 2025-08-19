import os
import socket
import ssl
import csv
import time
from datetime import datetime
from urllib.parse import urlparse

import requests

TEST_URLS = [
   # "https://www.youtube.com/",
   # "https://open.spotify.com/",
   # "https://www.netflix.com/",
    #"https://www.wikipedia.org/",
   # "https://example.com/",
   # "https://www.cloudflare.com/cdn-cgi/trace"
    "https://hydr0.org/"
   ,  # utile bach njibo diagnostic
]

# Les ports li katchouf 3lihom daba (TCP).
# hadchi ghir bach n3arf wach firewall khlaha wella sadaha, ma kaydirch bypass.
PORT_PROBES = {
    "google.com": [80, 443, 853],          # 853 = DoT (DNS over TLS)
    "cloudflare.com": [80, 443, 8443],     # 8443 bzf services TLS kayst3mlo
    "one.one.one.one": [53, 80, 443],      # 53 = DNS (TCP)
}

TIMEOUT = 8
REPORT_CSV = f"corp_network_audit_{int(time.time())}.csv"


def http_check(url: str, use_system_proxy: bool) -> dict:
    """
    Njarrbo ndir GET l URL b proxy dyal system wella bla proxy.
    Hna ma kan7awlo n3ayto 3la proxy, ghir bach n3arfo chi far9.
    """
    try:
        parsed = urlparse(url)
        start = time.time()
        if use_system_proxy:
            # requests katst3mel env vars par defaut
            proxies = None
            mode = "system-proxy"
        else:
            # hna kanmchiw direct, manst3mlo 7tta proxy
            proxies = {"http": None, "https": None}
            mode = "direct"

        r = requests.get(
            url,
            proxies=proxies,
            timeout=TIMEOUT,
            allow_redirects=True,
            verify=True,
            headers={"User-Agent": "CorpAudit/1.0"},
        )
        elapsed = round(time.time() - start, 2)
        return {
            "url": url,
            "mode": mode,
            "status": r.status_code,
            "final_url": r.url,
            "bytes": len(r.content),
            "elapsed_s": elapsed,
            "error": "",
        }
    except Exception as e:
        return {
            "url": url,
            "mode": "system-proxy" if use_system_proxy else "direct",
            "status": "",
            "final_url": "",
            "bytes": 0,
            "elapsed_s": "",
            "error": repr(e),
        }


def tcp_probe(host: str, port: int) -> dict:
    """
    Njarrbo ghir connect TCP l host:port bach n3arfo wach firewall khalih.
    Hadchi ma kaydir 7tta bypass – ghir test dial connectivity.
    """
    start = time.time()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(TIMEOUT)
    try:
        s.connect((host, port))
        elapsed = round(time.time() - start, 2)
        s.close()
        return {"host": host, "port": port, "reachable": True, "elapsed_s": elapsed, "error": ""}
    except Exception as e:
        return {"host": host, "port": port, "reachable": False, "elapsed_s": "", "error": repr(e)}
    finally:
        try:
            s.close()
        except:
            pass


def print_section(title: str):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def main():
    print_section("Corporate Network Access Audit (Safe, Non-bypass)")
    print(f"Started: {datetime.utcnow().isoformat()}Z")
    print("\nProxy li 3end l env (requests kayst3mlhom):")
    for k in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "NO_PROXY", "no_proxy"]:
        if k in os.environ:
            print(f"  {k} = {os.environ[k]}")
    print("\nHad script ghatdir:")
    print("  • tchecki sites b proxy dyal system")
    print("  • tchecki nfs sites bla proxy (direct)")
    print("  • t3ayet 3la ports mn berra bach t3arf wach maftou7in wella seddin")
 

    results = []

    # Tests HTTP(S)
    print_section("HTTP(S) Reachability Matrix")
    for url in TEST_URLS:
        r_sys = http_check(url, use_system_proxy=True)
        r_dir = http_check(url, use_system_proxy=False)
        results.extend([r_sys, r_dir])
        sys_ok = f"{r_sys.get('status') or 'ERR'}"
        dir_ok = f"{r_dir.get('status') or 'ERR'}"
        print(f"{url:55} | system-proxy: {sys_ok:>4} | direct: {dir_ok:>4}")

    # Tests dial ports
    print_section("Outbound Egress Port Probes (TCP connect only)")
    port_results = []
    for host, ports in PORT_PROBES.items():
        for p in ports:
            pr = tcp_probe(host, p)
            port_results.append(pr)
            status = "OPEN " if pr["reachable"] else "BLOCK"
            print(f"{host:22} : {p:5} -> {status} {('('+pr['error']+')') if pr['error'] else ''}")

    # Save rapport CSV
    print_section(f"Katkteb CSV report -> {REPORT_CSV}")
    with open(REPORT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["when_utc", datetime.utcnow().isoformat() + "Z"])
        writer.writerow([])
        writer.writerow(["HTTP TESTS"])
        writer.writerow(["url", "mode", "status", "final_url", "bytes", "elapsed_s", "error"])
        for r in results:
            writer.writerow([r["url"], r["mode"], r["status"], r["final_url"], r["bytes"], r["elapsed_s"], r["error"]])
        writer.writerow([])
        writer.writerow(["PORT PROBES"])
        writer.writerow(["host", "port", "reachable", "elapsed_s", "error"])
        for pr in port_results:
            writer.writerow([pr["host"], pr["port"], pr["reachable"], pr["elapsed_s"], pr["error"]])

    print("salinaaaaaaaaaa, sir tchuf csv report:")
    print("  • sites li proxy kaykhali wella kaymna3")
    print("  • ports li 3endhom sortie men network")
    print("  • far9 bin proxy vs direct")
    print("\nthaaalllaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
    

if __name__ == "__main__":
    main()
