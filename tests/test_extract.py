from extractor.extract import extract_note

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
)


def test_finds_a_condition():
    results = extract_note("HPI: Pt with CHF.\n")
    assert len(results) == 1
    item = results[0]
    assert item["condition"] == "Heart failure"
    assert item["icd10"] == "I50.9"
    assert item["section"] == "hpi"
    assert item["evidence"]["start"] == 13
    assert item["evidence"]["text"] == "CHF"


def test_results_sorted_by_start():
    results = extract_note("HPI: Pt with HTN and COPD.\n")
    assert [r["condition"] for r in results] == [
        "Essential hypertension",
        "Chronic obstructive pulmonary disease",
    ]
    starts = [r["evidence"]["start"] for r in results]
    assert starts == sorted(starts)


def test_output_schema():
    item = extract_note("HPI: Known asthma.\n")[0]
    assert set(item) == {"condition", "icd10", "status", "section", "evidence"}
    assert set(item["evidence"]) == {"start", "end", "text"}


def test_header_block_is_not_searched():
    results = extract_note(HEADER + "HPI: Known asthma.\n")
    assert [r["condition"] for r in results] == ["Asthma"]


def test_note_without_conditions():
    assert extract_note("HPI: Doing well, no complaints today.\n") == []
