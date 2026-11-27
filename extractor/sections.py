"""Section detection."""

SECTION_HEADERS = {
    "Chief Complaint:": "chief_complaint",
    "HPI:": "hpi",
    "Past Medical History:": "pmh",
    "Past Surgical History:": "psh",
    "Medications:": "medications",
    "Allergies:": "allergies",
    "Family History:": "family_history",
    "Social History:": "social_history",
    "Review of Systems:": "ros",
    "Physical Exam:": "physical_exam",
    "Assessment and Plan:": "assessment_plan",
    "Plan:": "assessment_plan",
}


def section_at(raw: str, position: int) -> str:
    """Name of the section that contains ``position`` ("unknown" before the first header)."""
    section = "unknown"
    offset = 0
    for line in raw.splitlines(keepends=True):
        text = line.rstrip("\r\n")
        if offset <= position:
            for label, name in SECTION_HEADERS.items():
                if text.startswith(label):
                    section = name
        offset += len(line)
    return section
