"""Condition dictionary: CSV loading, ICD-10 normalization and synonym patterns."""
import csv
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "conditions.csv"


@dataclass(frozen=True)
class Condition:
    """One dictionary row; icd10 is already normalized."""

    name: str
    icd10: str
    synonyms: tuple[str, ...]


def normalize_icd10(code: str) -> str:
    """Uppercase, and put a dot after the 3rd character when the code is longer than 3."""
    compact = code.strip().upper().replace(".", "")
    return compact if len(compact) <= 3 else f"{compact[:3]}.{compact[3:]}"


def load_conditions(path: str | Path = DEFAULT_PATH) -> list[Condition]:
    """Read conditions.csv (columns condition, icd10, synonyms with | separators)."""
    with open(path, encoding="utf-8", newline="") as fh:
        return [
            Condition(
                name=row["condition"].strip(),
                icd10=normalize_icd10(row["icd10"]),
                synonyms=tuple(s.strip() for s in row["synonyms"].split("|") if s.strip()),
            )
            for row in csv.DictReader(fh)
        ]


def build_patterns(conditions: list[Condition]) -> list[tuple[tuple[str, ...], Condition]]:
    """Split every synonym into words, to be compared word by word against a note."""
    patterns = []
    for condition in conditions:
        for synonym in condition.synonyms:
            patterns.append((tuple(synonym.split()), condition))
    return patterns
