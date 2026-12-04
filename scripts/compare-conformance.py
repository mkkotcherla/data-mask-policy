"""Compare normalized report, output and error metadata across both compiled engines."""
import json
import subprocess
from pathlib import Path

from data_mask_policy import MaskError, compile_policy, validate_policy

ROOT = Path(__file__).resolve().parents[1]


def run_python(fixtures):
    results = []
    for item in fixtures:
        limits = item.get("limits")
        if item.get("compileError"):
            results.append(validate_policy(item["policy"], limits=limits))
        else:
            try:
                masker = compile_policy(item["policy"], limits=limits)
                results.append(masker.apply_with_report(item["data"], context=item.get("context")))
            except MaskError as error:
                results.append({"error": error.code, "ruleIndex": error.rule_index})
    return results


def main():
    fixtures = []
    for path in ("tests/conformance.json", "examples/industry.json"):
        fixtures.extend(json.loads((ROOT / path).read_text()))
    result = subprocess.run(
        ["node", "--input-type=module", "-e", """
      import { readFileSync } from 'node:fs';
      import { compilePolicy, validatePolicy } from 'data-mask-policy';
      const fixtures = JSON.parse(readFileSync(0, 'utf8'));
      const results = fixtures.map(item => {
        const options = item.limits ? { limits: item.limits } : {};
        if (item.compileError) return validatePolicy(item.policy, options);
        try {
          return compilePolicy(item.policy, options).applyWithReport(
            item.data, 'context' in item ? { context: item.context } : {},
          );
        } catch (error) {
          return { error: error.code, ruleIndex: error.ruleIndex ?? null };
        }
      });
      console.log(JSON.stringify(results));
        """],
        input=json.dumps(fixtures), encoding="utf-8", capture_output=True, check=True, cwd=ROOT,
    )
    actual = json.loads(result.stdout)
    expected = run_python(fixtures)
    if len(actual) != len(expected):
        raise SystemExit("Different result counts")
    for item, left, right in zip(fixtures, actual, expected):
        if json.dumps(left, sort_keys=True) != json.dumps(right, sort_keys=True):
            raise SystemExit(f"Cross-language comparison failed for {item['name']}")
    print(f"{len(fixtures)} cross-language results matched, including reports and stable errors.")


if __name__ == "__main__":
    main()
