# Troubleshooting

| Symptom | What to check |
| --- | --- |
| `INVALID_PATH` | Check bracket selectors, escapes and forbidden property names. |
| `POLICY_CONFLICT` | Use returned rule indices to find same-priority intersections or an ancestor overlap. Assign distinct priorities only when an override is deliberate. |
| `INVALID_CONTEXT` | Supply trusted scalar context. Check every comparison operand in logical groups. |
| `MISSING_REQUIRED_FIELD` | Inspect a synthetic record and confirm the path matches under its expected shape. Required wildcard rules need at least one match. |
| `UNSUPPORTED_INPUT` | Convert framework objects and decimal or date types to explicit JSON scalars and records. Find accessors, sparse arrays, unsupported keys or unsafe numbers locally. |
| `INVALID_STRATEGY_RESULT` | Ensure a callback returns supported JSON. Strict projection requires a scalar transformation. |
| `CUSTOM_STRATEGY_FAILED` | Reproduce in a local callback test using synthetic values. The original exception can include sensitive data and is discarded by the engine. |
| A resource-limit error | Inspect supported shape and operation counts on synthetic samples. Reduce repeated wildcard scans or process bounded batches at the application boundary. |
| Output is unexpectedly sparse | Use the optional report to compare matched rules with selected operations, then review allowed terminal paths. |
| A sensitive attribute appears unmasked | Verify preserve versus strict mode, eligibility, original array indices, and signed-off priorities. Treat an unexpected disclosure as an application incident. |

For a failed request or export, return an independently constructed error response or abort the export. Keep source records out of the fallback path and disable logging of exception locals around sensitive workloads.
