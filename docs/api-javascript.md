# JavaScript and TypeScript API

Import named exports from `data-mask-policy`. CommonJS uses synchronous destructuring from `require('data-mask-policy')`. All APIs process in memory, preserve the caller's inputs, and throw `MaskError` on failure except `validatePolicy`, which returns the first validation error. Policy and call options default to an empty object.

## Policy functions

| Signature | Usage and result |
| --- | --- |
| `validatePolicy(policy: unknown, options?: MaskerOptions): PolicyValidation` | Copies and validates the proposed policy. Returns `{valid:true, errors:[]}` or `{valid:false, errors:[{code, ruleIndex?, otherRuleIndex?}]}`. |
| `compilePolicy(policy: MaskPolicy, options?: MaskerOptions): CompiledPolicy` | Validates and snapshots the policy, options and callback references. Returns a reusable frozen masker. |
| `createMasker(policy: MaskPolicy, options?: MaskerOptions): Masker` | Alias of compilation with the same behavior. |
| `maskObject(data: JsonValue, policy: MaskPolicy, options?: OperationOptions): JsonValue` | Compiles and applies the policy in one call. The output may have a different shape. |
| `explainPolicy(policy: MaskPolicy, syntheticData: JsonValue, options?: OperationOptions): MaskReport` | Compiles and runs the policy, returning only the diagnostics. Use synthetic data and remember the run executes active custom callbacks. |
| `Masker.apply(data: JsonValue, options?: ApplyOptions): JsonValue` | Applies the compiled policy and returns an independent JSON tree. |
| `Masker.applyWithReport(data: JsonValue, options?: ApplyOptions): MaskResult` | Returns `{data, report}`. The output matches `apply` for equivalent inputs and deterministic callbacks. |

`MaskerOptions` has optional `limits: Limits` and `strategies: Record<string, CustomStrategy>`. `ApplyOptions` has optional `context: MaskContext`. `OperationOptions` combines both. Each `CustomStrategy` has signature `(value: JsonValue, options: Record<string, JsonValue>) => JsonValue`. Callbacks must be trusted synchronous functions. Regular policy failures and runtime failures use the codes in the [shared specification](../specification/semantics.md). Extra keys in options throw. Compile outside request paths to avoid repeated validation and path parsing. Request-local planning and reports are independent, so compiled instances can be reused across requests when registered callbacks use safe state.

```js
import { compilePolicy, createMasker, explainPolicy, maskObject, validatePolicy } from 'data-mask-policy';

const policy = {
  schemaVersion: 1,
  rules: [{ id: 'email', path: 'email', strategy: 'email' }],
};
const data = { email: 'demo@example.test' };
console.log(validatePolicy(policy).valid);                        // true
console.log(compilePolicy(policy).apply(data));                  // { email: 'd***@example.test' }
console.log(createMasker(policy).applyWithReport(data).data);    // { email: 'd***@example.test' }
console.log(maskObject(data, policy));                           // { email: 'd***@example.test' }
console.log(explainPolicy(policy, data).matchedRules);           // 1
```

### Custom strategy and errors

```js
import { createMasker, MaskError } from 'data-mask-policy';

const masker = createMasker({
  schemaVersion: 1,
  rules: [{ id: 'bucket', path: 'count', strategy: 'bucket', required: true }],
}, {
  strategies: { bucket: value => typeof value === 'number' && value >= 10 ? '10+' : '[REDACTED]' },
});
console.log(masker.apply({ count: 12 })); // { count: '10+' }

try {
  masker.apply({});
} catch (error) {
  if (!(error instanceof MaskError)) throw error;
  console.log(error.code, error.ruleIndex); // MISSING_REQUIRED_FIELD 0
}
```

`new MaskError(code: MaskErrorCode, ruleIndex?: number, otherRuleIndex?: number)` stores the stable code and optional zero-based configuration indices. Error messages contain only the code. Use it for routing failures and avoid logging payloads or raw callback data.

## Scalar functions

Each has signature `(value: unknown, options?: MaskStrategyOptions): string`. Independent calls need no policy compilation. `maskString`, `maskEmail`, `maskPhone`, `maskCard`, `maskName`, `maskIdentifier`, `maskAccount`, `maskIP` and `redact` use the corresponding defaults below. Unsupported option keys or bounds throw. Non-strings take the invalid-input fallback for text strategies. `redact` ignores the original value. Options, inputs and outputs honor the limits and contracts in the [strategy reference](masking-strategies.md).

```js
import { maskString, maskEmail, maskPhone, maskCard, maskName,
  maskIdentifier, maskAccount, maskIP, redact } from 'data-mask-policy';

console.log(maskString('ABC1234'));            // ***1234
console.log(maskEmail('demo@example.test'));   // d***@example.test
console.log(maskPhone('000-000-1234'));        // ***1234
console.log(maskCard('0000000000001234'));     // ***1234
console.log(maskName('李小明'));                 // 李***
console.log(maskIdentifier('ID-1234'));       // ***1234
console.log(maskAccount('AC-1234'));          // ***1234
console.log(maskIP('192.0.2.5'));              // ***
console.log(redact(null));                    // [REDACTED]
console.log(maskString('四🦉二', { visibleSuffix: 1, preserveLength: true })); // **二
```


## Mask a field or an entire retail record

Use `maskIdentifier(value, options)` when you already have the value. Use `maskObject(data, policy)` to select the field by its `path`, protect it with the `identifier` strategy, and control which fields are returned. The policy uses `options.visibleSuffix` and `options.maskChar` for the same controls as the scalar helper.

```js
import { maskIdentifier, maskObject } from 'data-mask-policy';

console.log(maskIdentifier('LOYALTY-0123', { visibleSuffix: 2, maskChar: '#' }));
// ###23

const policy = {
  schemaVersion: 1,
  defaultAction: 'remove',
  allowPaths: ['activity', 'loyaltyId'],
  rules: [{
    id: 'mask-loyalty-id',
    path: 'loyaltyId',
    strategy: 'identifier',
    options: { visibleSuffix: 4, maskChar: '*' },
  }],
};
const record = { activity: 'points-earned', loyaltyId: 'LOYALTY-0123', internal: 'synthetic' };
console.log(JSON.stringify(maskObject(record, policy)));
// {"activity":"points-earned","loyaltyId":"***0123"}
```

[Browse the industry field matrix](https://github.com/mkkotcherla/data-mask-policy#fields-you-can-mask-by-industry) · [Run the retail fixture](industry-use-cases.md#retail--retail)

## Type exports

| Names | Meaning |
| --- | --- |
| `JsonScalar`, `JsonValue` | Scalar or recursively structured data domain |
| `MaskPolicy`, `MaskRule`, `MaskStrategy`, `MaskStrategyOptions` | Policy, rule, built-in name union and built-in options |
| `MaskContext`, `MaskCondition` | Flat scalar map from trusted application code and declarative predicates |
| `MaskerOptions`, `ApplyOptions`, `OperationOptions`, `Limits`, `CustomStrategy` | Compile-time, call-time, combined and extension options |
| `Masker`, `CompiledPolicy`, `MaskResult`, `MaskReport` | Compiled operations and report envelope types |
| `MaskErrorCode`, `PolicyValidation` | Stable failure-code union and discriminated validation result |

```ts
import { createMasker } from 'data-mask-policy';
import type { JsonValue, MaskPolicy } from 'data-mask-policy';

const policy: MaskPolicy = { schemaVersion: 1, rules: [{ id: 'token', path: 'token', strategy: 'remove' }] };
const result: JsonValue = createMasker(policy).apply({ id: 7, token: 'synthetic' });
console.log(result); // { id: 7 }
```
