"""Tunnel watchdog — keeps the public link alive.

Every 60s: if the URL in tunnel_url.txt no longer answers, kill any
cloudflared and start a fresh quick tunnel; the new URL always lands in
tunnel_url.txt. Run it instead of tunnel.py when you want the link to
survive hiccups:

    python tunnel_keeper.py
"""
import re
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
URL_FILE = ROOT / "tunnel_url.txt"
CLOUDFLARED = r"C:\Program Files (x86)\cloudflared\cloudflared.exe"
LOCAL = "http://localhost:8765"
CHECK_SECONDS = 60


def url_alive(url: str) -> bool:
    try:
        req = urllib.request.Request(url, method="HEAD",
                                     headers={"User-Agent": "TasMap-keeper"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status < 500
    except Exception:
        return False


def start_tunnel() -> subprocess.Popen | None:
    subprocess.run(["taskkill", "/IM", "cloudflared.exe", "/F"],
                   capture_output=True)
    proc = subprocess.Popen(
        [CLOUDFLARED, "tunnel", "--url", LOCAL, "--no-autoupdate"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace")
    deadline = time.time() + 90
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
        if m:
            URL_FILE.write_text(m.group(0) + "\n", encoding="utf-8")
            print(f"[keeper] tunnel up: {m.group(0)}", flush=True)
            return proc
    print("[keeper] tunnel failed to start", flush=True)
    return None


GRACE_SECONDS = 90    # new tunnels need DNS propagation before they answer
STRIKES = 3           # only restart after this many consecutive failures


def main():
    proc = None
    started_at = 0.0
    strikes = 0
    while True:
        url = (URL_FILE.read_text(encoding="utf-8").strip()
               if URL_FILE.exists() else "")
        if not url_alive(LOCAL):
            print("[keeper] local server down — start server.py first; waiting",
                  flush=True)
            time.sleep(CHECK_SECONDS)
            continue
        if url and time.time() - started_at < GRACE_SECONDS:
            time.sleep(CHECK_SECONDS)   # young tunnel: let DNS settle
            continue
        if url and url_alive(url):
            if strikes:
                print("[keeper] link healthy again", flush=True)
            strikes = 0
        else:
            strikes += 1
            print(f"[keeper] link check failed ({strikes}/{STRIKES}): "
                  f"{url or 'no url'}", flush=True)
            if strikes >= STRIKES or not url:
                proc = start_tunnel()
                started_at = time.time()
                strikes = 0
        time.sleep(CHECK_SECONDS)


if __name__ == "__main__":
    main()
