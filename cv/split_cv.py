"""Build standalone TeX documents on either side of the Publications heading."""

import argparse
from pathlib import Path


def split_document(source, part):
    begin = r"\begin{document}"
    heading = r"\section*{Publications}"
    end = r"\end{document}"
    if any(source.count(marker) != 1 for marker in (begin, heading, end)):
        raise ValueError("Expected one document and one Publications heading")
    preamble, body = source.split(begin)
    summary, publications = body.split(heading)
    if end in summary:
        raise ValueError("Publications heading must be inside the document")
    if part == "publication":
        return preamble + begin + "\n\n" + heading + publications
    return preamble + begin + summary.rstrip() + "\n\n" + end + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--part", choices=("publication", "simple_cv"), required=True)
    args = parser.parse_args()
    args.output.write_text(
        split_document(args.source.read_text(encoding="utf-8"), args.part),
        encoding="utf-8",
    )
