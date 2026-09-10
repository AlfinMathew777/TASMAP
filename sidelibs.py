"""Optional side-installed dependencies, resolved per machine.

TasMap's core is stdlib-only and stays that way. A few optional jobs need real
packages: DuckDB for the Overture importers, Scrapling for the site collector.
Those are installed into a side directory with `pip install --target=<dir>` so
the core never grows a dependency.

That directory is machine-specific, which is exactly why it does not belong
hardcoded in the modules that use it. Resolution order:

    1. the TASMAP_PYLIBS environment variable, if set
    2. otherwise D:/pylibs, where the original working copy lives

Set the variable and everything below follows it:

    PowerShell   $env:TASMAP_PYLIBS = "C:/pylibs"
    bash         export TASMAP_PYLIBS=/home/you/pylibs

Nothing here fails at import time. A module can import this safely on any
machine; you only get an error when you actually ask for a package that is not
installed, and then the error tells you how to install it.
"""
from __future__ import annotations

import os
import sys

DEFAULT_PYLIBS = "D:/pylibs"
DEFAULT_DUCKDB_HOME = "D:/duckdb_home"

PYLIBS_ENV = "TASMAP_PYLIBS"
DUCKDB_HOME_ENV = "TASMAP_DUCKDB_HOME"


def pylibs_dir() -> str:
    """Where side-installed packages live on THIS machine."""
    return os.environ.get(PYLIBS_ENV) or DEFAULT_PYLIBS


def duckdb_home() -> str:
    """Where DuckDB caches its extensions on THIS machine."""
    return os.environ.get(DUCKDB_HOME_ENV) or DEFAULT_DUCKDB_HOME


def add_to_path() -> bool:
    """Put the side directory on sys.path if it exists.

    Returns True if the directory is available. Never raises: a machine
    without it can still import every stdlib-only part of TasMap.
    """
    path = pylibs_dir()
    if not os.path.isdir(path):
        return False
    if path not in sys.path:
        sys.path.insert(0, path)
    return True


def prepare_duckdb() -> bool:
    """Set up sys.path and DUCKDB_HOME for the Overture importers."""
    os.environ.setdefault("DUCKDB_HOME", duckdb_home())
    return add_to_path()


def require(module: str, install_hint: str = ""):
    """Import an optional package, or explain precisely what to do about it.

    An ImportError that just says "no module named duckdb" sends someone
    hunting. This says where TasMap looked and what to run.
    """
    add_to_path()
    try:
        return __import__(module)
    except ImportError:
        pass

    path = pylibs_dir()
    where = ("does not exist" if not os.path.isdir(path)
             else "exists but does not contain it")
    hint = install_hint or module
    raise ImportError(
        f"TasMap needs the optional package '{module}', which is not installed.\n"
        f"  looked in : {path}  ({where})\n"
        f"  set with  : {PYLIBS_ENV} environment variable\n"
        f"  install   : pip install --target=\"{path}\" {hint}\n"
        f"The stdlib-only parts of TasMap do not need this package.")
