# Shared semantics for policy schema 1

## Data domain

A value is null, a boolean, text, a finite IEEE 754 binary64 number, a dense array, or a string-keyed record. Integral numeric values must be in the inclusive safe-integer range ±9,007,199,254,740,991. Signed zero becomes zero, and integral Python floats normalize to integers. Use strings for exact decimals, large identifiers and leading zeros. JSON parsing can round decimals before the mask engine sees them. Both runtimes use Unicode scalar values without normalization. Mask lengths and visibility count code points, including combining marks individually. Lone surrogates are unsupported.

Python accepts exact built-in `dict`, `list`, `str`, `int`, `float`, `bool` and `None`. JavaScript accepts own enumerable data properties of ordinary current-realm objects, null-prototype records and current-realm dense arrays. Maps, accessors, proxies, symbols, non-enumerable members and array extras are rejected. JavaScript `undefined` is outside the data contract. The JavaScript scalar helper recognizes its omission as invalid input and uses the documented fallback. Repeated references to an acyclic object produce independent copies. Object property order is semantically irrelevant.

## Policy and paths

A schema-1 policy has `rules` and optional `id`, `version`, `defaultAction` and `allowPaths`. Metadata identifiers are ASCII strings of 1–96 characters, beginning with a letter or digit and otherwise using letters, digits, underscores, dots and dashes. A version is application metadata. `schemaVersion` selects the policy interpretation. Each rule has a unique ID, path, strategy and optional description, options, priority, required flag and condition.

A path starts with a property or array selector. Append a property with `.` and an array selector with brackets. A selector is a canonical zero-based integer or `*` for every array element. A property is a nonempty sequence of literal characters except unescaped dot, brackets or backslash. Escape those four characters with a single backslash at the path level. In JSON that backslash must itself be escaped. Empty object keys can exist in preserve-mode input. The path grammar cannot address them. The names `__proto__`, `prototype` and `constructor` are rejected in records and path segments.

All paths resolve on validated input before replacements or removals. A missing step or a step with the wrong container type produces zero matches for that branch. Null at a terminal step is present. An active required rule with zero matches raises `MISSING_REQUIRED_FIELD`. A wildcard required rule needs at least one match across all expansions. Array removals compact the output while rules continue to use original indexes.

## Context and precedence

Conditions use flat context attributes and typed scalar equality. Use `equals`, `notEquals`, `in`, `notIn`, `exists`, or nonempty `all` and `any` groups. A comparison for an absent attribute fails with `INVALID_CONTEXT`. The engine evaluates every group child, including when the group result would already be known. `exists` checks presence and evaluates to true for null. Resolve and authenticate the request's application context before invoking masking.

Priority defaults to zero. The highest explicit priority wins for the same concrete field, including an exact index competing with a wildcard. A false condition removes that rule from selection and allows another matching rule to win. Equal-priority overlaps are rejected at compile time even when conditions appear mutually exclusive. Parent and child masking-rule overlaps are rejected across all priorities. The engine assigns no implicit ordering by strategy restrictiveness or by path specificity. Raising a rule's priority is an explicit override with the potential to expose more data.

## Preserve and strict projection

The default `preserve` policy carries all unmodified fields through. Set `defaultAction` to `remove` to project only terminals named in `allowPaths`, keeping the containers needed to reach them. Allowlisting a container permits its structure and empty output. Its descendants still need their own allowlist entries. Empty implicit ancestors disappear. A root container keeps its JSON type even when empty. A strict scalar root becomes null.

A rule can match without being selected when the field is outside the allowlist. Strict projection accepts scalar transformations on explicitly allowed terminals. Any array or record returned by such a transformation raises `INVALID_STRATEGY_RESULT`. A rule that targets an ancestor of an allowed path is rejected at compile time so an ancestor policy cannot silently leave an allowed child unchanged. An allowlist can combine indexed and wildcard selectors. Projection does not implicitly authorize fields through rule matches.

## Strategies and errors

See the [strategy reference](../docs/masking-strategies.md) for the full table, options and fallback behavior. Functions registered outside JSON receive detached JSON values and options. They must be synchronous and return supported JSON values. Their code executes with ordinary application privileges. The engine snapshots configuration and registered function references when compiling, but captured state belongs to the callback.

Exceptions are atomic at the API boundary. The engine returns a complete result or raises a typed error with the stable code as its message. Optional rule indices are zero based. Validation reports the first failure. Configuration processing can also return resource-limit and unsupported data errors while copying policy inputs.

| Code | Meaning |
| --- | --- |
| `INVALID_POLICY`, `INVALID_RULE` | Unsupported or malformed configuration, unknown keys, or duplicate rule IDs |
| `UNSUPPORTED_SCHEMA_VERSION` | Schema version other than 1 |
| `INVALID_PATH`, `POLICY_CONFLICT` | Malformed or forbidden path, or overlapping configuration |
| `UNKNOWN_STRATEGY`, `INVALID_STRATEGY_OPTIONS` | Strategy unavailable or options invalid |
| `INVALID_CONTEXT`, `MISSING_REQUIRED_FIELD` | Invalid condition or context, or active required rule with zero matches |
| `INVALID_VALUE` | Scalar strategy was configured to reject the supplied value |
| `UNSUPPORTED_INPUT`, `CIRCULAR_REFERENCE` | Unsupported JSON representation or a cyclic container |
| `CUSTOM_STRATEGY_FAILED`, `INVALID_STRATEGY_RESULT` | Callback raised, returned unsupported data or broke the strict result contract |
| `DEPTH_LIMIT_EXCEEDED`, `NODE_LIMIT_EXCEEDED`, `ARRAY_LIMIT_EXCEEDED` | Traversal budget exceeded |
| `STRING_LIMIT_EXCEEDED`, `TEXT_LIMIT_EXCEEDED` | Individual or aggregate code-point budget exceeded |
| `WILDCARD_LIMIT_EXCEEDED`, `WORK_LIMIT_EXCEEDED` | Array wildcard expansion or path visit budget exceeded |
| `POLICY_LIMIT_EXCEEDED` | Rule, allowlist or condition-depth limit exceeded |

## Limits and reports

Defaults are 512 rules and 512 allowlist entries, 1,024 code points per path, 32 segments, 8 condition levels, 64 JSON depth, 250,000 visited JSON values per phase, 50,000 items per array, 65,536 code points per key or string, 100,000 wildcard expansions, 1,000,000 path visits, and 4,000,000 aggregate code points per copy budget. The root is at depth zero. Policy, call-context, input and final output have separate copy budgets. Transformed values, detached callback inputs and detached callback options share a transformation copy budget. Every wildcard expansion counts in each path lookup even where later segments do not match. Maximum overrides are four times the defaults, with smaller ceilings of 1,024 rules or allowlist entries, 128 JSON levels and 64 path segments.

The optional report counts active matched and unmatched rules and skipped conditions. Each rule lists its configured ID, strategy, total input matches and selected output operations. `maskedFields` counts selected transformations other than field removal, including replacement. `removedFields` counts selected explicit removals. `projectedFields` counts omitted slots visited during rendering, including empty structural ancestors, with an omitted subtree counted at the removed slot when descendants were never visited. Simulation runs the same path using synthetic data and returns only the report. Reports contain configured identifiers and aggregate counts. The engine omits input values, matched paths and context attributes from reports. Use synthetic fixtures to assess policy coverage.
