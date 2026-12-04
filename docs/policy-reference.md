# Policy reference

Author a JSON document with `schemaVersion: 1` and `rules`. Keep an independent policy per exposure boundary. The [JSON Schema](../specification/policy-schema.json) validates structure. The native compilers additionally check path segments, configuration bounds, registration, and conflicts.

```json
{
  "schemaVersion": 1,
  "id": "support-response",
  "version": "1.0.0",
  "defaultAction": "remove",
  "allowPaths": ["customer.id", "customer.email", "orders[*].id"],
  "rules": [
    {"id": "email", "path": "customer.email", "strategy": "email", "required": true}
  ]
}
```

For `{"customer":{"id":7,"email":"demo@example.test","newField":"internal"},"orders":[{"id":8,"token":"synthetic"}]}`, the result is `{"customer":{"id":7,"email":"d***@example.test"},"orders":[{"id":8}]}`.

| Setting | Default | Effect |
| --- | --- | --- |
| Policy `id`, `version` | omitted | Configured metadata surfaced in reports |
| Policy `defaultAction` | `"preserve"` | Preserve unmatched fields or use strict projection with `"remove"` |
| Policy `allowPaths` | empty | Explicit terminal paths available in strict projection |
| Rule `id`, `path`, `strategy` | required | Identify the rule, address a field and choose the transformation |
| Rule `description` | omitted | Configuration text for maintainers |
| Rule `options` | empty object | Built-in options or JSON input for a registered function |
| Rule `priority` | `0` | Higher explicit priority wins for a concrete field |
| Rule `required` | `false` | Active rule must match at least once |
| Rule `when` | omitted | Bounded declarative predicate over trusted context |

Paths include `profile.email`, `orders[0].id`, `orders[*].id` and root paths such as `[*].email`. To address a literal dot in a key, use `profile\.email` as a decoded path or `"profile\\.email"` as a JSON string. Brackets and a literal backslash use the same escape convention.

A rule on `orders[*].id` and a rule on `orders[0].id` need distinct priorities. If the exact-index rule has priority 5 and is active, it wins for index zero. Conditional rules with false predicates do not participate. A rule on `orders[*]` conflicts with a rule on `orders[0].id` regardless of priority. Define a single treatment for such a parent or put each permitted child in the policy.

The [shared specification](../specification/semantics.md) defines condition evaluation, strict projection, stable error codes and engine limits. To simulate a policy, run `explainPolicy` or `explain_policy` with synthetic input and application context. Use validation before loading a policy into a request path.
