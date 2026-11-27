from extractor.extract import extract_note


def status_of(text):
    results = extract_note(text)
    assert len(results) == 1
    return results[0]["status"]


def test_affirmed_by_default():
    assert status_of("HPI: Known asthma.\n") == "affirmed"


def test_negation_denies():
    assert status_of("HPI: Patient denies chest pain.\n") == "negated"


def test_uncertain_possible():
    assert status_of("HPI: Possible pneumonia.\n") == "uncertain"


def test_historical_h_o():
    assert status_of("HPI: h/o DVT.\n") == "historical"


def test_no_change_in_diabetes():
    assert status_of("HPI: No change in diabetes.\n") == "negated"


def test_family_history_section():
    results = extract_note("Family History:\nMother: breast cancer.\n")
    assert [(r["condition"], r["status"], r["section"]) for r in results] == [
        ("Breast cancer", "family", "family_history")
    ]
