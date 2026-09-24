"""Check that this machine can run TasMap, and say plainly what is wrong.

Run:  python doctor.py

The failure this exists for: the database is not in git, so a fresh clone has
no tasmap.db. SQLite's CREATE TABLE IF NOT EXISTS then makes an empty one on
first run, the server starts perfectly, and the map is blank. Nothing errors,
so there is nothing to search for. This says so in one line.
"""
from __future__ import annotations

import os
import socket
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "tasmap.db"
MIN_PYTHON = (3, 10)

ok_count = 0
problems: list[str] = []


def check(label: str, passed: bool, detail: str = "", fix: str = "") -> None:
    global ok_count
    mark = "OK  " if passed else "FAIL"
    print(f"  [{mark}] {label}" + (f" — {detail}" if detail else ""))
    if passed:
        ok_count += 1
    elif fix:
        problems.append(f"{label}: {fix}")


print("TasMap doctor\n" + "-" * 60)

# 1. Python ----------------------------------------------------------------
v = sys.version_info
check("Python version", v >= MIN_PYTHON,
      f"{v.major}.{v.minor}.{v.micro}",
      f"TasMap needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer. "
      f"Install a current Python and run it again.")

# 2. Running from the right folder -----------------------------------------
here = (ROOT / "server.py").exists() and (ROOT / "db.py").exists()
check("Project files", here, str(ROOT),
      "Run this from inside the TASMAP folder, the one containing server.py.")

# 3. The database ----------------------------------------------------------
if not DB.exists():
    check("Database file", False, "tasmap.db not found",
          f"Put tasmap.db in {ROOT}, beside server.py. It is NOT in git — ask "
          f"whoever has the latest copy. Without it the server still starts, "
          f"but the map is empty, which is the usual cause of 'it runs but "
          f"shows nothing'.")
else:
    size_mb = DB.stat().st_size / 1e6
    check("Database file", True, f"{size_mb:.0f} MB")
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        n = con.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
        con.close()
        check("Database has data", n > 0, f"{n:,} businesses",
              "The database exists but is EMPTY. SQLite created a blank one "
              "because the real file was somewhere else. Delete this empty "
              "tasmap.db, put the real one here, and start the server again.")
    except sqlite3.OperationalError as exc:
        check("Database readable", False, str(exc)[:60],
              "The file is not a readable TasMap database. If you unzipped it, "
              "make sure you extracted tasmap.db itself, not the .zip.")
    except Exception as exc:                       # noqa: BLE001
        check("Database readable", False, f"{type(exc).__name__}: {exc}"[:60],
              "Could not open tasmap.db.")

# 4. Port ------------------------------------------------------------------
port = int(os.environ.get("TASMAP_PORT", "8765"))
s = socket.socket()
try:
    s.bind(("127.0.0.1", port))
    free = True
except OSError:
    free = False
finally:
    s.close()
check(f"Port {port} free", free, "" if free else "already in use",
      f"Something else is using port {port}. Start TasMap on another one:\n"
      f"        TASMAP_PORT=8766 python server.py        (bash)\n"
      f"        $env:TASMAP_PORT=8766; python server.py  (PowerShell)")

# 5. Imports ---------------------------------------------------------------
try:
    sys.path.insert(0, str(ROOT))
    import server                                   # noqa: F401
    check("Core imports", True, "stdlib only, no pip install needed")
except Exception as exc:                            # noqa: BLE001
    check("Core imports", False, f"{type(exc).__name__}: {exc}"[:70],
          "An import failed. Send this whole output to whoever set the project up.")

# 6. Optional keys — never required ---------------------------------------
print("\n  Optional API keys (the map works fully without both):")
for key, what in (("GOOGLE_MAPS_API_KEY", "Google Places refresh"),
                  ("ANTHROPIC_API_KEY", "AI visibility sweep")):
    state = "set" if os.environ.get(key) else "not set — that step is skipped"
    print(f"    {key:22} {state}   ({what})")

# Verdict ------------------------------------------------------------------
print("-" * 60)
if problems:
    print(f"{len(problems)} problem(s) to fix:\n")
    for i, p in enumerate(problems, 1):
        print(f"  {i}. {p}\n")
    sys.exit(1)
print(f"All {ok_count} checks passed. Start it with:\n\n    python server.py\n")
print(f"Then open http://localhost:{port}")
