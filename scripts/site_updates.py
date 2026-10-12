"""Render shared news/media JSON as HTML, preserving source order and links."""

from datetime import datetime
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit


def load_updates(path, kind):
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError(f"{path}: expected a list")
    for index, item in enumerate(items):
        try:
            datetime.strptime(item["date"], "%Y.%m.%d")
            if kind == "news":
                if not isinstance(item["content"], list) or not item["content"]:
                    raise ValueError("content must be a nonempty list")
                for part in item["content"]:
                    if isinstance(part, str):
                        continue
                    if not isinstance(part["text"], str):
                        raise ValueError("link text must be a string")
                    validate_url(part["url"])
            else:
                for key in ("title", "outlet"):
                    if not isinstance(item[key], str):
                        raise ValueError(f"{key} must be a string")
                validate_url(item["url"])
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError(f"{path}: item {index + 1}: {error}") from error
    return items


def validate_url(url):
    if not isinstance(url, str) or urlsplit(url).scheme not in {"http", "https"}:
        raise ValueError("link URL must start with http:// or https://")


def render_link(text, url):
    return (f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
            f'{escape(text)}</a>')


def render_news(items, visible_count=20):
    def render_list(group):
        rows = []
        for item in group:
            content = "".join(escape(part) if isinstance(part, str)
                              else render_link(part["text"], part["url"])
                              for part in item["content"])
            rows.append(f'          <li><b> {escape(item["date"])} - {content}</b></li>\n')
        return "        <ul>\n" + "".join(rows) + "        </ul>\n"

    result = render_list(items[:visible_count])
    if len(items) > visible_count:
        result += ('        <details>\n          <summary style="cursor:pointer;">Older news</summary>\n'
                   + render_list(items[visible_count:]) + '        </details>\n')
    return result


def render_media(items):
    rows = [f'          <li>{render_link(item["title"], item["url"])}, '
            f'{escape(item["outlet"])}, {escape(item["date"])}</li>\n' for item in items]
    return "        <ol>\n" + "".join(rows) + "        </ol>\n"
