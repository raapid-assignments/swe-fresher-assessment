#!/usr/bin/env python3
"""Build a large corpus for timing by copying the sample notes under new note IDs.

Usage:
  python tools/make_perf_corpus.py --n 5000 --out perf_corpus/
  python -m extractor run perf_corpus/ --out results/

Each copy keeps the original bytes (including CRLF line endings) and only
changes the "Note ID:" value and the file name.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTE_ID_RE = re.compile(r"^(Note ID:[ \t]*)(\S+)", re.MULTILINE)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=5000, help="number of notes to write (default 5000)")
    parser.add_argument("--out", type=Path, required=True, help="output folder")
    parser.add_argument("--notes", type=Path, default=ROOT / "notes", help="source notes folder")
    args = parser.parse_args(argv)

    sources = sorted(args.notes.glob("*.txt"))
    if not sources:
        sys.exit(f"no .txt notes in {args.notes}")
    texts = [path.read_bytes().decode("utf-8") for path in sources]
    args.out.mkdir(parents=True, exist_ok=True)
    for i in range(args.n):
        note_id = f"N-{700001 + i:06d}"
        text = NOTE_ID_RE.sub(lambda m: m.group(1) + note_id, texts[i % len(texts)], count=1)
        (args.out / f"{note_id}.txt").write_bytes(text.encode("utf-8"))
    print(f"wrote {args.n} notes to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
