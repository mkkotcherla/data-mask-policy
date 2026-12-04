# data-mask-policy

**PII masking and JSON redaction for Node.js, JavaScript, TypeScript, and Python.** Use one JSON policy across services to protect sensitive fields in API responses, structured logs, data exports, and AI payloads. Both implementations run locally with zero runtime dependencies.

[Install](#install) · [Industry use cases](#industry-use-cases) · [Documentation links](#documentation-links)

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

## Industry use cases

Each use case has a runnable policy, a synthetic input record, and an expected output verified in Node.js and Python.

### Banking and financial services

Keep the transaction reference on a support receipt and display the card number as `***1234`.

### Insurance

Share the claim reference with an external review queue and replace the beneficiary name with `[REDACTED]`.

### Healthcare

Send appointment status to reporting, redact the patient ID, and exclude unapproved clinical notes and contact fields.

### E-commerce

Return the order ID in a support summary and mask the customer email as `d***@example.test`.

### Retail

Show points activity on a loyalty kiosk and expose only the last four characters of the loyalty ID.

### Human resources

Keep job family in an employee view and redact salary when the authenticated role falls outside authorized HR.

### Recruitment

Share a candidate's pipeline stage with the hiring panel and remove the candidate's phone number.

### Education

Send enrollment status to the program coordinator with a partial student reference.

### Travel

Keep the booking reference for support and show only a short suffix of the passport number.

### Hospitality

Send room readiness to housekeeping and omit the guest email from that view.

### Government and public services

Show application stage to the service desk and redact citizen identifiers.

### Telecommunications

Show line activation status with a partially masked subscriber reference.

### Manufacturing

Share production status with a vendor and replace the contract price with `withheld`.

### Logistics

Send the shipment status to a warehouse display and omit the delivery address.

### Legal services

Share matter status with billing and redact the client name.

### Real estate

Export listing workflow status for reporting and remove the owner's contact field.

### SaaS

Send the incident ID to support and remove the access token from tenant diagnostic records.

### Cybersecurity

Keep the authentication event name and redact the authorization header before writing the structured log.

### Data analytics

Keep the event type and fully mask the source IP address before exporting a row.

### AI agents

Keep the tool action and remove the customer email before sending the tool result into a model request.

## JavaScript and TypeScript API

Import `createMasker` from `data-mask-policy` in Node.js. TypeScript declarations cover the policy, input, outputs, and typed errors. Use `maskObject(data, policy)` for a one-off call, or reuse `createMasker(policy).apply(data)` in a request handler. CommonJS consumers can use `require('data-mask-policy')`. Use `applyWithReport` when you need the masked value and aggregate diagnostics.

## Python API

Import `create_masker` from `data_mask_policy`. Use `mask_object(data, policy)` for a one-off call, or reuse `create_masker(policy).apply(data, context=...)` in a service or export job. `apply_with_report` returns the sanitized value and aggregate diagnostics. The package ships Python type information.

## Policy reference

A policy declares `schemaVersion: 1` and a list of rules. Each rule names a path, such as `orders[*].email`, and a strategy. Preserve mode carries unmatched fields through. Set `defaultAction: "remove"` and use `allowPaths` to keep only explicitly approved output fields. Use required rules to fail when a field must be present.

### Context-aware masking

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

Comparisons fail closed if a required context attribute is missing. Python passes the same context with `apply(record, context=...)`.

## JSON Schema

Use the Draft 2020-12 schema in an editor or CI check to catch malformed policy documents. The runtime adds validation for rule overlap, path restrictions, registered strategies, and configured limits.

## Shared semantics

A policy uses the same field-path grammar, conditions, strategy options, and precedence in both runtimes. Array indexes refer to the original input. Active rules that match the same target require distinct priorities, and the highest priority wins. Required matches, strict projection, and missing trusted context follow the same rules in JavaScript and Python.

## Masking strategies

Use `redact` to replace a value with a redaction marker, `remove` to drop a field, and `replace` to substitute a constant. Full, partial, prefix, and suffix masking control how much of a value stays visible. Email, phone, card, name, identifier, account, IP, and regional presets provide field-specific defaults.

### Trusted custom strategies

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

## Framework integrations

Compile the policy during startup and apply it just before sending an API response, logging an event, exporting a row, or submitting structured data to a model. The runnable examples cover Express, Fastify, NestJS, Next.js, GraphQL, and Pino on Node.js, plus FastAPI, Django, Flask, Pandas, and PySpark in Python. Use application-verified context for role-based rules.

### Apply a policy at an HTTP response boundary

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

## Performance measurements

The benchmark report records median and tail latency for single values, compiled policy reuse, strict projection, diagnostic reports, and batches. The compiled one-record benchmark measured a median of 31.5 µs on Node.js and 92.0 µs on CPython in the documented test environment. Use the benchmark scripts to measure your own payload shapes and policy sizes.

## Troubleshooting

For `INVALID_CONTEXT`, check that the application supplies the expected trusted attributes. For `MISSING_REQUIRED_FIELD`, check the path against a synthetic copy of the expected record shape. If strict projection removes a field you expected, review the allowlist and matched-rule report. Return a controlled error when masking fails.

## Architecture

The TypeScript and Python engines compile the same JSON policy format into reusable maskers. They resolve paths and trusted conditions, apply the configured transformations, and return a separate sanitized value. The shared fixtures compare output and error codes across the two engines.

## Adoption guide

Start with one outbound flow, such as support responses or structured logs. Inventory its fields, define the output allowlist, and add synthetic fixtures for ordinary and elevated roles, missing fields, and newly added fields. Store the policy with the service and reuse the fixture suite wherever the policy runs.

## Security boundaries

Apply masking before a payload reaches a logger, serializer, export, or external provider. Keep authorization in the host application and pass verified context to policy rules. Review custom strategies as application code and keep identifying data out of rule IDs and diagnostics. Partially masked values can still identify people.

## Contributing

Use synthetic records in bug reports and tests. For policy behavior changes, add or update shared fixtures and run the documentation and conformance checks for both runtimes before opening a pull request.

## Code of Conduct

Treat contributors respectfully, give constructive technical feedback, and protect people's privacy. Raise conduct concerns privately with a maintainer and keep personal details out of public issues.

## Security reporting

Report vulnerabilities through GitHub's private vulnerability reporting form. Include the affected version, runtime, expected behavior, and a minimal synthetic reproduction. Keep credentials and customer data out of the report.

## MIT license

The MIT license permits use, modification, and redistribution, including in commercial software. Preserve the copyright and permission notice when distributing the software.

## Author

Kotcherla Murali Krishna · [mkkotcherla](https://github.com/mkkotcherla)

## Documentation links

- [JavaScript and TypeScript API](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/api-javascript.md)
- [Python API](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/api-python.md)
- [Policy reference](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/policy-reference.md)
- [JSON Schema](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/specification/policy-schema.json)
- [Shared semantics](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/specification/semantics.md)
- [Masking strategies](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/masking-strategies.md)
- [Industry use cases](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/industry-use-cases.md)
- [Framework integrations](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/integrations.md)
- [Performance measurements](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/performance.md)
- [Troubleshooting](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/troubleshooting.md)
- [Architecture](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/architecture.md)
- [Adoption guide](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/adoption.md)
- [Security boundaries](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/docs/security.md)
- [Contributing](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/CONTRIBUTING.md)
- [Code of Conduct](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/CODE_OF_CONDUCT.md)
- [Security reporting](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/SECURITY.md)
- [MIT license](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/LICENSE)
- [Shared industry fixtures](https://github.com/mkkotcherla/data-mask-policy/blob/v0.1.0/examples/industry.json)
