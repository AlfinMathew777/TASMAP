"""Optional-dependency resolution must not be machine-specific.

Four modules used to hardcode one developer's `D:\\pylibs`, and the server
hardcoded port 8765. On any other machine the collector failed at import and
the port could not be moved. These tests fail if that regresses.
"""
from __future__ import annotations

import os
import unittest

import sidelibs


class TestPathResolution(unittest.TestCase):
    def setUp(self):
        self._saved = {k: os.environ.get(k)
                       for k in (sidelibs.PYLIBS_ENV, sidelibs.DUCKDB_HOME_ENV)}

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_environment_overrides_the_default(self):
        os.environ[sidelibs.PYLIBS_ENV] = "/somewhere/else"
        self.assertEqual(sidelibs.pylibs_dir(), "/somewhere/else")

    def test_falls_back_to_default_when_unset(self):
        os.environ.pop(sidelibs.PYLIBS_ENV, None)
        self.assertEqual(sidelibs.pylibs_dir(), sidelibs.DEFAULT_PYLIBS)

    def test_duckdb_home_is_overridable_too(self):
        os.environ[sidelibs.DUCKDB_HOME_ENV] = "/tmp/duck"
        self.assertEqual(sidelibs.duckdb_home(), "/tmp/duck")

    def test_missing_directory_is_not_fatal(self):
        """importing TasMap on a machine with no side-dir must still work."""
        os.environ[sidelibs.PYLIBS_ENV] = "/definitely/not/here"
        self.assertFalse(sidelibs.add_to_path())


class TestOptionalImportError(unittest.TestCase):
    def setUp(self):
        self._saved = os.environ.get(sidelibs.PYLIBS_ENV)
        os.environ[sidelibs.PYLIBS_ENV] = "/definitely/not/here"

    def tearDown(self):
        if self._saved is None:
            os.environ.pop(sidelibs.PYLIBS_ENV, None)
        else:
            os.environ[sidelibs.PYLIBS_ENV] = self._saved

    def test_error_says_where_it_looked_and_how_to_fix(self):
        # a name that cannot exist on any sys.path — the real optional packages
        # may already be importable in this process from an earlier test
        with self.assertRaises(ImportError) as ctx:
            sidelibs.require("tasmap_no_such_package_xyz")
        msg = str(ctx.exception)
        self.assertIn("/definitely/not/here", msg)   # where it looked
        self.assertIn(sidelibs.PYLIBS_ENV, msg)      # the knob to turn
        self.assertIn("pip install --target", msg)   # the command to run

    def test_installed_package_is_returned(self):
        import json
        self.assertIs(sidelibs.require("json"), json)


class TestNoHardcodedMachinePaths(unittest.TestCase):
    """the modules that used to hardcode a path must not do so again."""

    MODULES = ("operators/collect.py", "overture_buildings.py",
               "overture_localities.py", "seed_overture.py")

    def test_modules_resolve_the_path_instead_of_hardcoding_it(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        offenders = []
        for name in self.MODULES:
            text = (root / name).read_text(encoding="utf-8", errors="ignore")
            # a raw drive path assigned or inserted, e.g. sys.path.insert(0, r"D:\pylibs")
            if "sys.path.insert(0, r\"" in text or "PYLIBS = r\"" in text:
                offenders.append(name)
        self.assertEqual(offenders, [],
                         f"machine-specific path hardcoded again in: {offenders}")


class TestPortIsConfigurable(unittest.TestCase):
    def test_port_reads_the_environment_with_8765_default(self):
        import importlib
        saved = os.environ.get("TASMAP_PORT")
        try:
            os.environ["TASMAP_PORT"] = "9999"
            import server
            importlib.reload(server)
            self.assertEqual(server.PORT, 9999)
            os.environ.pop("TASMAP_PORT")
            importlib.reload(server)
            self.assertEqual(server.PORT, 8765)
        finally:
            if saved is None:
                os.environ.pop("TASMAP_PORT", None)
            else:
                os.environ["TASMAP_PORT"] = saved
            import server
            importlib.reload(server)


if __name__ == "__main__":
    unittest.main()
