from datetime import date

from extractor.header import parse_header

HEADER = (
    "Note ID: N-000100\n"
    "Patient Name: Anselm Quarles\n"
    "MRN: 12345678\n"
    "DOB: 07/19/1961\n"
    "SSN: 912-34-5678\n"
    "Phone: (212) 555-0123\n"
    "Email: anselm.quarles@example.com\n"
    "Date format: MM/DD/YYYY\n"
    "Date of Service: 08/21/2026\n"
    "\n"
    "HPI: Known asthma.\n"
)


def test_parse_header_fields():
    header = parse_header(HEADER)
    assert header["note_id"] == "N-000100"
    assert header["mrn"] == "12345678"
    assert header["date_format"] == "MM/DD/YYYY"


def test_parse_header_dates():
    header = parse_header(HEADER)
    assert header["dob"] == date(1961, 7, 19)
    assert header["date_of_service"] == date(2026, 8, 21)
