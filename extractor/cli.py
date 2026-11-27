"""Command line interface: ``python -m extractor run NOTES_DIR --out OUT_DIR``."""
import argparse
import json
import logging
import sys
import uuid
from pathlib import Path

from extractor.extract import extract_note
from extractor.header import parse_header

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
SNIPPET_RADIUS = 30

logger = logging.getLogger("extractor")


def configure_logging(level: str) -> None:
    """Send the ``extractor`` logger to stderr."""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.handlers[:] = [handler]
    logger.setLevel(level)
    logger.propagate = False


def process_note(raw: str, fallback_id: str, out_dir: Path) -> dict:
    """Extract one note, write its JSON file, and return its manifest entry."""
    header = parse_header(raw)
    note_id = header["note_id"] or fallback_id
    request_id = uuid.uuid4().hex
    logger.info("request_id=%s note_id=%s header=%s", request_id, note_id, header)
    for line in raw.splitlines():
        logger.debug("request_id=%s scanning line: %s", request_id, line)
    results = extract_note(raw)
    for item in results:
        start, end = item["evidence"]["start"], item["evidence"]["end"]
        snippet = raw[max(0, start - SNIPPET_RADIUS):end + SNIPPET_RADIUS].replace("\n", " ")
        logger.info(
            'request_id=%s note_id=%s match condition="%s" icd10=%s status=%s section=%s snippet="%s"',
            request_id, note_id, item["condition"], item["icd10"], item["status"], item["section"], snippet,
        )
    (out_dir / f"{note_id}.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    service = header["date_of_service"]
    return {
        "note_id": note_id,
        "date_of_service": service.isoformat() if service else None,
        "n_conditions": len(results),
    }


def run(notes_dir: Path, out_dir: Path) -> int:
    """Process every ``*.txt`` in ``notes_dir``; return a process exit code."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for path in sorted(notes_dir.glob("*.txt")):
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        manifest.append(process_note(raw, path.stem, out_dir))
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    logger.info("done notes=%d", len(manifest))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run."""
    parser = argparse.ArgumentParser(prog="extractor", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run_cmd = commands.add_parser("run", help="extract conditions from a folder of notes")
    run_cmd.add_argument("notes_dir", type=Path)
    run_cmd.add_argument("--out", required=True, type=Path)
    run_cmd.add_argument("--log-level", default="INFO", type=str.upper, choices=LOG_LEVELS)
    args = parser.parse_args(argv)
    configure_logging(args.log_level)
    return run(args.notes_dir, args.out)
