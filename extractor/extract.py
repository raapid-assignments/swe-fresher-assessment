"""Per-note extraction: find synonym mentions, then assign section and status."""
import re
from typing import NamedTuple

from extractor.conditions import Condition, build_patterns, load_conditions
from extractor.header import read_header
from extractor.sections import section_at
from extractor.status import get_status

WORD_RE = re.compile(r"\S+")
PUNCTUATION = ".,;:()[]?!\"'"


class Word(NamedTuple):
    """One whitespace-separated word of the note body and the section it is in."""

    text: str
    start: int
    end: int
    section: str


class WordMatch(NamedTuple):
    """A matched mention: raw[start:end] is the synonym as written in the note."""

    start: int
    end: int


def make_evidence(raw: str, match: WordMatch) -> dict:
    """Evidence object for a mention."""
    return {"start": match.start, "end": match.end - 1, "text": raw[match.start:match.end]}


def clean_word(word: str) -> str:
    """Remove punctuation from both ends of a word."""
    while word and word[0] in PUNCTUATION:
        word = word[1:]
    while word and word[-1] in PUNCTUATION:
        word = word[:-1]
    return word


def tokenize(raw: str, body_start: int) -> list[Word]:
    """Split the body into words, each tagged with its section."""
    return [
        Word(m.group(), m.start(), m.end(), section_at(raw, m.start()))
        for m in WORD_RE.finditer(raw, body_start)
    ]


def find_mentions(raw: str, body_start: int, patterns) -> list[tuple[WordMatch, Condition, str]]:
    """For every synonym, compare it with the words at every position of the body."""
    sections = {word.start: word.section for word in tokenize(raw, body_start)}
    mentions = []
    for pattern, condition in patterns:
        words = [{"text": m.group(), "start": m.start(), "end": m.end()} for m in WORD_RE.finditer(raw, body_start)]
        for i in range(len(words) - len(pattern) + 1):
            window = words[i:i + len(pattern)]
            cleaned = tuple(clean_word(word["text"]) for word in window)
            if cleaned == pattern:
                first, last = window[0], window[-1]
                start = first["start"] + len(first["text"]) - len(first["text"].lstrip(PUNCTUATION))
                end = last["end"] - (len(last["text"]) - len(last["text"].rstrip(PUNCTUATION)))
                mentions.append((WordMatch(start, end), condition, sections[first["start"]]))
    return mentions


def extract_note(raw: str, conditions: list[Condition] | None = None) -> list[dict]:
    """Extract condition mentions from one note's raw text (header included).

    Returns a list sorted by evidence.start; offsets are indices into ``raw``.
    """
    if conditions is None:
        conditions = load_conditions()
    patterns = build_patterns(conditions)
    _, body_start = read_header(raw)
    results = []
    for match, condition, section in find_mentions(raw, body_start, patterns):
        results.append({
            "condition": condition.name,
            "icd10": condition.icd10,
            "status": get_status(raw, match.start, match.end, section),
            "section": section,
            "evidence": make_evidence(raw, match),
        })
    return sorted(results, key=lambda r: r["evidence"]["start"])
