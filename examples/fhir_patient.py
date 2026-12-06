"""Small import check for persisted FHIR R4 Patient JSON records."""
import argparse
import json
import re
from pathlib import Path


def validate_patient(resource):
    if not isinstance(resource, dict) or resource.get("resourceType") != "Patient":
        return ["expected a Patient resource"]
    issues = []
    identifier = resource.get("id")
    if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9.-]{1,64}", identifier):
        issues.append("local import requires a valid logical id")
    if "active" in resource and type(resource["active"]) is not bool:
        issues.append("active must be a JSON boolean")
    if "gender" in resource and resource["gender"] not in ("male", "female", "other", "unknown"):
        issues.append("unrecognized administrative gender")
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    resource = json.loads(parser.parse_args().input.read_text())
    issues = validate_patient(resource)
    print(json.dumps({"issues": issues}))
    raise SystemExit(bool(issues))
