import copy
import json
import random
import unittest
from functools import partial
from pathlib import Path

import data_mask_policy as api

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text())


def rule(path="secret", strategy="redact", **extra):
    return {"id": strategy, "path": path, "strategy": strategy, **extra}


def policy(*rules):
    return {"schemaVersion": 1, "rules": list(rules)}


class CoreTests(unittest.TestCase):
    def expect(self, code, operation):
        with self.assertRaises(api.MaskError) as raised:
            operation()
        self.assertEqual(str(raised.exception), code)
        self.assertEqual(raised.exception.code, code)
        return raised.exception

    def test_conformance_and_industry(self):
        for item in load("tests/conformance.json") + load("examples/industry.json"):
            with self.subTest(case=item["name"]):
                source = copy.deepcopy(item["data"])
                if item.get("compileError"):
                    validation = api.validate_policy(item["policy"], limits=item.get("limits"))
                    self.assertFalse(validation["valid"])
                    self.assertEqual(validation["errors"][0]["code"], item["error"])
                    self.expect(item["error"], partial(api.compile_policy, item["policy"], limits=item.get("limits")))
                else:
                    masker = api.compile_policy(item["policy"], limits=item.get("limits"))
                    context = item.get("context")
                    if "error" in item:
                        self.expect(item["error"], partial(masker.apply, source, context=context))
                    else:
                        output = masker.apply(source, context=context)
                        self.assertEqual(output, item["output"])
                        self.assertEqual(masker.apply_with_report(source, context=context)["data"], item["output"])
                self.assertEqual(source, item["data"])

    def test_scalar_helpers(self):
        for helper, value, expected in [
            (api.mask_string, "sample", "***mple"), (api.mask_email, "sample@example.test", "s***@example.test"),
            (api.mask_phone, "000-000-0000", "***0000"), (api.mask_card, "0000000000000000", "***0000"),
            (api.mask_name, "Alice", "A***"), (api.mask_identifier, "sample", "***mple"),
            (api.mask_account, "sample", "***mple"), (api.mask_ip, "192.0.2.1", "***"),
            (api.redact, None, "[REDACTED]"),
        ]:
            self.assertEqual(helper(value), expected)
        self.assertEqual(api.mask_phone(None), "[REDACTED]")
        self.expect("INVALID_VALUE", lambda: api.mask_name("", {"invalidInput": "error"}))

    def test_policy_snapshot_and_reports(self):
        source = policy(rule(), rule("missing", "full"), rule("tenant", "remove", when={
            "field": "role", "operator": "equals", "value": "external"
        }))
        snapshot = api.create_masker(source)
        source["rules"][0]["path"] = "unrelated"
        data = {"secret": "sensitive-value", "tenant": "sensitive-role", "nested": {"value": 9}}
        result = snapshot.apply_with_report(data, context={"role": "staff"})
        self.assertEqual([item["status"] for item in result["report"]["rules"]], ["matched", "unmatched", "skipped"])
        self.assertEqual(result["data"]["secret"], "[REDACTED]")
        result["data"]["nested"]["value"] = 10
        self.assertEqual(data["nested"]["value"], 9)
        self.assertNotIn("sensitive", json.dumps(result["report"]))
        self.assertEqual(api.validate_policy(source), {"valid": True, "errors": []})
        self.assertEqual(api.mask_object({"secret": "hidden"}, policy(rule()))["secret"], "[REDACTED]")
        self.assertEqual(api.explain_policy(policy(rule()), {"secret": "hidden"})["maskedFields"], 1)

    def test_unsafe_inputs(self):
        class CustomDict(dict):
            def items(self):
                self.fail("called unsafe dict subclass")

        class CustomObject:
            @property
            def __class__(self):
                self.fail("read unsafe attribute")

        cyclic = {}
        cyclic["cycle"] = cyclic
        for value in [CustomDict(), CustomObject(), {1: 2}, {"constructor": 2}, float("nan"), float("inf"),
                      object(), (1, 2), bytes(1), complex(1)]:
            self.expect("UNSUPPORTED_INPUT", partial(api.mask_object, value, policy()))
        self.expect("CIRCULAR_REFERENCE", lambda: api.mask_object(cyclic, policy()))
        shared = {"value": 1}
        result = api.mask_object({"a": shared, "b": shared}, policy())
        self.assertIsNot(result["a"], result["b"])

    def test_custom_strategy_boundaries(self):
        p = policy(rule("secret", "custom", options={"label": "done"}))
        data = {"secret": {"raw": "sensitive"}}

        def callback(value, options):
            value["raw"] = options["label"]
            options["label"] = "changed"
            return value

        strategies = {"custom": callback}
        masker = api.create_masker(p, strategies=strategies)
        strategies["custom"] = lambda *_: 1
        self.assertEqual(masker.apply(data), {"secret": {"raw": "done"}})
        self.assertEqual(masker.apply(data), {"secret": {"raw": "done"}})
        self.assertEqual(data, {"secret": {"raw": "sensitive"}})

        def fail(*_):
            raise RuntimeError("sensitive")

        async def asynchronous(*_):
            return "sensitive"

        self.expect("INVALID_POLICY", lambda: api.create_masker(p, strategies={"custom": asynchronous}))
        self.expect("INVALID_POLICY", lambda: api.create_masker(p, strategies={"redact": callback}))
        self.expect("INVALID_POLICY", lambda: api.create_masker(p, limits={"maxDepth": 999}))
        error = self.expect("CUSTOM_STRATEGY_FAILED", lambda: api.mask_object(data, p, strategies={"custom": fail}))
        self.assertNotIn("sensitive", str(error.__context__))
        for callback in [lambda *_: object(), lambda *_: asynchronous(), lambda *_: float("inf")]:
            self.expect("INVALID_STRATEGY_RESULT", partial(api.mask_object, data, p, strategies={"custom": callback}))

    def test_seeded_determinism_and_no_leakage(self):
        rng = random.Random(17)
        masker = api.create_masker(policy(rule("rows[*].items[*].secret")))
        for _ in range(50):
            data = {"rows": [{"items": [{"secret": f"synthetic_{rng.randint(0, 100)}"}
                                        for _ in range(rng.randrange(5))]} for _ in range(rng.randrange(10))]}
            original = copy.deepcopy(data)
            result = masker.apply(data)
            self.assertEqual(result, masker.apply(data))
            self.assertEqual(data, original)
            self.assertNotIn("synthetic_", json.dumps(result))
