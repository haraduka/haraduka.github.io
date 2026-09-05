#!/usr/bin/env python
"""Export this repository's line-oriented BibTeX without custom metadata."""

from pathlib import Path
import argparse
import re


CUSTOM_FIELDS = {
    'award', 'award_personal', 'robots', 'arxiv', 'video', 'website', 'code',
    'slide', 'publication_type', 'contribution', 'lecture_type', 'international',
}


def strip_metadata(source: str) -> str:
    output = []
    skipping = False
    depth = 0
    quoted = False
    for line in source.splitlines(keepends=True):
        match = re.match(r'^\s*([A-Za-z_][\w-]*)\s*=', line)
        if not skipping and match and match[1].lower() in CUSTOM_FIELDS:
            skipping = True
            value = line[match.end():]
        elif skipping:
            value = line
        else:
            output.append(line)
            continue

        escaped = False
        for char in value:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '%' and not depth and not quoted:
                break
            elif char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
            elif char == '"' and not depth:
                quoted = not quoted
        if depth < 0:
            raise ValueError('Metadata fields must be on separate lines from entry delimiters.')
        skipping = bool(depth or quoted)
    if skipping:
        raise ValueError('Unterminated metadata value in bibliography.')
    return ''.join(output)


def write_simple_bib(bib_path: Path, output_path: Path | None = None) -> Path:
    bib_path = Path(bib_path)
    output_path = Path(output_path) if output_path else bib_path.with_name(bib_path.stem + '_simple.bib')
    if output_path.resolve() == bib_path.resolve():
        raise ValueError('The simple bibliography must not overwrite its source.')
    output_path.write_text(strip_metadata(bib_path.read_text(encoding='utf-8')), encoding='utf-8')
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-f', '--file', type=Path, default=Path(__file__).resolve().parents[1] / 'main.bib')
    parser.add_argument('-o', '--out', type=Path)
    args = parser.parse_args()
    print(f'Wrote {write_simple_bib(args.file, args.out)}')


if __name__ == '__main__':
    main()
