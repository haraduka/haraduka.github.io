import unittest
from scripts.build_static_charts import BibEntry, summarize, _summary_table


class SummaryTests(unittest.TestCase):
    def entry(self, year=2026, section='ijournal_papers', authors=None, **fields):
        return BibEntry(authors or ['K. Kawaharazuka', 'Other'], year, 'Venue', section, fields=fields)

    def test_five_calendar_years_and_future_exclusion(self):
        counts = summarize([self.entry(year=y) for y in [2021, 2022, 2026, 2027]], 2026)
        self.assertEqual(counts['papers']['英文雑誌'][1], [3, 2])

    def test_review_is_not_original(self):
        counts = summarize([self.entry(publication_type='survey')], 2026)
        self.assertEqual(counts['reviews']['英文'][1], [1, 1])
        self.assertEqual(counts['papers']['英文雑誌'][1], [0, 0])

    def test_chapter_supervisor_and_equal_contribution(self):
        counts = summarize([
            self.entry(section='books', contribution='chapter', language='ja'),
            self.entry(section='books', contribution='supervisor', language='ja'),
            self.entry(authors=['Other', 'Kento Kawaharazuka'],
                       note='The first two authors contributed equally to this work'),
        ], 2026)
        self.assertEqual(counts['books']['和文'], [[0, 0], [0, 0], [1, 1]])
        self.assertEqual(counts['papers']['英文雑誌'][1], [1, 1])

    def test_only_classified_international_appearances(self):
        counts = summarize([
            self.entry(section='invited', lecture_type='plenary'),
            self.entry(section='invited', lecture_type='invited'),
            self.entry(section='invited'),
        ], 2026)
        self.assertEqual(counts['lectures'], {'基調講演': [[1, 1]], '招待講演': [[1, 1]]})

    def test_language_does_not_depend_on_key(self):
        entry = self.entry(section='books', language='en')
        entry.key = 'example-ja'
        counts = summarize([entry], 2026)
        self.assertEqual(counts['books']['英文'][1], [1, 1])
        entry.fields['language'] = 'ja'
        entry.key = 'example'
        counts = summarize([entry], 2026)
        self.assertEqual(counts['books']['和文'][1], [1, 1])

    def test_confirmed_group_member_counts_as_coauthor(self):
        entries = [
            self.entry(section='reviewed_iconference', authors=['Open X-Embodiment Collaboration'],
                       contribution='group_member'),
            self.entry(section='reviewed_iconference', authors=['Unconfirmed Collaboration']),
            self.entry(section='reviewed_iconference', authors=['Other Person']),
        ]
        self.assertEqual(summarize(entries, 2026)['papers']['国際会議'],
                         [[0, 0], [0, 0], [1, 1]])

    def test_editorial_is_excluded_from_summary(self):
        counts = summarize([self.entry(publication_type='editorial')], 2026)
        self.assertEqual(counts['papers']['英文雑誌'], [[0, 0]] * 3)
        self.assertEqual(counts['reviews']['英文'], [[0, 0]] * 3)

    def test_row_totals_include_recent_counts(self):
        html = _summary_table('原著', [('英文雑誌', [[0, 0], [28, 17], [15, 14]])])
        self.assertIn('<th scope="col">合計</th>', html)
        self.assertIn('<td>43篇 (31)</td>', html)

    def test_survey_language_follows_section(self):
        counts = summarize([
            self.entry(section='ijournal_papers', publication_type='survey'),
            self.entry(section='djournal_papers', publication_type='survey'),
        ], 2026)
        self.assertEqual(counts['reviews']['英文'][1], [1, 1])
        self.assertEqual(counts['reviews']['和文'][1], [1, 1])
