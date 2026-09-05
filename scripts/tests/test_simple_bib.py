from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_simple_bib import strip_metadata, write_simple_bib


class SimpleBibTests(unittest.TestCase):
    def test_preserves_bibliography_and_removes_multiline_metadata(self):
        before = '@string{J = "Journal"}\n% ijournal_papers\n@article{key,\n  title={{A title}},\n'
        after = '  doi={10.1/example},\n  note={Survey},\n  language={en},\n}\n'
        custom = '  website={https://example.com},\n  robots={one+\n    {two}},\n  publication_type={survey},\n'
        self.assertEqual(strip_metadata(before + custom + after), before + after)

    def test_export_leaves_source_untouched(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'main.bib'
            content = '@article{key,\n  title={Title},\n  lecture_type={invited},\n}\n'
            source.write_text(content)
            result = write_simple_bib(source)
            self.assertEqual(result.name, 'main_simple.bib')
            self.assertNotIn('lecture_type', result.read_text())
            self.assertEqual(source.read_text(), content)
            with self.assertRaises(ValueError):
                write_simple_bib(source, source)
