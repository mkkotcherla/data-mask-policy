"""Execute the published README and API examples against the local build."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_ENV = {**os.environ, "PYTHONPATH": str(ROOT / "python")}
FENCE = re.compile(r"^\x60{3}(js|python)\n(.*?)^\x60{3}$", re.M | re.S)
EXPECTATIONS = {
    "README.md": [
        ("d***@example.test", "orders"), ("d***@example.test", "orders"),
        ('{"transactionRef":"TX-DEMO-1","cardNumber":"***1234"}',),
        ('{"transactionRef":"TX-DEMO-1","cardNumber":"***1234"}',),
        ('{"appointmentStatus":"checked-in","patientId":"[REDACTED]"}',),
        ('{"orderId":"ORDER-DEMO","email":"d***@example.test"}',),
        ('{"incident":"INC-DEMO"}',),
        ("{ id: 7 }", "1"), ("{'id': 7}", "1"),
        ("[REDACTED]", "salary"), ("REF-***123",), ("statusCode: 200", "d***@example.test"),
    ],
    "docs/api-javascript.md": [
        ("true", "d***@example.test", "1"), ("10+", "MISSING_REQUIRED_FIELD 0"), ("***1234", "**二"),
        ('###23', '{"activity":"points-earned","loyaltyId":"***0123"}'),
    ],
    "docs/api-python.md": [
        ("True", "d***@example.test", "1"), ("10+", "MISSING_REQUIRED_FIELD 0"), ("***1234", "**二"),
        ('###23', '{"activity":"points-earned","loyaltyId":"***0123"}'),
        ("id", "7"),
    ],
    "docs/industry-use-cases.md": [("TX-DEMO-1", "***1234"), ("TX-DEMO-1", "***1234")],
}


def verify_industry_commands():
    guide = (ROOT / "docs/industry-use-cases.md").read_text(encoding="utf-8")
    fixtures = json.loads((ROOT / "examples/industry.json").read_text(encoding="utf-8"))
    sections = re.findall(r"^## [^\n]+ · \x60([a-z-]+)\x60\n(.*?)(?=^## |\Z)", guide, re.M | re.S)
    documented = dict(sections)
    assert len(sections) == len(fixtures), "Industry section count"

    for fixture in fixtures:
        industry = fixture["name"]
        section = documented[industry]
        javascript = ["node", "examples/run-industry.mjs", industry]
        python = ["python", "examples/run_industry.py", industry]
        assert " ".join(javascript) in section, industry
        assert "PYTHONPATH=python " + " ".join(python) in section, industry

        for command in (javascript, [sys.executable, *python[1:]]):
            result = subprocess.run(
                command, cwd=ROOT, env=EXAMPLE_ENV, encoding="utf-8", capture_output=True, check=True,
            )
            assert json.loads(result.stdout) == fixture["output"], (industry, command)

    print(f"{2 * len(fixtures)} documented industry invocations produced the expected JSON in Node.js and Python.")


def main():
    count = 0
    for name, expectations in EXPECTATIONS.items():
        blocks = FENCE.findall((ROOT / name).read_text())
        assert len(blocks) == len(expectations), name
        for (language, source), expected in zip(blocks, expectations):
            command = ["node", "--input-type=module"] if language == "js" else [sys.executable, "-"]
            result = subprocess.run(
                command, input=source, encoding="utf-8", capture_output=True, cwd=ROOT,
                env=EXAMPLE_ENV, check=False,
            )
            if result.returncode or any(item not in result.stdout for item in expected):
                raise SystemExit(f"{name} failed to produce its documented output:\n{result.stderr}")
            count += 1
    print(f"{count} README, API and industry code blocks executed with expected output.")
    verify_industry_commands()


if __name__ == "__main__":
    main()
