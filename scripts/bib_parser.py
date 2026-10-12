"""Read this site's BibTeX: section comments and one field per line.

Values preserve embedded TeX commands/groups for CV output. Only enclosing
value braces and page ranges are normalized. Repeated award fields are lists;
other fields are strings.
Unknown fields are retained, so adding display metadata needs no parser change.
This is deliberately not a general-purpose BibTeX/LaTeX parser.
"""

from pathlib import Path
import re

if __package__:
    from .tex_text import unwrap_bib_value, tex_to_html
else:
    from tex_text import unwrap_bib_value, tex_to_html


STRING = re.compile(r'@string\{\s*(\w+)\s*=\s*"(.*)"\s*\}', re.I)
# Entry keys end at the first comma, matching historical repository parsing.
ENTRY = re.compile(r'@\w+\{\s*([^,]+),.*$')
FIELD = re.compile(r'\s*(\w+)\s*=\s*(.*?)\s*,?\s*$')


def read_bibliography(path, section_keys):
    """Return {section: [paper, ...]} in source order; close the file on return."""
    sections = {key: [] for key in section_keys}
    venues = {}
    section = None
    paper = None
    for line_number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("%"):
            marker = line.lstrip("%").strip()
            if marker in sections:
                section = marker
            continue
        if match := STRING.fullmatch(line):
            venues[match[1]] = match[2]
            continue
        if match := ENTRY.fullmatch(line):
            if paper is not None or section is None:
                raise ValueError(f"{path}:{line_number}: entry outside a section or unclosed entry")
            paper = {"key": match[1]}
            continue
        if line == "}" and paper is not None:
            sections[section].append(paper)
            paper = None
            continue
        match = FIELD.fullmatch(line)
        if paper is None or match is None:
            raise ValueError(f"{path}:{line_number}: expected one BibTeX field per line")
        name, value = match.groups()
        value = unwrap_bib_value(value)
        if name in {"award", "award_personal"}:
            paper.setdefault(name, []).append(value)
        elif name == "author":
            paper[name] = value.replace(" and", ",")
        elif name == "pages":
            paper[name] = value.replace("--", "-")
        elif name == "robots":
            paper[name] = value.split("+")
        elif name in {"journal", "booktitle"}:
            paper["venue"] = venues.get(value, value)
            paper["venue_html"] = tex_to_html(paper["venue"])
            paper["venue_tex"] = paper["venue"]
            if value in venues:
                paper["venue_html"] += f" (<b>{value}</b>)"
                paper["venue_tex"] += r" (\textit{\textbf{" + value + "}})"
        else:
            paper[name] = value
    if paper is not None:
        raise ValueError(f"{path}: unclosed entry {paper['key']}")
    return sections
