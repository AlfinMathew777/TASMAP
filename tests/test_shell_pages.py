"""Every page wears the same shell, and its nav points at pages that exist.

Why this file exists: the four browsable pages had each grown their own
navigation -- a full header on home.html, a line of small text links on the
others -- and nothing noticed, because each page worked on its own. These
checks fail the moment a page is added without the shared header, or the
header links somewhere that is not served.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
STATIC = ROOT / "static"
sys.path.insert(0, str(ROOT))

# Pages that carry the shared header, and the data-page value each declares.
SHELL_PAGES = {
    "home.html": "home",
    "metrics.html": "topics",
    "regions.html": "councils",
    "compare.html": "compare",
}
# The map builds its own toolbar and takes only the palette.
PALETTE_ONLY = {"index.html": "map"}


def read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def shell_page_keys() -> set[str]:
    """The `key` of every entry in shell.js's PAGES list."""
    js = read("shell.js")
    block = re.search(r"const PAGES = \[(.*?)\];", js, re.S)
    assert block, "shell.js no longer declares a PAGES list"
    return set(re.findall(r'key:\s*"([a-z]+)"', block.group(1)))


def shell_page_hrefs() -> list[str]:
    js = read("shell.js")
    block = re.search(r"const PAGES = \[(.*?)\];", js, re.S)
    return re.findall(r'href:\s*"([^"]+)"', block.group(1))


class TestEveryPageWearsTheShell(unittest.TestCase):
    def test_pages_load_the_shared_stylesheet_and_script(self):
        for name in list(SHELL_PAGES) + list(PALETTE_ONLY):
            src = read(name)
            self.assertIn("shell.css", src, f"{name} does not load shell.css")
            self.assertIn("shell.js", src, f"{name} does not load shell.js")

    def test_pages_declare_which_nav_item_is_current(self):
        for name, page in {**SHELL_PAGES, **PALETTE_ONLY}.items():
            src = read(name)
            self.assertIn(f'data-page="{page}"', src,
                          f"{name} must declare data-page=\"{page}\" so the "
                          f"header can mark the current item")

    def test_declared_pages_exist_in_the_shell(self):
        keys = shell_page_keys()
        for name, page in {**SHELL_PAGES, **PALETTE_ONLY}.items():
            self.assertIn(page, keys,
                          f"{name} declares data-page=\"{page}\", which shell.js "
                          f"does not know about")

    def test_only_the_map_opts_out_of_the_header(self):
        for name in SHELL_PAGES:
            self.assertNotIn('data-shell="palette-only"', read(name),
                             f"{name} should show the shared header")
        for name in PALETTE_ONLY:
            self.assertIn('data-shell="palette-only"', read(name))

    def test_pages_do_not_also_hand_roll_their_own_nav(self):
        """One header per page. Two is the bug this shell was built to end."""
        for name in SHELL_PAGES:
            self.assertNotIn("<nav", read(name),
                             f"{name} still declares its own <nav>; the shared "
                             f"header would render a second one")

    def test_every_header_link_is_a_page_that_is_served(self):
        for href in shell_page_hrefs():
            target = "index.html" if href == "/" else href.lstrip("/")
            self.assertTrue((STATIC / target).exists(),
                            f"the header links to {href}, which is not in static/")


if __name__ == "__main__":
    unittest.main()
