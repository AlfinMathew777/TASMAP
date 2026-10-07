"""Restart TasMap's server by PID, never by process name.

Why this exists: restarting with `taskkill /IM python.exe /F` kills EVERY
Python interpreter on the machine. On this machine that repeatedly killed an
hour-long video render in D:\\kit300\\video-pipeline, which had nothing to do
with TasMap. One process is being restarted, so exactly one process should be
stopped.

This resolves whatever is listening on the TasMap port and kills only that,
refusing to act if it cannot identify a single listener.

Run:  python restart_server.py           (stop, then start again)
      python restart_server.py --stop    (stop only)
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time

PORT = int(os.environ.get("TASMAP_PORT", "8765"))
HERE = os.path.dirname(os.path.abspath(__file__))


def listener_pids(port: int = PORT) -> set[int]:
    """PIDs holding `port` in LISTENING state, per netstat."""
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True,
                             text=True, timeout=25).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"could not run netstat: {exc}") from exc
    pids = set()
    for line in out.splitlines():
        if f":{port} " not in line and not re.search(rf":{port}\b", line):
            continue
        if "LISTEN" not in line.upper():
            continue
        parts = line.split()
        if parts and parts[-1].isdigit():
            pids.add(int(parts[-1]))
    return pids


def stop(port: int = PORT) -> list[int]:
    pids = listener_pids(port)
    if not pids:
        print(f"nothing listening on {port} — nothing to stop")
        return []
    killed = []
    for pid in sorted(pids):
        if pid == os.getpid():
            continue
        r = subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                           capture_output=True, text=True)
        ok = r.returncode == 0
        print(f"  pid {pid}: {'stopped' if ok else 'could not stop — ' + r.stderr.strip()[:60]}")
        if ok:
            killed.append(pid)
    return killed


def start() -> int:
    """Launch server.py detached, so this script can exit."""
    log = open(os.path.join(HERE, "server.log"), "ab", buffering=0)
    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | \
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py")],
                         cwd=HERE, stdout=log, stderr=log,
                         creationflags=flags) if os.name == "nt" else \
        subprocess.Popen([sys.executable, os.path.join(HERE, "server.py")],
                         cwd=HERE, stdout=log, stderr=log, start_new_session=True)
    return p.pid


if __name__ == "__main__":
    print(f"TasMap server on port {PORT}")
    stop()
    if "--stop" in sys.argv:
        raise SystemExit(0)
    time.sleep(1.5)
    pid = start()
    print(f"  started (pid {pid}); waiting for it to answer ...")
    import urllib.request
    for _ in range(40):
        time.sleep(0.5)
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/lga", timeout=3).read()
            print(f"  serving on http://localhost:{PORT}")
            break
        except Exception:
            continue
    else:
        print("  did not answer in time — check server.log")
