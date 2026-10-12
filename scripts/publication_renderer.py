"""Section rules and shared HTML/LaTeX rendering for publication pages."""

from dataclasses import dataclass, field
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlparse

if __package__:
    from .author_names import abbreviate_author
    from .tex_text import tex_to_text, tex_to_html
else:
    from author_names import abbreviate_author
    from tex_text import tex_to_text, tex_to_html


@dataclass(frozen=True)
class Section:
    key: str
    heading: str
    style: str = "journal"
    japanese: bool = False
    featured: bool = False  # Include in project, video, and robot pages.
    cv: str | None = None


# Order here is the order on the profile page. Heading whitespace preserves
# the existing generated HTML. Most sections share the journal/conference style.
SECTIONS = (
    Section("ijournal_papers", " International Journal Papers ", featured=True, cv="journal"),
    Section("reviewed_iconference", " International Conference Proceedings (Peer Reviewed) ",
            style="conference", featured=True, cv="proceedings"),
    Section("workshop_abstract", " International Workshop, Extended Abstract, etc. "),
    Section("arxiv_papers", " arXiv ", style="preprint", featured=True),
    Section("djournal_papers", " Domestic Journal Papers ", japanese=True),
    Section("reviewed_dconference", " Domestic Conference Proceedings (Peer Reviewed) ",
            style="conference", japanese=True),
    Section("non_dconference", " Domestic Conference Proceedings (No Reviewed) ",
            style="domestic_conference", japanese=True),
    Section("invited", " Invited Talks, etc.", style="talk", japanese=True),
    Section("books", "Books", style="book", japanese=True),
)

# Add a link here to show it in ordinary publication entries, in this order.
LINKS = (
    ("doi", "Paper Link", "https://doi.org/"),
    ("arxiv", "Arxiv Link", ""),
    ("website", "Project Page", ""),
    ("code", "Source Code", ""),
    ("slide", "Slide", ""),
    ("video", "Video", ""),
)
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


@dataclass
class PublicationOutput:
    publications: str = ""
    awards: str = ""
    projects: str = ""
    videos: str = ""
    robots: dict[str, str] = field(default_factory=dict)
    cv: dict[str, str] = field(default_factory=dict)


def is_profile_author(name, section):
    return "Kawaharazuka" in name or (section.japanese and "河原塚" in name)


def render_authors(paper, section, *, tex=False):
    names = [abbreviate_author(name if tex else tex_to_text(name))
             for name in paper["author"].split(", ")]
    if not tex:
        names = [escape(name) for name in names]
    highlighted = False
    for index, name in enumerate(names):
        if is_profile_author(name, section) and (not highlighted or section.style == "book"):
            names[index] = (r"\underline{\textbf{" + name + "}}" if tex
                            else f"<b><u>{name}</u></b>")
            highlighted = True
    return ", ".join(names)


def render_details(paper, section, *, tex=False):
    """Volume/issue/pages/year shared by HTML and CV entries."""
    fields = []
    if section.style == "journal":
        fields.extend((("volume", ", vol. "), ("number", ", no. ")))
    page_prefix = ", " if section.style == "domestic_conference" else ", pp. "
    fields.extend((("pages", page_prefix), ("year", ", ")))
    return "".join(prefix + (paper[key] if tex else tex_to_html(paper[key]))
                   for key, prefix in fields if key in paper)


def render_note(paper):
    return f", (<b>{tex_to_html(paper['note'])}</b>)" if "note" in paper else ""


def paper_awards(paper):
    return paper.get("award_personal", []) + paper.get("award", [])


def render_links(paper, section):
    links = []
    for key, label, prefix in LINKS:
        if key not in paper or (section.style == "preprint" and key == "doi"):
            continue
        if section.style == "talk":
            if key not in {"website", "slide", "video"}:
                continue
            if key == "website":
                label = "Website"
        links.append(f" <a href={prefix}{paper[key]} target='_blank' rel='noopener noreferrer'>[{label}]</a>")
    return "<br>" + "".join(links) if links else ""


def render_paper(paper, section):
    """Render one citation; exceptional layouts stay explicit and small."""
    text = render_authors(paper, section) + "<br>" + tex_to_html(paper["title"])
    if section.style == "book":
        text += f", <i>{paper['venue_html']}</i>, " + tex_to_html(paper.get("date", paper.get("year", "")))
        if "website" in paper:
            text += f"<br><a href='{paper['website']}' target='_blank' rel='noopener noreferrer'>[Website]</a>"
        return text
    if section.style == "preprint":
        for key in ("howpublished", "year"):
            if key in paper:
                text += ", " + tex_to_html(paper[key])
        return text + render_note(paper) + render_links(paper, section)
    if section.style == "talk" and "note" in paper:
        text += ", " + tex_to_html(paper["note"])
    prefix = ", " if section.style == "journal" else ", in "
    text += prefix + f"<i>{paper['venue_html']}</i>"
    if section.style != "talk":
        text += render_details(paper, section)
    for award in paper_awards(paper):
        text += f", <b><font color='red'>{tex_to_html(award)}</font></b>"
    if section.style == "talk":
        if "date" in paper:
            text += ", " + tex_to_html(paper["date"])
    else:
        text += render_note(paper)
    return text + render_links(paper, section)


def render_tex(paper, section):
    text = render_authors(paper, section, tex=True) + ": ``" + paper["title"] + "''"
    text += r", \textit{" + paper["venue_tex"] + "}" + render_details(paper, section, tex=True)
    for award in paper_awards(paper):
        text += r", \textbf{\textcolor{red}{" + award + "}}"
    if "note" in paper:
        text += r", (\textbf{" + paper["note"] + "})"
    return r"\item " + text + "\n"


def render_award_entries(paper, section):
    """Personal awards appear in the award list only for our first-authored work."""
    if section.style in {"preprint", "book"}:
        return []
    authors = render_authors(paper, section)
    recipients = []
    if is_profile_author(paper["author"].split(", ")[0], section):
        recipients.extend((authors.split(", ")[0], award) for award in paper.get("award_personal", []))
    recipients.extend((authors, award) for award in paper.get("award", []))
    entries = []
    for recipient, award in recipients:
        text = f"<li>{recipient}<br>{tex_to_html(award)}, <i>{paper['venue_html']}</i>"
        if section.key == "workshop_abstract":
            text += render_note(paper)
        if "date" in paper:
            text += ", " + tex_to_html(paper["date"])
        # Undated awards use their publication year for sorting.
        date = paper.get("date", paper["year"])
        order = datetime.strptime(date, "%Y.%m.%d" if "." in date else "%Y")
        entries.append((order, text + "</li>\n"))
    return entries


def youtube_id(url):
    parsed = urlparse(url)
    if parsed.netloc in {"youtu.be", "www.youtu.be"}:
        return parsed.path.strip("/")
    return parse_qs(parsed.query)["v"][0]


def render_publications(papers):
    """Build every page fragment in one ordered pass, without changing papers."""
    output = PublicationOutput()
    project_template = (TEMPLATE_DIR / "project.html").read_text(encoding="utf-8")
    video_template = (TEMPLATE_DIR / "video.html").read_text(encoding="utf-8")
    output.robots = {robot: "" for group in papers.values() for paper in group
                     for robot in paper.get("robots", [])}
    awards = []
    for section in SECTIONS:
        output.publications += f"<h3>{section.heading}</h3>\n<ol>\n"
        cv_entries = []
        for paper in papers[section.key]:
            entry = "<li>" + render_paper(paper, section) + "</li>\n"
            output.publications += entry
            awards.extend(render_award_entries(paper, section))
            if section.cv:
                cv_entries.append(render_tex(paper, section))
            if section.featured:
                if "website" in paper:
                    venue = "arXiv" if section.style == "preprint" else paper["venue_html"]
                    output.projects += project_template.format(
                        card_name=paper["key"], card_title=tex_to_html(paper["title"]),
                        card_text=render_authors(paper, section) + "<br>" + venue,
                        website_url=paper["website"])
                if "video" in paper:
                    output.videos += video_template.format(
                        video_title=tex_to_html(paper["title"]), video_id=youtube_id(paper["video"]))
                for robot in paper.get("robots", []):
                    output.robots[robot] += entry
        output.publications += "</ol>\n"
        if section.cv:
            output.cv[section.cv] = "\\begin{enumerate}\n" + "".join(cv_entries) + "\\end{enumerate}\n"
    output.awards = "\n<ol>\n" + "".join(text for _, text in sorted(awards, reverse=True)) + "</ol>\n"
    return output
