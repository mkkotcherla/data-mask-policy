"""Check the Draft 2020-12 schema against all valid shared policy fixtures."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
schema = json.loads((ROOT / "specification/policy-schema.json").read_text())
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
checked = 0
for file in ("tests/conformance.json", "examples/industry.json"):
    for fixture in json.loads((ROOT / file).read_text()):
        if not fixture.get("compileError"):
            validator.validate(fixture["policy"])
            checked += 1
print(f"{checked} policy documents passed Draft 2020-12 validation.")
