"""Field-key lockout tests — run:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import server  # noqa: E402


class TestKeyLockout(unittest.TestCase):
    def setUp(self):
        server._KEY_FAILS.clear()

    def test_allows_until_threshold(self):
        ip = "203.0.113.5"
        for _ in range(server.KEY_MAX_FAILS - 1):
            self.assertTrue(server.key_attempt_allowed(ip))
            server.key_attempt_failed(ip)
        self.assertTrue(server.key_attempt_allowed(ip))

    def test_locks_out_after_threshold(self):
        ip = "203.0.113.6"
        for _ in range(server.KEY_MAX_FAILS):
            server.key_attempt_failed(ip)
        self.assertFalse(server.key_attempt_allowed(ip))

    def test_success_resets_counter(self):
        ip = "203.0.113.7"
        for _ in range(server.KEY_MAX_FAILS - 1):
            server.key_attempt_failed(ip)
        server.key_attempt_ok(ip)
        self.assertTrue(server.key_attempt_allowed(ip))
        self.assertEqual(server._KEY_FAILS.get(ip), None)

    def test_lockout_expires(self):
        ip = "203.0.113.8"
        for _ in range(server.KEY_MAX_FAILS):
            server.key_attempt_failed(ip)
        # simulate the window passing
        fails, _ = server._KEY_FAILS[ip]
        server._KEY_FAILS[ip] = (fails, 0)
        self.assertTrue(server.key_attempt_allowed(ip))

    def test_ips_are_independent(self):
        for _ in range(server.KEY_MAX_FAILS):
            server.key_attempt_failed("203.0.113.9")
        self.assertTrue(server.key_attempt_allowed("203.0.113.10"))


if __name__ == "__main__":
    unittest.main()
