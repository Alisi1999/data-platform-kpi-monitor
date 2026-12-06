from examples.fhir_patient import validate_patient


def test_minimal_import():
    assert validate_patient({"resourceType": "Patient", "id": "demo-1"}) == []


def test_invalid_fields_are_all_reported():
    assert len(validate_patient({"resourceType": "Patient", "id": "", "active": 1, "gender": "?"})) == 3


def test_wrong_resource():
    assert validate_patient({"resourceType": "Observation"})
