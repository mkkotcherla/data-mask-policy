"""Run standalone benchmarks with PYTHONPATH=python python benchmarks/run.py."""
import json
import math
import os
import platform
import time
import tracemalloc
from collections.abc import Callable

from data_mask_policy import MaskError, compile_policy, mask_card, mask_email, mask_object, mask_phone

RECORD = {"id": 1, "email": "synthetic@example.test", "token": "synthetic-secret"}
POLICY = {
    "schemaVersion": 1,
    "rules": [
        {"id": "email", "path": "rows[*].email", "strategy": "email"},
        {"id": "token", "path": "rows[*].token", "strategy": "remove"},
    ],
}


def rows(n: int) -> dict:
    return {"rows": [RECORD.copy() for _ in range(n)]}


def measure(name: str, action: Callable[[], object], count: int, batch: int = 1) -> dict:
    def elapsed_once() -> float:
        start = time.perf_counter_ns()
        action()
        return (time.perf_counter_ns() - start) / 1000

    first = elapsed_once()
    for _ in range(min(count * batch, 40)):
        action()
    samples = []
    for _ in range(count):
        start = time.perf_counter_ns()
        for _ in range(batch):
            action()
        samples.append((time.perf_counter_ns() - start) / batch / 1000)
    samples.sort()
    tracemalloc.start()
    try:
        action()
        _, heap = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    def percentile(p: float) -> float:
        return samples[math.ceil(count * p) - 1]

    return {
        "name": name, "count": count, "batch": batch, "firstUs": first,
        "opsPerSecond": 1e6 * count / sum(samples), "p50Us": percentile(.5),
        "p95Us": percentile(.95), "p99Us": percentile(.99), "peakTracedBytes": heap,
    }


def main() -> None:
    masker = compile_policy(POLICY)
    strict = compile_policy({**POLICY, "defaultAction": "remove",
                             "allowPaths": ["rows[*].id", "rows[*].email", "rows[*].token"]})
    conditional = compile_policy({**POLICY, "rules": [{
        **POLICY["rules"][0], "when": {"field": "role", "operator": "notEquals", "value": "staff"},
    }]})
    nested = compile_policy({"schemaVersion": 1, "rules": [
        {"id": "nested", "path": "rows[*][*].email", "strategy": "email"}
    ]})
    limited = compile_policy(POLICY, limits={"maxWildcardMatches": 2})
    many_rules = {"schemaVersion": 1, "rules": [
        {"id": f"rule-{index}", "path": f"field{index}", "strategy": "redact"} for index in range(200)
    ]}
    small, medium, large, largest = (rows(n) for n in (1, 100, 1000, 10000))
    nested_data = {"rows": [medium["rows"][:5] for _ in range(5)]}
    deep_path = "child." * 20 + "email"
    deep_data = RECORD
    for _ in range(20):
        deep_data = {"child": deep_data}
    deep = compile_policy({"schemaVersion": 1, "rules": [{"id": "deep", "path": deep_path, "strategy": "email"}]})

    def reject() -> None:
        try:
            limited.apply(medium)
        except MaskError as error:
            if error.code != "WILDCARD_LIMIT_EXCEEDED":
                raise
        else:
            raise AssertionError("Expected wildcard limit")

    results = [
        measure("email", lambda: mask_email(RECORD["email"]), 100, 100),
        measure("phone", lambda: mask_phone("000-000-1234"), 100, 100),
        measure("card", lambda: mask_card("0000000000001234"), 100, 100),
        measure("compile", lambda: compile_policy(POLICY), 100, 30),
        measure("small compiled", lambda: masker.apply(small), 100, 30),
        measure("small compile and apply", lambda: mask_object(small, POLICY), 100, 30),
        measure("deep record", lambda: deep.apply(deep_data), 100),
        measure("nested arrays", lambda: nested.apply(nested_data), 100),
        measure("100 rows", lambda: masker.apply(medium), 100),
        measure("1000 rows", lambda: masker.apply(large), 50),
        measure("10000 rows", lambda: masker.apply(largest), 25),
        measure("100 rows with context", lambda: conditional.apply(medium, context={"role": "external"}), 100),
        measure("100 rows with projection", lambda: strict.apply(medium), 100),
        measure("100 rows with report", lambda: masker.apply_with_report(medium), 100),
        measure("compile 200 rules", lambda: compile_policy(many_rules), 50),
        measure("wildcard limit", reject, 100),
    ]
    print(json.dumps({"runtime": platform.python_version(), "platform": platform.platform(),
                      "processor": platform.processor(), "logicalProcessors": os.cpu_count(), "results": results},
                     indent=2))


if __name__ == "__main__":
    main()
