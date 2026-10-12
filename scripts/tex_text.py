"""Decode common BibTeX text escapes for display (not a TeX math engine)."""

from html import escape
import re
import unicodedata


ACCENTS = {
    '"': '\u0308', "'": '\u0301', '`': '\u0300', '^': '\u0302',
    '~': '\u0303', '=': '\u0304', '.': '\u0307', 'u': '\u0306',
    'v': '\u030c', 'H': '\u030b', 'c': '\u0327', 'k': '\u0328',
    'r': '\u030a', 'b': '\u0331', 'd': '\u0323',
}
SYMBOLS = {
    '&': '&', '%': '%', '$': '$', '#': '#', '_': '_', '{': '{', '}': '}',
    ' ': ' ', ',': ' ', ';': ' ', '!': '', '\\': '\n',
    'ae': 'æ', 'AE': 'Æ', 'oe': 'œ', 'OE': 'Œ', 'aa': 'å', 'AA': 'Å',
    'o': 'ø', 'O': 'Ø', 'l': 'ł', 'L': 'Ł', 'ss': 'ß', 'i': 'ı', 'j': 'ȷ',
    'textbackslash': '\\', 'textasciitilde': '~', 'textasciicircum': '^',
    'textendash': '–', 'textemdash': '—', 'textquotedblleft': '“',
    'textquotedblright': '”', 'textquoteleft': '‘', 'textquoteright': '’',
    'copyright': '©', 'textcopyright': '©', 'textregistered': '®',
    'texttrademark': '™', 'textdegree': '°', 'pounds': '£',
    'LaTeX': 'LaTeX', 'TeX': 'TeX', 'ldots': '…', 'dots': '…',
}
TEXT_COMMANDS = {'textit', 'textbf', 'textrm', 'textsf', 'texttt', 'emph',
                 'textnormal', 'mbox', 'mathrm', 'mathbf'}
TOKEN = re.compile(r'\\([a-zA-Z]+|[^a-zA-Z])')


def unwrap_bib_value(value: str) -> str:
    """Remove enclosing value/group braces, preserving embedded TeX groups."""
    while value.startswith('{') and value.endswith('}'):
        depth = 0
        end = None
        for match in re.finditer(r'\\.|[{}]', value):
            if match[0] == '{':
                depth += 1
            elif match[0] == '}':
                depth -= 1
                if depth == 0:
                    end = match.end()
                    break
        if end != len(value):
            break
        value = value[1:-1]
    return value


def tex_to_text(value: str) -> str:
    """Convert accents/symbols to Unicode; leave unknown commands visible."""
    def parse(index, grouped=False):
        result = []
        while index < len(value):
            char = value[index]
            if char == '}' and grouped:
                return ''.join(result), index + 1
            if char == '{':
                text, index = parse(index + 1, True)
                result.append(text)
                continue
            if char == '\\' and (match := TOKEN.match(value, index)):
                command = match[1]
                index = match.end()
                if command.isalpha():
                    while index < len(value) and value[index].isspace():
                        index += 1
                if command in ACCENTS:
                    if index < len(value) and value[index] == '{':
                        base, index = parse(index + 1, True)
                    elif index < len(value) and value[index] == '\\':
                        base_match = TOKEN.match(value, index)
                        base = SYMBOLS.get(base_match[1], base_match[0])
                        index = base_match.end()
                    else:
                        base = value[index:index + 1]
                        index += len(base)
                    if base:
                        base = base.replace('ı', 'i').replace('ȷ', 'j')
                        result.append(unicodedata.normalize('NFC', base[0] + ACCENTS[command]) + base[1:])
                    else:
                        result.append(match[0])
                elif command in SYMBOLS:
                    result.append(SYMBOLS[command])
                elif command not in TEXT_COMMANDS:
                    result.append(match[0])
                continue
            result.append(char)
            index += 1
        return ''.join(result), index

    return parse(0)[0]


def tex_to_html(value: str) -> str:
    """Decode before escaping, so literal &, <, > and quotes remain text."""
    return escape(tex_to_text(value))
