from pathlib import Path
import re
import unittest

from scripts.author_names import abbreviate_author
from scripts.build_static_charts import (
    BibEntry, build_first_author_df, build_all_author_df,
)
from scripts.bib_parser import read_bibliography
from scripts.publication_renderer import SECTIONS, render_publications
from scripts.publication_exports import render_csv_exports


ROOT = Path(__file__).resolve().parents[2]


class AuthorNameTests(unittest.TestCase):
    def test_display_names(self):
        cases = {
            "Kento Kawaharazuka": "K. Kawaharazuka",
            "Cristian Camilo Beltran-Hernandez": "C. C. Beltran-Hernandez",
            "Tsung-Yuan Chen": "T. Chen",
            "K. Kawaharazuka": "K. Kawaharazuka",
            "河原塚 健人": "河原塚 健人",
            "Open X-Embodiment Collaboration": "Open X-Embodiment Collaboration",
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(abbreviate_author(name), expected)

    def test_repository_authors_are_full_names(self):
        source = (ROOT / "main.bib").read_text()
        for authors in re.findall(r"^\s*author=\{(.*)\},?$", source, re.M):
            self.assertNotRegex(authors, r"\b[A-Z]\.")
            self.assertNotIn("and and", authors)

    def test_rendering_preserves_full_metadata_and_csv(self):
        papers = read_bibliography(ROOT / "main.bib", (section.key for section in SECTIONS))
        rendered = render_publications(papers)
        exports = render_csv_exports(papers)
        for output in [rendered.publications, rendered.awards, rendered.projects,
                       *rendered.robots.values()]:
            self.assertNotIn("Kento Kawaharazuka", output)
        self.assertIn("<b><u>K. Kawaharazuka</u></b>", rendered.publications)
        self.assertIn("Open X-Embodiment Collaboration", rendered.publications)
        self.assertIn("河原塚 健人", rendered.publications)
        self.assertIn("Kento Kawaharazuka", exports["jst"])
        self.assertIn("Kento Kawaharazuka", papers["ijournal_papers"][0]["author"])

    def test_chart_counts_survive_full_names(self):
        entries = [BibEntry(authors=["Kento Kawaharazuka", "Kei Okada"],
                            year=2026, venue="RAL")]
        first = build_first_author_df(entries)
        all_authors = build_all_author_df(entries)
        self.assertEqual(first[first.author == "K. Kawaharazuka"]["count"].sum(), 1)
        self.assertEqual(set(all_authors.author), {"K. Kawaharazuka", "K. Okada"})
        self.assertEqual(all_authors["count"].sum(), 2)
        self.assertEqual(entries[0].authors[0], "Kento Kawaharazuka")
