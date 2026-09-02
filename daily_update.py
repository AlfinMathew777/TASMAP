"""TasMap daily update — the engine loop on a schedule.

Refreshes the map from OpenStreetMap, then runs the full oracle cycle
(signals -> analysts -> predictions). Each step is independent: if one
fails the other still runs. Output goes to logs/daily.log.

Registered in Windows Task Scheduler as "TasMap Daily Update".
Run manually:  python daily_update.py
"""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "daily.log"
MAX_LOG_BYTES = 512 * 1024  # trim when the log grows past ~0.5 MB

STEPS = [
    ("map refresh (OpenStreetMap)", [sys.executable, str(ROOT / "seed_osm.py")]),
    ("overture places refresh", [sys.executable, str(ROOT / "seed_overture.py")]),
    ("people flow (BITRE airport data)", [sys.executable, str(ROOT / "people_flow.py")]),
    ("visitor flow model", [sys.executable, str(ROOT / "visitor_flow.py")]),
    ("abr churn pulse", [sys.executable, str(ROOT / "sector_churn.py")]),
    ("state pulse (net flow)", [sys.executable, str(ROOT / "state_pulse.py")]),
    ("osm hours backfill", [sys.executable, str(ROOT / "backfill_osm_hours.py")]),
    ("web enrichment (own-site facts, 150/day)", [sys.executable, str(ROOT / "enrich.py"), "150"]),
    ("oracle cycle (signals + analysts)", [sys.executable, "-m", "oracle.run"]),
    ("supply watch (hospitality pipeline)", [sys.executable, str(ROOT / "supply_watch.py")]),
    ("grade due predictions", [sys.executable, str(ROOT / "grade_predictions.py")]),
    ("overture release baseline", [sys.executable, str(ROOT / "overture_diff.py")]),
    ("weekly digest", [sys.executable, str(ROOT / "digest.py")]),
    ("operator layer refresh", [sys.executable, "-m", "operators.run"]),
    ("operator own-site collect (30/day, robots honoured)",
     [sys.executable, "-m", "operators.collect", "30"]),
    ("irrigation corridor snapshot (monthly guard)",
     [sys.executable, "-m", "operators.zones", "--monthly"]),
    ("nightly backup", [sys.executable, str(ROOT / "backup.py")]),
]


def trim_log():
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_LOG_BYTES:
        lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        LOG_FILE.write_text("\n".join(lines[len(lines) // 2:]) + "\n", encoding="utf-8")


def log(handle, message):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    handle.write(f"[{stamp}] {message}\n")
    handle.flush()


def main():
    LOG_DIR.mkdir(exist_ok=True)
    trim_log()
    failures = 0
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        log(handle, "=== daily update started ===")
        for label, cmd in STEPS:
            log(handle, f"step: {label}")
            try:
                result = subprocess.run(
                    cmd, cwd=str(ROOT), capture_output=True, text=True,
                    timeout=1800, encoding="utf-8", errors="replace")
                for line in (result.stdout or "").splitlines():
                    log(handle, f"  {line}")
                if result.returncode != 0:
                    failures += 1
                    log(handle, f"  FAILED (exit {result.returncode})")
                    for line in (result.stderr or "").splitlines()[-10:]:
                        log(handle, f"  err: {line}")
            except subprocess.TimeoutExpired:
                failures += 1
                log(handle, "  FAILED: step timed out after 30 minutes")
            except OSError as exc:
                failures += 1
                log(handle, f"  FAILED: could not launch step: {exc}")
        log(handle, f"=== daily update finished ({failures} failed step(s)) ===")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
