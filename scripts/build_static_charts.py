#!/usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import json
import re
from html import escape
from typing import Dict, List

if __package__:
    from .author_names import abbreviate_author
    from .tex_text import tex_to_text, unwrap_bib_value
else:
    from author_names import abbreviate_author
    from tex_text import tex_to_text, unwrap_bib_value

import pandas as pd


SECTION_KEYS = {"ijournal_papers", "reviewed_iconference"}
OUTPUT_HTML = Path(__file__).resolve().parents[1] / "bib_charts.html"
ALL_SECTIONS = SECTION_KEYS | {"djournal_papers", "workshop_abstract", "arxiv_papers",
                               "reviewed_dconference", "non_dconference", "invited", "books"}
TARGET_NAMES = {"K. Kawaharazuka", "Kento Kawaharazuka", "河原塚 健人"}
AUTHOR_COLORS = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf",
    "#393b79",
    "#637939",
    "#8c6d31",
    "#843c39",
    "#7b4173",
    "#3182bd",
    "#31a354",
    "#756bb1",
    "#636363",
    "#e6550d",
    "#6baed6",
    "#74c476",
    "#9e9ac8",
    "#969696",
    "#fd8d3c",
    "#9ecae1",
    "#a1d99b",
    "#bcbddc",
    "#bdbdbd",
    "#fdae6b",
    "#c6dbef",
    "#c7e9c0",
    "#dadaeb",
    "#d9d9d9",
    "#fdd0a2",
    "#5254a3",
    "#8ca252",
    "#bd9e39",
    "#ad494a",
    "#a55194",
]


@dataclass
class BibEntry:
    authors: List[str]
    year: int
    venue: str
    section: str = ""
    key: str = ""
    fields: Dict[str, str] = field(default_factory=dict)


def _clean_bib_value(text: str) -> str:
    cleaned = text.strip().rstrip(",")
    cleaned = unwrap_bib_value(cleaned).strip()
    return cleaned


def _normalize_venue_label(venue: str) -> str:
    match = re.match(r"^(.*?)(19|20)\d{2}$", venue)
    if match:
        return match.group(1)
    return venue


def _parse_entry(lines: List[str]) -> BibEntry | None:
    fields: Dict[str, str] = {}
    for line in lines:
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().lower()
        value = _clean_bib_value(value)
        fields[key] = value
    if "author" not in fields or "year" not in fields:
        return None

    authors_raw = fields["author"].replace(" and ", ",")
    authors = [a.strip() for a in authors_raw.split(",") if a.strip()]
    year_match = re.search(r"\d{4}", fields["year"])
    venue_value = fields.get("journal") or fields.get("booktitle")
    venue = _normalize_venue_label(tex_to_text(venue_value)) if venue_value else "Unknown"
    if not authors or not year_match:
        return None
    return BibEntry(authors=authors, year=int(year_match.group(0)), venue=venue, fields=fields)


def load_entries(bib_path: Path, sections=SECTION_KEYS) -> List[BibEntry]:
    entries: List[BibEntry] = []
    section = ""
    entry_key = ""
    current_lines: List[str] = []
    in_entry = False

    with bib_path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("%"):
                marker = line.lstrip("%").strip()
                if marker in ALL_SECTIONS:
                    section = marker
                continue
            if section not in sections:
                continue

            if line.startswith("@"):
                entry_key = line.split("{", 1)[1].split(",", 1)[0]
                in_entry = True
                current_lines = []
                continue
            if in_entry and line == "}":
                entry = _parse_entry(current_lines)
                if entry:
                    entry.section = section
                    entry.key = entry_key
                    entries.append(entry)
                in_entry = False
                current_lines = []
                continue
            if in_entry:
                current_lines.append(line)

    return entries


def build_first_author_df(entries: List[BibEntry]) -> pd.DataFrame:
    rows = []
    for entry in entries:
        rows.append({"year": entry.year, "author": abbreviate_author(tex_to_text(entry.authors[0])), "venue": entry.venue, "count": 1})
    if not rows:
        return pd.DataFrame(columns=["year", "author", "venue", "count"])
    df = pd.DataFrame(rows)
    df = df.groupby(["year", "author", "venue"], as_index=False)["count"].sum()
    return df


def build_all_author_df(entries: List[BibEntry]) -> pd.DataFrame:
    rows = []
    for entry in entries:
        for author in entry.authors:
            rows.append({"year": entry.year, "author": abbreviate_author(tex_to_text(author)), "count": 1})
    if not rows:
        return pd.DataFrame(columns=["year", "author", "count"])
    df = pd.DataFrame(rows)
    df = df.groupby(["year", "author"], as_index=False)["count"].sum()
    return df


def _stacked_traces(
    df: pd.DataFrame,
    x_col: str,
    stack_col: str,
    value_col: str,
    x_order: List,
    series_order: List,
    colors: Dict | None = None,
) -> List[Dict]:
    traces = []
    for series in series_order:
        subset = df[df[stack_col] == series]
        counts = []
        for x_value in x_order:
            match = subset[subset[x_col] == x_value]
            counts.append(int(match[value_col].sum()) if not match.empty else 0)
        trace = {"type": "bar", "name": series, "x": x_order, "y": counts}
        if colors and series in colors:
            trace["marker"] = {"color": colors[series]}
        traces.append(trace)
    return traces


def _top_n_authors(df: pd.DataFrame, author_col: str, count_col: str, n: int = 30) -> List[str]:
    totals = df.groupby(author_col, as_index=False)[count_col].sum()
    totals = totals.sort_values(count_col, ascending=False).head(n)
    return totals[author_col].tolist()


def _summary_table(title: str, rows: List, authorship: bool = True) -> str:
    headers = ["区分", "単著", "主著者である共著", "その他の共著", "合計"] if authorship else ["区分", "合計"]
    if authorship:
        rows = [(label, list(counts) + [[sum(cell[0] for cell in counts),
                                       sum(cell[1] for cell in counts)]])
                for label, counts in rows]
    unit = "篇" if authorship else "件"
    heading = "".join(f'<th scope="col">{label}</th>' for label in headers)
    body = "".join(
        '<tr><th scope="row">' + escape(label) + "</th>"
        + "".join(f"<td>{total}{unit} ({recent})</td>" for total, recent in counts) + "</tr>"
        for label, counts in rows
    )
    return (
        '<div class="table-scroll"><table class="summary-table">'
        f"<caption>{escape(title)}</caption><thead><tr>{heading}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>"
    )


def _is_target(author: str) -> bool:
    return re.sub(r"\s+", "", author) in {re.sub(r"\s+", "", name) for name in TARGET_NAMES}


def summarize(entries: List[BibEntry], current_year: int) -> Dict:
    counts = {group: {label: [[0, 0] for _ in range(width)] for label in labels}
              for group, labels, width in [
                  ("papers", ["和文雑誌", "英文雑誌", "国際会議"], 3),
                  ("lectures", ["基調講演", "招待講演"], 1),
                  ("reviews", ["和文", "英文"], 3),
                  ("books", ["和文", "英文"], 3)]}
    for entry in entries:
        positions = [i for i, author in enumerate(entry.authors) if _is_target(author)]
        fields = entry.fields
        role = fields.get("contribution", "").lower()
        group_member = role == "group_member"
        if (not positions and not group_member) or entry.year > current_year:
            continue
        # Editorials remain in the bibliography but are not research-paper counts.
        if fields.get("publication_type", "").lower() == "editorial":
            continue
        if role == "supervisor":
            continue
        lead = bool(positions) and (positions[0] == 0 or role == "lead")
        if "first two authors contributed equally" in fields.get("note", "").lower():
            lead = lead or (bool(positions) and positions[0] < 2)
        column = 2 if group_member else (0 if len(entry.authors) == 1 else (1 if lead else 2))
        # Paper language follows its bibliography section; only books need a field.
        japanese = entry.section in {"djournal_papers", "reviewed_dconference", "non_dconference"}
        if entry.section == "books":
            japanese = fields.get("language", "").lower() in {"ja", "japanese"}
        label = "和文" if japanese else "英文"
        kind = fields.get("publication_type", "").lower()
        if entry.section == "books":
            group = "books"
            if role == "chapter":
                column = 2
        elif entry.section == "invited":
            # lecture_type is reserved for English international conference talks.
            talk = fields.get("lecture_type", "").lower()
            if talk not in {"keynote", "plenary", "invited"}:
                continue
            group, label, column = "lectures", ("招待講演" if talk == "invited" else "基調講演"), 0
        elif kind in {"survey", "commentary", "report"}:
            group = "reviews"
        elif entry.section in SECTION_KEYS | {"djournal_papers"}:
            group = "papers"
            label = {"ijournal_papers": "英文雑誌", "djournal_papers": "和文雑誌",
                     "reviewed_iconference": "国際会議"}[entry.section]
        else:
            continue
        cell = counts[group][label][column]
        cell[0] += 1
        cell[1] += int(current_year - 4 <= entry.year <= current_year)
    return counts


def build_summary_html(entries: List[BibEntry], current_year: int) -> str:
    counts = summarize(entries, current_year)
    return '\n'.join([
        '<section class="summary" lang="ja" aria-labelledby="summary-title">',
        '<h2 id="summary-title">概括表</h2>',
        f'<p class="note">河原塚健人の業績。括弧内は当年を含む直近5年（{current_year - 4}–{current_year}年）。年単位で集計。</p>',
        _summary_table("（1）原著論文（査読付き学術雑誌・国際会議）", list(counts["papers"].items())),
        _summary_table("（2）国際会議講演（本人登壇・共著を含む）", list(counts["lectures"].items()), authorship=False),
        '<p class="note">※ 基調講演：Plenary / Keynote Lecture。招待講演：Invited Lecture。国際会議の併設ワークショップを含む。</p>',
        _summary_table("（3）解説論文、総合報告等（Review / Survey を含む）", list(counts["reviews"].items())),
        _summary_table("（4）著書、編著", list(counts["books"].items())),
        '<p class="note">※ 主著者は筆頭著者・共同筆頭著者（明記されたもの）。監修・巻頭言は除外。分担執筆と参加確認済みの団体著者論文は「その他の共著」。</p>',
        '</section>',
    ])


def build_html(bib_path: Path) -> str:
    entries = load_entries(bib_path)
    df_first = build_first_author_df(entries)
    df_all = build_all_author_df(entries)

    if df_first.empty:
        raise RuntimeError("No entries found in ijournal_papers or reviewed_iconference.")

    years = sorted(df_first["year"].unique().tolist())

    first_authors = sorted(df_first["author"].unique().tolist())
    first_author_colors = {
        author: AUTHOR_COLORS[index % len(AUTHOR_COLORS)]
        for index, author in enumerate(first_authors)
    }
    traces_year_by_first = _stacked_traces(
        df_first,
        x_col="year",
        stack_col="author",
        value_col="count",
        x_order=years,
        series_order=first_authors,
        colors=first_author_colors,
    )

    top_first_authors = _top_n_authors(df_first, "author", "count", n=30)
    df_first_top = df_first[df_first["author"].isin(top_first_authors)]
    traces_first_by_author = _stacked_traces(
        df_first_top,
        x_col="author",
        stack_col="year",
        value_col="count",
        x_order=top_first_authors,
        series_order=years,
    )

    top_all_authors = _top_n_authors(df_all, "author", "count", n=30)
    df_all_top = df_all[df_all["author"].isin(top_all_authors)]
    traces_all_by_author = _stacked_traces(
        df_all_top,
        x_col="author",
        stack_col="year",
        value_col="count",
        x_order=top_all_authors,
        series_order=years,
    )

    kk_df = df_first[df_first["author"] == "K. Kawaharazuka"]
    kk_venues = sorted(kk_df["venue"].unique().tolist())
    traces_kk = _stacked_traces(
        kk_df,
        x_col="year",
        stack_col="venue",
        value_col="count",
        x_order=years,
        series_order=kk_venues,
    )

    context = {
        "traces_year_by_first": traces_year_by_first,
        "traces_first_by_author": traces_first_by_author,
        "traces_all_by_author": traces_all_by_author,
        "traces_kk": traces_kk,
        "years": years,
    }

    return f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>International Journal + International Conference Counts</title>
  <script src=\"https://cdn.plot.ly/plotly-2.27.0.min.js\"></script>
  <style>
    body {{ font-family: "Helvetica Neue", Arial, sans-serif; margin: 24px; color: #1f1f1f; }}
    h1 {{ font-size: 24px; margin-bottom: 8px; }}
    h2 {{ font-size: 18px; margin-top: 32px; }}
    .chart {{ width: 100%; height: 480px; }}
    .note {{ color: #666; font-size: 13px; margin-top: 4px; }}
    .summary {{ max-width: 620px; }}
    .summary .note {{ font-size: 12px; line-height: 1.5; }}
    .table-scroll {{ overflow-x: auto; margin-top: 12px; }}
    .summary-table {{ border-collapse: collapse; width: 100%; max-width: 620px; font-size: 13px; }}
    .summary-table caption {{ text-align: left; font-weight: bold; margin-bottom: 5px; line-height: 1.4; }}
    .summary-table th, .summary-table td {{ border: 1px solid #888; padding: 5px 8px; }}
    .summary-table td:last-child {{ font-weight: bold; background: #f3f4f6; }}
    .summary-table thead th {{ background: #f3f4f6; }}
    .summary-table tbody th {{ text-align: left; white-space: nowrap; }}
    .summary-table td {{ text-align: center; white-space: nowrap; font-variant-numeric: tabular-nums; }}
  </style>
</head>
<body>
  <h1>International Journal + International Conference Counts</h1>
  <div class=\"note\">Data source: main.bib (% ijournal_papers + % reviewed_iconference)</div>

  <h2>Counts by Year (First Author)</h2>
  <div id=\"chart-year-first\" class=\"chart\"></div>

  <h2>Counts by First Author (Top 30, colored by year)</h2>
  <div id=\"chart-first-author\" class=\"chart\"></div>

  <h2>Counts by All Authors (Top 30, colored by year)</h2>
  <div id=\"chart-all-author\" class=\"chart\"></div>

  <h2>K. Kawaharazuka: Counts by Year (colored by venue)</h2>
  <div id=\"chart-kk\" class=\"chart\"></div>

  {build_summary_html(load_entries(bib_path, ALL_SECTIONS), date.today().year)}

  <script>
    const data = {json.dumps(context, ensure_ascii=False)};

    Plotly.newPlot("chart-year-first", data.traces_year_by_first, {{
      barmode: "stack",
      xaxis: {{ title: "Year", type: "category" }},
      yaxis: {{ title: "Count" }},
      margin: {{ t: 20 }}
    }}, {{responsive: true}});

    Plotly.newPlot("chart-first-author", data.traces_first_by_author, {{
      barmode: "stack",
      xaxis: {{ title: "First Author", type: "category" }},
      yaxis: {{ title: "Count" }},
      margin: {{ t: 20 }}
    }}, {{responsive: true}});

    Plotly.newPlot("chart-all-author", data.traces_all_by_author, {{
      barmode: "stack",
      xaxis: {{ title: "Author", type: "category" }},
      yaxis: {{ title: "Count" }},
      margin: {{ t: 20 }}
    }}, {{responsive: true}});

    Plotly.newPlot("chart-kk", data.traces_kk, {{
      barmode: "stack",
      xaxis: {{ title: "Year", type: "category" }},
      yaxis: {{ title: "Count" }},
      margin: {{ t: 20 }}
    }}, {{responsive: true}});
  </script>
</body>
</html>
"""


def main() -> None:
    bib_path = Path(__file__).resolve().parents[1] / "main.bib"
    html = build_html(bib_path)
    OUTPUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
