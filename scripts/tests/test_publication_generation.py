"""Regression checks for the CLI and the section-specific publishing rules."""

import copy
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.bib_parser import read_bibliography
from scripts.make_html_from_bib import generate, parse_args, write_template
from scripts.publication_exports import render_csv_exports
from scripts.publication_renderer import SECTIONS, render_publications


ROOT = Path(__file__).resolve().parents[2]


def sample_paper(**changes):
    paper = dict(key="sample", author="Kento Kawaharazuka, Kei Okada",
                 title='A "quoted" title', venue="Venue", venue_html="Venue",
                 venue_tex="Venue", year="2025", date="2025.2.3", note="Workshop",
                 volume="2", number="3", pages="4-9", howpublished="Preprint",
                 doi="10.1/test", arxiv="https://arxiv.org/abs/test",
                 website="https://example.com/project", code="https://example.com/code",
                 slide="https://example.com/slides", video="https://youtu.be/video-id",
                 robots=["robot"], award=["Paper award"], award_personal=["Personal award"])
    paper.update(changes)
    return paper


class PublicationGenerationTests(unittest.TestCase):
    def test_cli_outputs_match_published_files(self):
        with TemporaryDirectory() as directory:
            work = Path(directory)
            bib = work / "main.bib"
            source = (ROOT / "main.bib").read_bytes()
            bib.write_bytes(source)
            args = ["-f", str(bib)]
            outputs = [
                ("--base", "base.html", "--out", "index.html"),
                ("--projects_base", "projects_base.html", "--projects_out", "projects.html"),
                ("--robots_base", "robots_base.html", "--robots_out", "robots.html"),
                ("--videos_base", "videos_base.html", "--videos_out", "videos.html"),
                ("--cvbase", "cv/base.tex", "--cvout", "cv/main.tex"),
            ]
            for base_flag, base, out_flag, out in outputs:
                target = work / out
                target.parent.mkdir(exist_ok=True)
                args.extend([base_flag, str(ROOT / base), out_flag, str(target)])
            for flag in ("--csvout", "--jsps_journal_csvout", "--jsps_conf_csvout"):
                args.extend([flag, str(work / (flag[2:] + ".csv"))])
            generate(parse_args(args))
            for _, _, _, out in outputs:
                with self.subTest(output=out):
                    self.assertEqual((work / out).read_bytes(), (ROOT / out).read_bytes())
            self.assertEqual(bib.read_bytes(), source)
            self.assertEqual((work / "main_simple.bib").read_bytes(),
                             (ROOT / "main_simple.bib").read_bytes())

    def test_parser_keeps_repeated_awards_and_new_metadata(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.bib"
            path.write_text('@string{TEST = "Test Venue"}\n% ijournal_papers\n'
                            '@article{test,\n  author={Kento Kawaharazuka and Kei Okada},\n'
                            '  title={{A title}},\n  journal=TEST,\n  pages={1--3},\n'
                            '  award={One},\n  award={Two},\n  future_field={},\n}',
                            encoding="utf-8")
            paper = read_bibliography(path, ["ijournal_papers"])["ijournal_papers"][0]
            self.assertEqual(paper["award"], ["One", "Two"])
            self.assertEqual(paper["future_field"], "")
            self.assertEqual(paper["venue"], "Test Venue")
            self.assertEqual(paper["venue_html"], "Test Venue (<b>TEST</b>)")
            self.assertEqual(paper["pages"], "1-3")
            path.write_text("% ijournal_papers\n@article{unclosed,\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unclosed entry unclosed"):
                read_bibliography(path, ["ijournal_papers"])

    def test_section_rules_and_exports(self):
        papers = {section.key: [sample_paper()] for section in SECTIONS}
        original = copy.deepcopy(papers)
        pages = render_publications(papers)
        exports = render_csv_exports(papers)
        self.assertEqual(papers, original)
        self.assertEqual(render_publications(papers), pages)
        # Only international journals, international conferences, and preprints
        # contribute cards and robot entries; books and talks have distinct links.
        self.assertEqual(pages.projects.count("card-img-top"), 3)
        self.assertEqual(pages.videos.count('data-video-id="video-id"'), 3)
        self.assertEqual(pages.robots["robot"].count("<li>"), 3)
        self.assertEqual(pages.awards.count("Personal award"), 7)
        self.assertIn("Paper award, <i>Venue</i>, (<b>Workshop</b>), 2025.2.3", pages.awards)
        self.assertIn('A &quot;quoted&quot; title, Preprint, 2025', pages.publications)
        self.assertIn('A &quot;quoted&quot; title, Workshop, in <i>Venue</i>', pages.publications)
        self.assertIn('<i>Venue</i>, 4-9, 2025', pages.publications)
        self.assertIn("[Website]</a>", pages.publications)
        self.assertIn("\\underline{\\textbf{K. Kawaharazuka}}", pages.cv["journal"])
        rows = {key: list(csv.reader(StringIO(value))) for key, value in exports.items()}
        self.assertEqual([len(row) for row in rows["jst"][1:]], [10, 7, 10, 10, 7, 7, 7])
        self.assertEqual([len(row) for row in rows["jsps_journal"][1:]], [26, 26])
        self.assertEqual([row[1] for row in rows["jsps_journal"][1:]], ["1", "2"])
        self.assertEqual([row[-2:] for row in rows["jsps_conf"][1:]],
                         [["0", "1"], ["0", "1"], ["0", "0"], ["0", "0"], ["1", "0"]])
        self.assertEqual(rows["jst"][1][1:3],
                         ["Kento Kawaharazuka, Kei Okada", 'A "quoted" title'])

    def test_personal_awards_require_first_authorship_and_undated_awards_sort(self):
        papers = {section.key: [] for section in SECTIONS}
        older = sample_paper(author="Kei Okada, Kento Kawaharazuka", year="2023", award=["Older"])
        del older["date"]
        papers["ijournal_papers"] = [older, sample_paper(award=["Newer"])]
        pages = render_publications(papers)
        self.assertEqual(pages.awards.count("Personal award"), 1)
        self.assertEqual(pages.publications.count("Personal award"), 2)
        self.assertLess(pages.awards.index("Newer"), pages.awards.index("Older"))

    def test_template_uses_exact_marker_names(self):
        with TemporaryDirectory() as directory:
            base = Path(directory) / "base.html"
            out = Path(directory) / "out.html"
            base.write_text("<!-- robot_replace_by_python -->\n<!-- robot2_replace_by_python -->\n")
            write_template(base, out, {"robot": "one\n", "robot2": "two\n"})
            self.assertIn("one\n<!-- robot_replace_by_python -->\ntwo\n", out.read_text())
