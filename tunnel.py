"""Start a Cloudflare quick tunnel to TasMap so the field app works on
mobile data (no account needed; URL changes each time the tunnel restarts).

Run:  python tunnel.py
The public URL is printed and written to tunnel_url.txt.
Stop with Ctrl+C (or kill the cloudflared process).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
URL_FILE = ROOT / "tunnel_url.txt"
CLOUDFLARED = r"C:\Program Files (x86)\cloudflared\cloudflared.exe"
LOCAL = "http://localhost:8765"


def main():
    proc = subprocess.Popen(
        [CLOUDFLARED, "tunnel", "--url", LOCAL, "--no-autoupdate"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace")
    url = None
    try:
        for line in proc.stdout:
            if url is None:
                m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
                if m:
                    url = m.group(0)
                    URL_FILE.write_text(url + "\n", encoding="utf-8")
                    print(f"\nTUNNEL UP: {url}")
                    print(f"Field app on mobile data: {url}/field.html")
                    print(f"(also saved to {URL_FILE.name})\n", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        if URL_FILE.exists():
            URL_FILE.unlink()
    if url is None:
        print("ERROR: tunnel did not come up — check cloudflared output above",
              file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
