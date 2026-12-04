# Python API

Import from `data_mask_policy`. Functions are synchronous, typed and offline. Every operation leaves the original data and configuration intact. Errors raise `MaskError`, except validation which returns the first error in a dictionary. Keyword options default to `None` and are treated as empty options.

## Policy functions

| Signature | Usage and result |
| --- | --- |
| `validate_policy(policy: object, *, limits: Limits \| None = None, strategies: dict[str, CustomStrategy] \| None = None) -> PolicyValidation` | Validate and snapshot a candidate. Returns a dictionary with `valid` and an `errors` list. |
| `compile_policy(policy: MaskPolicy, *, limits: Limits \| None = None, strategies: dict[str, CustomStrategy] \| None = None) -> CompiledPolicy` | Compile and return the reusable policy snapshot. |
| `create_masker(policy, *, limits=None, strategies=None) -> CompiledPolicy` | Alias of `compile_policy` with the same types and behavior. |
| `mask_object(data: JsonValue, policy: MaskPolicy, *, context: MaskContext \| None = None, limits: Limits \| None = None, strategies: dict[str, CustomStrategy] \| None = None) -> JsonValue` | Compile and apply in one call. Shape and value types may change. |
| `explain_policy(policy: MaskPolicy, synthetic_data: JsonValue, *, context: MaskContext \| None = None, limits: Limits \| None = None, strategies: dict[str, CustomStrategy] \| None = None) -> MaskReport` | Compile, execute on the synthetic input, and return the report. |
| `CompiledPolicy.apply(data: JsonValue, *, context: MaskContext \| None = None) -> JsonValue` | Return a detached sanitized value. |
| `CompiledPolicy.apply_with_report(data: JsonValue, *, context: MaskContext \| None = None) -> MaskResult` | Return a dictionary of `data` and `report`. |

`CompiledPolicy` instances come from the factories. `Masker` is an alias of `CompiledPolicy`. `Limits` has optional integer fields with names and bounds from the [shared specification](../specification/semantics.md). A `CustomStrategy` is a callable taking `(JsonValue, dict[str, JsonValue])` and returning `JsonValue`. Use trusted synchronous functions. They get independent copies of their arguments. Simulation also executes them. Each request starts with fresh traversal and diagnostic state. Reuse the masker for repeated calls to avoid compilation overhead.

```python
from data_mask_policy import compile_policy, create_masker, explain_policy, mask_object, validate_policy

policy = {"schemaVersion": 1, "rules": [{"id": "email", "path": "email", "strategy": "email"}]}
record = {"email": "demo@example.test"}
print(validate_policy(policy)["valid"])                           # True
print(compile_policy(policy).apply(record))                        # {'email': 'd***@example.test'}
print(create_masker(policy).apply_with_report(record)["data"])     # {'email': 'd***@example.test'}
print(mask_object(record, policy))                                 # {'email': 'd***@example.test'}
print(explain_policy(policy, record)["matchedRules"])              # 1
```

### Custom strategy and errors

```python
from data_mask_policy import MaskError, create_masker

def bucket(value, _options):
    return "10+" if type(value) in (int, float) and value >= 10 else "[REDACTED]"

masker = create_masker({
    "schemaVersion": 1,
    "rules": [{"id": "count", "path": "count", "strategy": "bucket", "required": True}],
}, strategies={"bucket": bucket})

print(masker.apply({"count": 12}))  # {'count': '10+'}

try:
    masker.apply({})
except MaskError as error:
    print(error.code, error.rule_index)  # MISSING_REQUIRED_FIELD 0
```

`MaskError(code: MaskErrorCode, rule_index: int | None = None, other_rule_index: int | None = None)` stores a stable code and optional zero-based rule indices. The message is the code alone. Public error attributes are Pythonic. JSON reports and validation retain the shared camel-case wire format. See the [error table](../specification/semantics.md#strategies-and-errors) for recovery decisions. Avoid rendering tracebacks with local variables in log aggregation.

## Scalar functions

Each has signature `(value: object, options: MaskStrategyOptions | None = None) -> str`. Scalar helpers apply a single strategy without compiling a policy. Text helpers use the configured invalid-input fallback for unsupported objects, empty strings and null. `redact` uses no original data. Invalid options and resource violations raise `MaskError`. See the [strategy reference](masking-strategies.md) for exact behavior.

```python
from data_mask_policy import (
    mask_account, mask_card, mask_email, mask_identifier, mask_ip, mask_name, mask_phone, mask_string, redact,
)

print(mask_string("ABC1234"))              # ***1234
print(mask_email("demo@example.test"))     # d***@example.test
print(mask_phone("000-000-1234"))          # ***1234
print(mask_card("0000000000001234"))       # ***1234
print(mask_name("李小明"))                   # 李***
print(mask_identifier("ID-1234"))         # ***1234
print(mask_account("AC-1234"))            # ***1234
print(mask_ip("192.0.2.5"))                # ***
print(redact(None))                        # [REDACTED]
print(mask_string("四🦉二", {"visibleSuffix": 1, "preserveLength": True}))  # **二
```


## Mask a field or an entire retail record

Use `mask_identifier(value, options)` to mask an individual loyalty ID. Use `mask_object(data, policy)` to mask it inside a record while keeping other approved fields. Python function names use snake_case. Shared JSON policy and option keys use the same spelling in both runtimes, including `allowPaths`, `visibleSuffix`, and `maskChar`.

```python
import json

from data_mask_policy import mask_identifier, mask_object

print(mask_identifier("LOYALTY-0123", {"visibleSuffix": 2, "maskChar": "#"}))
# ###23

policy = {
    "schemaVersion": 1,
    "defaultAction": "remove",
    "allowPaths": ["activity", "loyaltyId"],
    "rules": [{
        "id": "mask-loyalty-id",
        "path": "loyaltyId",
        "strategy": "identifier",
        "options": {"visibleSuffix": 4, "maskChar": "*"},
    }],
}
record = {"activity": "points-earned", "loyaltyId": "LOYALTY-0123", "internal": "synthetic"}
print(json.dumps(mask_object(record, policy), separators=(",", ":")))
# {"activity":"points-earned","loyaltyId":"***0123"}
```

[Browse the industry field matrix](https://github.com/mkkotcherla/data-mask-policy#fields-you-can-mask-by-industry) · [Run the retail fixture](industry-use-cases.md#retail--retail)

## Type exports

| Names | Meaning |
| --- | --- |
| `JsonScalar`, `JsonValue` | Recursive JSON input and output types |
| `MaskPolicy`, `MaskRule`, `MaskStrategy`, `MaskStrategyOptions` | Typed policy and rules, names and options |
| `MaskContext`, `MaskCondition` | Context values and condition dictionaries |
| `Limits`, `CustomStrategy` | Runtime bounds and trusted function signature |
| `CompiledPolicy`, `Masker`, `MaskResult`, `MaskReport` | Factories' reusable result and report types |
| `MaskErrorCode`, `PolicyValidation` | Stable code union and validation result type |

```python
from data_mask_policy import JsonValue, MaskPolicy, create_masker

policy: MaskPolicy = {"schemaVersion": 1, "rules": [{"id": "token", "path": "token", "strategy": "remove"}]}
result: JsonValue = create_masker(policy).apply({"id": 7, "token": "synthetic"})
print(result)  # {'id': 7}
```
