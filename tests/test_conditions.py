from extractor.conditions import load_conditions, normalize_icd10


def test_load_conditions():
    conditions = load_conditions()
    assert len(conditions) == 40
    names = {c.name for c in conditions}
    assert "Heart failure" in names
    assert all(c.synonyms for c in conditions)


def test_icd10_adds_dot_after_third_character():
    assert normalize_icd10("E119") == "E11.9"
    assert normalize_icd10("F17210") == "F17.210"


def test_icd10_three_character_code_unchanged():
    assert normalize_icd10("I10") == "I10"
