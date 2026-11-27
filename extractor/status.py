"""Status assignment for a mention."""

NEGATION_CUES = ("no ", "denies", "negative for", "without")
UNCERTAIN_CUES = ("possible", "probable", "r/o")
HISTORICAL_CUES = ("h/o", "history of", "s/p")
WINDOW = 30  # characters before the mention that are checked for cues


def get_status(raw: str, start: int, end: int, section: str) -> str:
    """Return affirmed, negated, uncertain, historical or family for raw[start:end]."""
    if section == "family_history":
        return "family"
    before = raw[max(0, start - WINDOW):start].lower()
    if any(cue in before for cue in NEGATION_CUES):
        return "negated"
    if any(cue in before for cue in UNCERTAIN_CUES):
        return "uncertain"
    if any(cue in before for cue in HISTORICAL_CUES):
        return "historical"
    return "affirmed"
