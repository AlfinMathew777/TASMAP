"""Nightly DB backup with rotation — the data is now worth protecting.

Checkpoints the WAL, copies tasmap.db to backups/tasmap-YYYYMMDD.db,
keeps the newest KEEP copies. Runs in the daily pipeline.
"""
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "tasmap.db"
BACKUP_DIR = ROOT / "backups"
KEEP = 10


def run() -> Path:
    BACKUP_DIR.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.close()
    dest = BACKUP_DIR / f"tasmap-{datetime.now():%Y%m%d}.db"
    shutil.copy2(DB, dest)
    backups = sorted(BACKUP_DIR.glob("tasmap-*.db"))
    for old in backups[:-KEEP]:
        old.unlink()
    return dest


if __name__ == "__main__":
    dest = run()
    size_mb = dest.stat().st_size // (1024 * 1024)
    n = len(list(BACKUP_DIR.glob("tasmap-*.db")))
    print(f"backup written: {dest.name} ({size_mb} MB) — {n} kept")
