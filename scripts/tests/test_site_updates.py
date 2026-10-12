from html import unescape
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from scripts.site_updates import load_updates, render_news, render_media

ROOT = Path(__file__).resolve().parents[2]


class SiteUpdatesTests(unittest.TestCase):
    def test_every_shared_entry_is_rendered_in_source_order(self):
        news = load_updates(ROOT / 'news.json', 'news')
        media = load_updates(ROOT / 'media.json', 'media')
        news_html = render_news(news)
        media_html = render_media(media)
        self.assertEqual(news_html.count('<li>'), len(news))
        self.assertEqual(media_html.count('<li>'), len(media))
        self.assertLess(news_html.index(news[0]['date']), news_html.index(news[-1]['date']))
        for item in news:
            for part in item['content']:
                self.assertIn(part if isinstance(part, str) else part['text'], unescape(news_html))
                if isinstance(part, dict):
                    self.assertIn(part['url'], unescape(news_html))
        for item in media:
            self.assertIn(item['title'], unescape(media_html))
            self.assertIn(item['url'], unescape(media_html))

    def test_text_links_and_collapse_boundary(self):
        news = [dict(date='2026.1.1', content=['A < B & ', dict(text='"link"', url='https://example.com/?a=1&b=2')])]
        html = render_news(news)
        self.assertNotIn('<details>', html)
        self.assertIn('A &lt; B &amp;', html)
        self.assertIn('&quot;link&quot;</a>', html)
        self.assertIn('a=1&amp;b=2', html)
        self.assertIn('<details>', render_news(news * 2, visible_count=1))

    def test_bad_dates_and_unsafe_links_are_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'news.json'
            for item in [dict(date='2026.2.30', content=['test']),
                         dict(date='2026.1.1', content=[dict(text='bad', url='javascript:alert(1)')])]:
                path.write_text(json.dumps([item]))
                with self.assertRaises(ValueError):
                    load_updates(path, 'news')
