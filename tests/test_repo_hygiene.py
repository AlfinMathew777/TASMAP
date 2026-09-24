"""Repo hygiene — the repo is public, so nothing private may be committed.

This runs against files GIT TRACKS, not the working tree, because only tracked
files are published. It exists so a second contributor cannot accidentally
commit a key or someone's contact details.
"""
from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# credential shapes. deliberately narrow: a false positive that cries wolf
# every run gets muted, and a muted check protects nothing.
SECRET_PATTERNS = {
    "anthropic key": r"sk-ant-[A-Za-z0-9_-]{20,}",
    "google api key": r"AIza[0-9A-Za-z_-]{35}",
    "github token": r"gh[pousr]_[A-Za-z0-9]{36}",
    "slack token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "aws access key": r"AKIA[0-9A-Z]{16}",
    "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# addresses that are allowed to appear, with the reason they are not a leak.
ALLOWED_EMAILS = {
    "hi@testcafe.com.au": "test fixture, not a real mailbox",
    "a@b.co": "test fixture",
    "other@x.com": "test fixture",
    "language@tacinc.com.au": ("published by the Tasmanian Aboriginal Centre as "
                               "the address to request palawa kani permission; "
                               "removing it would break the permission trail"),
}

# a personal machine path tells readers the author's username
PERSONAL_PATH = re.compile(
    # a path that names a person: C:\\\\Users\\\\<name>, /home/<name>, /Users/<name>.
    # standard install locations (C:\\\\Program Files) are not personal and are allowed.
    "C:[\\\\/]Users[\\\\/][A-Za-z0-9_.-]+"
    "|/home/[A-Za-z0-9_.-]+"
    "|(?<![A-Za-z0-9])/Users/[A-Za-z0-9_.-]+")


def tracked_text_files() -> list[Path]:
    # tracked files, plus anything staged for the next commit: a new file used
    # to get one free pass because `git ls-files` could not see it until after
    # it had already been committed.
    names = set()
    for args in (["git", "ls-files"],
                 ["git", "diff", "--cached", "--name-only", "--diff-filter=d"]):
        out = subprocess.run(args, cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout
        names.update(l for l in out.splitlines() if l.strip())
    paths = []
    for line in sorted(names):
        p = ROOT / line
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".ico",
                                ".zip", ".pdf", ".woff", ".woff2"}:
            continue
        if p.is_file():
            paths.append(p)
    return paths


class TestNoSecretsCommitted(unittest.TestCase):
    def setUp(self):
        self.files = tracked_text_files()
        self.assertGreater(len(self.files), 20,
                           "git ls-files returned almost nothing — scan is broken, "
                           "so a pass would be meaningless")

    def test_no_credentials(self):
        hits = []
        for path in self.files:
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for label, pattern in SECRET_PATTERNS.items():
                if re.search(pattern, text):
                    hits.append(f"{path.relative_to(ROOT)}: {label}")
        self.assertEqual(hits, [], f"credential(s) committed: {hits}")

    def test_no_unapproved_email_addresses(self):
        """a named person's contact details must not sit in a public repo."""
        hits = []
        for path in self.files:
            if path.name == "test_repo_hygiene.py":
                continue          # this file lists the allowlist itself
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for addr in set(EMAIL.findall(text)):
                if addr.lower() not in ALLOWED_EMAILS:
                    hits.append(f"{path.relative_to(ROOT)}: {addr}")
        self.assertEqual(
            hits, [],
            "unapproved email address(es) committed. If it is an organisation's "
            "published contact, add it to ALLOWED_EMAILS with a reason; if it "
            f"belongs to a person, redact it: {hits}")

    def test_no_personal_machine_paths(self):
        hits = []
        for path in self.files:
            if path.name == "test_repo_hygiene.py":
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if PERSONAL_PATH.search(text):
                hits.append(str(path.relative_to(ROOT)))
        self.assertEqual(hits, [], f"personal machine path committed: {hits}")

    def test_database_is_not_tracked(self):
        """tasmap.db holds the field-key PIN and every verification record."""
        out = subprocess.run(["git", "ls-files"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        tracked = [l for l in out.splitlines() if l.endswith((".db", ".sqlite", ".sqlite3"))]
        self.assertEqual(tracked, [], f"a database is tracked: {tracked}")


if __name__ == "__main__":
    unittest.main()
