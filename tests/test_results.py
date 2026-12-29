import unittest
from pathlib import Path

import lab


class ReportTests(unittest.TestCase):
    def test_published_results_match_examples(self):
        path = Path(lab.__file__).with_name("RESULTS.md")
        self.assertEqual(path.read_text(encoding="utf-8"), lab.render())

    def test_figures_match_examples(self):
        import charts
        from xml.etree import ElementTree

        for path, svg in charts.figures().items():
            with self.subTest(path=path):
                self.assertEqual(path.read_text(encoding="utf-8"), svg)
                ElementTree.fromstring(svg)

    def test_internal_links_and_section_ids(self):
        import re

        root = Path(lab.__file__).resolve().parent
        for doc in root.rglob("*.md"):
            content = doc.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)]+)\)", content):
                if link.startswith(("http://", "https://")):
                    continue
                with self.subTest(page=doc.name, link=link):
                    name, _, fragment = link.partition("#")
                    destination = (doc.parent / name).resolve() if name else doc
                    self.assertTrue(destination.is_relative_to(root))
                    self.assertTrue(destination.exists())
                    if fragment:
                        text = destination.read_text(encoding="utf-8")
                        headings = re.findall(r"^#+ (.+)$", text, re.MULTILINE)
                        ids = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                        self.assertIn(fragment, ids)
