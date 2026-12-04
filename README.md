# data-mask-policy

**PII masking and JSON redaction for Node.js, JavaScript, TypeScript, and Python.** Use one JSON policy across services to protect sensitive fields in API responses, structured logs, data exports, and AI payloads. Both implementations run locally with zero runtime dependencies.

## Industry use cases

| Industry | Where to use it | What the policy can do |
| --- | --- | --- |
| Banking and financial services | Transaction receipts and support responses | Show a payment card as `***1234`, keep the transaction reference, and drop internal account details. |
| Insurance | Claim summaries shared with review teams | Keep the claim reference and redact beneficiary names before sharing. |
| Healthcare | Appointment-status feeds and internal reports | Keep the appointment status, redact the patient ID, and omit unapproved contact or clinical fields. |
| E-commerce and retail | Order support and loyalty activity | Mask customer email as `d***@example.test` in an order summary or reveal only the last four characters of a loyalty ID. |
| Human resources and recruitment | Employee directories and hiring pipelines | Redact salary for roles outside authorized HR and remove candidate phone numbers from pipeline views. |
| Education | Enrollment reporting and program coordination | Keep enrollment status and show a partial student reference. |
| Travel and hospitality | Booking support and housekeeping dashboards | Show a partial passport reference for approved booking support and remove guest contact details from room-status feeds. |
| Government and public services | Service-desk application views | Show the application stage while redacting citizen identifiers. |
| Telecommunications | Activation and account support | Share an activation status with a partially masked subscriber reference. |
| Manufacturing and logistics | Vendor updates and warehouse displays | Replace contract prices with `withheld` and remove delivery addresses where only shipment status is needed. |
| Legal services and real estate | Billing feeds and listing workflow reports | Redact client names and remove owner contact details before exporting records. |
| SaaS and cybersecurity | Tenant support APIs and authentication logs | Remove access tokens and redact authorization headers before serialization. |
| Data analytics and AI agents | Event exports, tool inputs, and tool results | Fully mask IP addresses in event rows and drop customer emails or other unapproved fields before sending structured data to a model. |

The 20 runnable industry examples include synthetic input, a shared JSON policy, and the expected output in Node.js and Python. [Browse industry examples](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/industry-use-cases.md) · [View the shared JSON fixtures](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/examples/industry.json)

## Install

Install with your package manager.

```sh
npm install data-mask-policy
python -m pip install data-mask-policy
```

The JavaScript package supports Node.js 22, 24, and 26 with ESM, CommonJS, and TypeScript declarations. The Python package supports CPython 3.10–3.14. Versioned distributions and checksums are also available on the [GitHub release](https://github.com/mkkotcherla/data-mask-policy/releases/tag/v0.1.0).

## Quick start

```js
import { createMasker, maskEmail } from 'data-mask-policy';

console.log(maskEmail('demo@example.test')); // d***@example.test
const masker = createMasker({
  schemaVersion: 1,
  defaultAction: 'remove',
  allowPaths: ['orders[*].id', 'orders[*].email'],
  rules: [{ id: 'contact', path: 'orders[*].email', strategy: 'email' }],
});
console.log(masker.apply({ orders: [{ id: 7, email: 'demo@example.test', internal: 'synthetic' }] }));
// { orders: [{ id: 7, email: 'd***@example.test' }] }
```

```python
from data_mask_policy import create_masker, mask_email

print(mask_email("demo@example.test"))  # d***@example.test
masker = create_masker({
    "schemaVersion": 1,
    "defaultAction": "remove",
    "allowPaths": ["orders[*].id", "orders[*].email"],
    "rules": [{"id": "contact", "path": "orders[*].email", "strategy": "email"}],
})
print(masker.apply({"orders": [{"id": 7, "email": "demo@example.test", "internal": "synthetic"}]}))
# {'orders': [{'id': 7, 'email': 'd***@example.test'}]}
```

CommonJS uses synchronous `require('data-mask-policy')`. TypeScript exports types for both module systems. Python ships a typed, pure-Python wheel.

## Context-aware masking

Use application-verified facts such as the role from an authenticated session.

```js
import { createMasker } from 'data-mask-policy';

const payroll = createMasker({
  schemaVersion: 1,
  rules: [{
    id: 'staff-salary',
    path: 'salary',
    strategy: 'redact',
    required: true,
    when: { field: 'role', operator: 'notEquals', value: 'authorized-hr' },
  }],
});
console.log(payroll.apply({ salary: 120000 }, { context: { role: 'support' } }));
// { salary: '[REDACTED]' }
```

Comparisons fail closed if a required context attribute is missing. Python passes the same context with `apply(record, context=...)`. See the [policy reference](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/policy-reference.md) for precedence, required matches, and field escaping.

## Trusted custom strategies

```python
from data_mask_policy import create_masker

def public_reference(value, options):
    if not isinstance(value, str) or len(value) <= 3:
        return "[REDACTED]"
    return options["prefix"] + "***" + value[-3:]

custom = create_masker({
    "schemaVersion": 1,
    "rules": [{"id": "reference", "path": "ref", "strategy": "public-ref", "options": {"prefix": "REF-"}}],
}, strategies={"public-ref": public_reference})
print(custom.apply({"ref": "DEMO0123"}))  # {'ref': 'REF-***123'}
```

Strategies include full and partial masking, prefix, suffix, redaction, removal, constant replacement, email, phone, card, name, identifier, account, IP and six regional presets. Dot paths, escaped properties, zero-based indexes and array wildcards address nested JSON data.

## API at a glance

| Task | JavaScript / TypeScript | Python |
| --- | --- | --- |
| Create a reusable masker | `createMasker(policy, options?)` or `compilePolicy(policy, options?)` | `create_masker(policy, **options)` or `compile_policy(policy, **options)` |
| Apply a compiled policy | `masker.apply(data, { context })` | `masker.apply(data, context=context)` |
| Return output and aggregate diagnostics | `masker.applyWithReport(data, { context })` | `masker.apply_with_report(data, context=context)` |
| Apply a policy in one call | `maskObject(data, policy, options?)` | `mask_object(data, policy, **options)` |
| Validate a policy or preview diagnostics | `validatePolicy(policy)` and `explainPolicy(policy, syntheticData)` | `validate_policy(policy)` and `explain_policy(policy, synthetic_data)` |
| Mask a single value | `maskEmail(value)`, `maskString(value, options?)`, `redact(value)`, and other scalar helpers | `mask_email(value)`, `mask_string(value, options)`, `redact(value)`, and other scalar helpers |

Context is optional unless a rule compares a context field. Reusable maskers accept trusted custom strategies and limits at compilation. Processing failures raise a `MaskError` with a stable code.

## Integrate at a data boundary

1. List the fields the destination actually needs and choose a default action. Use strict projection for a public API, outbound event, or other fixed output contract.
2. Compile the policy once at startup. Pass trusted request context only when a rule needs it.
3. Apply the policy before serializing a response, writing a log, exporting a row, or sending structured data to an AI tool.
4. If masking fails, stop the response or export. Test the expected output with synthetic records, including a record with a new field and a record with missing context.

The following Node.js example adapts a compiled masker to an HTTP response. For an Express or Fastify app, use the same boundary before your framework writes the JSON body.

```js
import { createMasker, MaskError } from 'data-mask-policy';

const outbound = createMasker({
  schemaVersion: 1,
  defaultAction: 'remove',
  allowPaths: ['id', 'email'],
  rules: [{ id: 'mask-email', path: 'email', strategy: 'email', required: true }],
});

function serializeCustomer(record) {
  try {
    const safe = outbound.apply(record);
    return { statusCode: 200, body: JSON.stringify(safe) };
  } catch (error) {
    if (!(error instanceof MaskError)) throw error;
    return { statusCode: 500, body: '{"error":"masking_failed"}' };
  }
}

console.log(serializeCustomer({ id: 7, email: 'demo@example.test', token: 'synthetic' }));
// { statusCode: 200, body: '{"id":7,"email":"d***@example.test"}' }
```

## Common integration patterns

| Boundary | Example policy |
| --- | --- |
| Customer API | Allow expected response fields, partially mask contact information, and omit tokens and internal attributes. |
| Structured logging | Redact authorization headers, remove credentials, and pass only approved event fields to the logger. |
| Data exports | Project rows to the fields the destination needs, and mask account or record identifiers before serialization. |
| AI and tools | Mask structured tool inputs, results, or retrieval metadata before including them in a model request. |

## Documentation

- [JavaScript and TypeScript API](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/api-javascript.md) and [Python API](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/api-python.md)
- [Policy reference](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/policy-reference.md), [JSON Schema](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/specification/policy-schema.json), and [shared semantics](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/specification/semantics.md)
- [Masking strategies](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/masking-strategies.md) and [industry use cases](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/industry-use-cases.md)
- [Framework integrations](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/integrations.md), [performance measurements](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/performance.md), and [troubleshooting](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/troubleshooting.md)
- [Architecture](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/architecture.md), [adoption guide](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/adoption.md), and [security boundaries](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/security.md)
- [Contributing](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/CONTRIBUTING.md), [Code of Conduct](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/CODE_OF_CONDUCT.md), [security reporting](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/SECURITY.md), and [MIT license](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/LICENSE)

Keep secrets out of policy metadata and diagnostic destinations. Apply masking before serialization or transmission, and stop the operation if masking fails. Preserve mode carries through every unmatched field. Partial hints and associated metadata can still identify a person. The structured boundary assumes parsed JSON data and application-controlled callbacks.

## Author

Kotcherla Murali Krishna · [mkkotcherla](https://github.com/mkkotcherla)
