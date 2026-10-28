"""JST/JSPS CSV layouts. Authors stay in full-name form for these exports."""

import csv
from dataclasses import dataclass
from io import StringIO


CSV_COLUMNS = {
    'jst': (
        'DOI',
        '著者名',
        'タイトル',
        '掲載誌・学会名',
        '巻または発表年',
        '発行年または終了年',
        'ページ',
        '査読ありまたは招待講演',
        '国際共著または国際学会',
        'オープンアクセス',
    ),
    'jsps_journal': (
        '区分（論文情報は「１」、根拠データは「２」を入力）',
        '論文番号',
        '根拠データ番号',
        '掲載論文のDOI',
        '著者名',
        '論文標題',
        '雑誌名',
        '巻',
        '発行年',
        '最初と最後の頁',
        '査読の有無',
        '国際共著',
        'オープンアクセス',
        '掲載論文の根拠データ（DOI）',
        '掲載論文の根拠データ（URL）',
        'データの名称',
        'データの説明',
        'データの分野【項目から選択制】',
        'データ種別【項目から選択制】',
        '提供条件',
        'ライセンス条件等の選択',
        '事前連絡確認',
        'リポジトリ情報',
        'データ管理機関',
        'データ管理部署',
        'データ管理部署の連絡先メールアドレス',
    ),
    'jsps_conf': (
        '発表者名',
        '発表title',
        '学会等名',
        '発表年(開始)',
        '発表年(終了)',
        '招待講演',
        '国際学会',
    ),
}


@dataclass(frozen=True)
class ExportRule:
    jst: str
    jsps: str
    invited: str = "0"
    international: str = "0"


# Keep the existing submission layouts: workshops use the JST journal layout,
# while JSPS treats them as international conference presentations.
EXPORT_RULES = {
    "ijournal_papers": ExportRule("journal", "journal"),
    "reviewed_iconference": ExportRule("conference", "conference", international="1"),
    "workshop_abstract": ExportRule("journal", "conference", international="1"),
    "djournal_papers": ExportRule("journal", "journal"),
    "reviewed_dconference": ExportRule("conference", "conference"),
    "non_dconference": ExportRule("conference", "conference"),
    "invited": ExportRule("conference", "conference", invited="1"),
}


def journal_row(paper):
    return [paper.get("doi", "-"), paper["author"], paper["title"], paper["venue"],
            paper.get("volume", "-"), paper.get("year", "-"), paper.get("pages", "-"),
            "1", "0", "0"]


def conference_row(paper, rule, *, missing_year):
    year = paper.get("year", missing_year)
    return [paper["author"], paper["title"], paper["venue"], year, year,
            rule.invited, rule.international]


def jsps_journal_row(paper, number):
    return ["1", str(number), "0", paper.get("doi", ""), paper["author"],
            paper["title"], paper["venue"], paper.get("volume", "-"),
            paper.get("year", ""), paper.get("pages", "-"), "1", "0", "0"] + [""] * 13


def encode_csv(rows):
    buffer = StringIO(newline="")
    csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
    return buffer.getvalue()


def render_csv_exports(papers):
    rows = {"jst": [], "jsps_journal": [], "jsps_conf": []}
    for section, rule in EXPORT_RULES.items():
        for paper in papers[section]:
            # The workshop/etc. section also holds non-research editorials.
            if paper.get("publication_type") == "editorial":
                continue
            rows["jst"].append(journal_row(paper) if rule.jst == "journal"
                               else conference_row(paper, rule, missing_year="-"))
            if rule.jsps == "journal":
                number = len(rows["jsps_journal"]) + 1
                rows["jsps_journal"].append(jsps_journal_row(paper, number))
            else:
                rows["jsps_conf"].append(conference_row(paper, rule, missing_year=""))
    return {name: ",".join(CSV_COLUMNS[name]) + "\n" + encode_csv(data) for name, data in rows.items()}
