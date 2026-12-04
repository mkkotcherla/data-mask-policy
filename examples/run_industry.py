"""Run one synthetic industry policy and print its sanitized JSON output."""

import argparse
import json
from pathlib import Path

from data_mask_policy import create_masker


def main() -> None:
    fixtures = json.loads(Path(__file__).with_name("industry.json").read_text(encoding="utf-8"))
    examples = {fixture["name"]: fixture for fixture in fixtures}

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("industry", choices=examples)
    example = examples[parser.parse_args().industry]

    masker = create_masker(example["policy"])
    output = masker.apply(example["data"], context=example.get("context"))
    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
