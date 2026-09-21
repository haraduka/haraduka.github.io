"""Display English personal names as initials without changing source metadata."""

import re


def abbreviate_author(name: str) -> str:
    name = name.strip()
    # Japanese names and corporate authors are not personal-name initials.
    if (not name or re.search(r"[\u3000-\u9fff]", name)
            or name.endswith(" Collaboration")
            or (name.startswith("{") and name.endswith("}"))):
        return name.strip("{}")
    if "," in name:
        surname, given = (part.strip() for part in name.split(",", 1))
    else:
        parts = name.rsplit(None, 1)
        if len(parts) < 2:
            return name
        given, surname = parts
    # A hyphenated given name is one token (Tsung-Yuan Chen -> T. Chen).
    initials = " ".join(part[0] + "." for part in given.split())
    return initials + " " + surname
