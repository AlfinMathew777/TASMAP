"""The warm-up must use the same cache keys the client's requests produce.

Why this file exists: PREWARM warmed ("/api/startups", "") while the page
asked for "/api/startups?months=18". Both are valid, neither errored, and the
cache silently never hit -- the page paid a 4.1-second rebuild every time with
a warm copy sitting under a neighbouring key. Nothing failed loudly, so the
only way to catch that class of bug is to compare the two lists directly.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402

# Endpoints the client calls but that must NOT be prewarmed, with the reason.
NOT_PREWARMED = {
    "/api/search": "user-typed, never cached",
    "/api/fieldkey": "one-shot secret",
    "/api/verify_queue": "depends on the clock, not the rows",
    "/api/field_tasks": "depends on the clock, not the rows",
    "/api/prospects": "depends on the clock, not the rows",
}


def client_calls() -> set[str]:
    """Literal /api/... request strings in the shipped front-end.

    Only literals: a call built from a variable (an id, a chosen council) is
    per-user and cannot be warmed ahead of time.
    """
    src = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    for page in sorted((ROOT / "static").glob("*.html")):
        src += page.read_text(encoding="utf-8")
    pattern = r"""["'`](/api/[a-z_/]+(?:\?[a-z_]+=[a-z0-9_]+)?)["'`]"""
    return set(re.findall(pattern, src))


class TestPrewarmMatchesClient(unittest.TestCase):
    def test_prewarmed_paths_are_real_get_routes(self):
        for path, _query in server.PREWARM:
            self.assertIn(path, server.ROUTES,
                          f"{path} is prewarmed but is not a GET route")

    def test_no_duplicate_prewarm_keys(self):
        keys = [f"{p}?{q}" for p, q in server.PREWARM]
        self.assertEqual(len(keys), len(set(keys)), "duplicate PREWARM entry")

    def test_prewarm_never_touches_uncacheable_endpoints(self):
        for path, _query in server.PREWARM:
            self.assertNotIn(path, server.NEVER_CACHE)

    def test_every_cacheable_client_call_is_prewarmed_with_its_own_query(self):
        """The key the client produces must be a key the warm-up produced."""
        warm = {f"{p}?{q}" for p, q in server.PREWARM}
        missing = []
        for call in sorted(client_calls()):
            path = call.split("?", 1)[0]
            if path in NOT_PREWARMED or path not in server.ROUTES:
                continue          # not a cacheable GET read
            query = call.split("?", 1)[1] if "?" in call else ""
            if f"{path}?{query}" not in warm:
                missing.append(call)
        self.assertEqual(missing, [], "client calls these with a cache key the "
                                      "warm-up never builds, so each one pays a "
                                      "cold rebuild: " + ", ".join(missing))


if __name__ == "__main__":
    unittest.main()
