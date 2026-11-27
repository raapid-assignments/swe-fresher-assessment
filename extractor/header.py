"""Header block parsing."""
import logging
import re
from datetime import date, datetime

logger = logging.getLogger("extractor")

# Header label (case-insensitive) -> output key.
HEADER_LABELS = {
    "note id": "note_id",
    "patient name": "patient_name",
    "mrn": "mrn",
    "dob": "dob",
    "ssn": "ssn",
    "phone": "phone",
    "email": "email",
    "date format": "date_format",
    "date of service": "date_of_service",
}
DATE_FIELDS = ("dob", "date_of_service")

_LINE_RE = re.compile(
    r"(?P<label>" + "|".join(re.escape(label) for label in HEADER_LABELS) + r")"
    r"[ \t]*:(?P<value>[^\n]*)(?:\n|\Z)",
    re.IGNORECASE,
)


def read_header(raw: str) -> tuple[dict[str, str], int]:
    """Return the raw header values by key and the offset where the body starts.

    The header is the run of leading lines with a known header label; text with
    no such lines (e.g. a bare "HPI: ..." snippet) is all body.
    """
    fields: dict[str, str] = {}
    pos = 0
    while match := _LINE_RE.match(raw, pos):
        fields[HEADER_LABELS[match.group("label").lower()]] = match.group("value").strip()
        pos = match.end()
    return fields, pos


def parse_date(value: str) -> date:
    """Parse a header date."""
    try:
        return datetime.strptime(value, "%m/%d/%Y").date()
    except ValueError:
        logger.warning("date %r not valid as MM/DD, fell back to DD/MM", value)
        return datetime.strptime(value, "%d/%m/%Y").date()


def parse_header(raw: str) -> dict:
    """Parse the header block into a dict; dates become datetime.date."""
    header: dict = {key: None for key in HEADER_LABELS.values()}
    fields, _ = read_header(raw)
    for key, value in fields.items():
        if key in DATE_FIELDS:
            value = parse_date(value)
        header[key] = value
    return header
