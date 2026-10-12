from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.bib_parser import read_bibliography
from scripts.build_simple_bib import strip_metadata
from scripts.publication_renderer import SECTIONS, render_publications
from scripts.tex_text import tex_to_html, tex_to_text, unwrap_bib_value


class TexTextTests(unittest.TestCase):
    def test_symbols_and_accents(self):
        examples = {
            '2025~2026': '2025~2026',
            r'Bioinspiration \& Biomimetics': 'Bioinspiration & Biomimetics',
            r'Sch{\"u}rmann': 'Schürmann',
            r'G{\"o}rner and M\"{u}ller': 'Görner and Müller',
            r"\'{E}mile, Jos\'e, Fran\c{c}ois": 'Émile, José, François',
            r'\v{S}imek, \H{o}, \r{a}, \~n, \={a}, \u{g}': 'Šimek, ő, å, ñ, ā, ğ',
            r"Garc\'{\i}a": 'García',
            r'{\AE}ther, Stra\ss{}e, \O{}resund': 'Æther, Straße, Øresund',
            r'50\% \#1 \$5 a\_b \{literal\}': '50% #1 $5 a_b {literal}',
            r'\textbf{Nested {NASA} \emph{Robot}}': 'Nested NASA Robot',
            r'\unknown{value}': r'\unknownvalue',
            '河原塚 健人 & Müller': '河原塚 健人 & Müller',
        }
        for source, expected in examples.items():
            with self.subTest(source=source):
                self.assertEqual(tex_to_text(source), expected)

    def test_value_unwrapping_preserves_embedded_groups(self):
        self.assertEqual(unwrap_bib_value(r'{Lioba Sch{\"u}rmann}'), r'Lioba Sch{\"u}rmann')
        self.assertEqual(unwrap_bib_value(r'{{A {NASA} title}}'), 'A {NASA} title')
        self.assertEqual(unwrap_bib_value(r'{\{literal\}}'), r'\{literal\}')
        self.assertEqual(unwrap_bib_value(r'{a}{b}'), r'{a}{b}')

    def test_html_escapes_after_tex_decoding(self):
        self.assertEqual(tex_to_html(r'A \& B <tag> "quoted"'),
                         'A &amp; B &lt;tag&gt; &quot;quoted&quot;')

    def test_all_publication_outputs_and_tex_preservation(self):
        source = r'''@string{TEST = "Research \& Robotics"}
% ijournal_papers
@article{test,
  author={Lioba Sch{\"u}rmann and Kento Kawaharazuka},
  title={{M{\"u}ller's \textit{Robot} \& {NASA} <demo>}},
  journal=TEST,
  year={2026},
  note={Fran\c{c}ois \& Ren\'e},
  award={Best \& Brightest},
  website={https://example.com/view?q=one&lang=en},
  video={https://www.youtube.com/watch?v=test},
  robots={robot},
}
'''
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'main.bib'
            path.write_text(source)
            papers = read_bibliography(path, [s.key for s in SECTIONS])
            output = render_publications(papers)
            title = 'Müller&#x27;s Robot &amp; NASA &lt;demo&gt;'
            for html in [output.publications, output.projects, output.videos, output.robots['robot']]:
                self.assertIn(title, html)
                self.assertNotIn(r'\"', html)
                self.assertNotIn(r'\&', html)
            self.assertIn('L. Schürmann', output.publications)
            self.assertIn('François &amp; René', output.publications)
            self.assertIn('Best &amp; Brightest', output.awards)
            self.assertIn('Research &amp; Robotics (<b>TEST</b>)', output.publications)
            self.assertIn('https://example.com/view?q=one&lang=en', output.publications)
            self.assertIn(r'L. Sch{\"u}rmann', output.cv['journal'])
            self.assertIn(r'\textit{Robot} \& {NASA}', output.cv['journal'])
            self.assertIn(r'Research \& Robotics', output.cv['journal'])
            self.assertIn(r'Sch{\"u}rmann', strip_metadata(source))
            self.assertEqual(path.read_text(), source)
