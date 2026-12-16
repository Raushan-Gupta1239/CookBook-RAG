"""Check that the curated starter records point to the matching source pages."""
import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader


def compact(text):
    return re.sub(r"[^a-z0-9]", "", text.casefold())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    reader = PdfReader(args.pdf)
    records = json.loads((Path(__file__).parent / "data/good_and_cheap.json").read_text(encoding="utf-8"))
    for record in records:
        page = record["pdf_page"]
        text = reader.pages[page - 1].extract_text() or ""
        if compact(record["title"]) not in compact(text):
            raise SystemExit(f"Could not verify {record['title']} on PDF page {page}.")
        print(f"PDF page {page}: {record['title']}")


if __name__ == "__main__":
    main()
