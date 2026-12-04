# Threat model

The protected assets are raw field values, credentials, application context and the integrity of sanitized output. Expected callers supply structured data, reviewed configuration, trusted application context and optional trusted callbacks. Payloads from requests, connectors and files may contain arbitrary JSON values.

| Threat | Control | Residual exposure |
| --- | --- | --- |
| Prototype modification or inherited lookup | Both runtimes reject three reserved key names. Node walks own enumerable data descriptors and rejects proxies and unexpected prototypes. | JavaScript process intrinsics and loaded code remain within the application's trust boundary. |
| Getters, setters, serialization hooks and unsupported Python objects | Validate exact supported representations before reading values. Never JSON-stringify the original object for cloning. | Normalize framework objects explicitly at the boundary. |
| Recursive or oversized payloads, schema and expansions | Depth, node, path, array, text, policy, condition and wildcard limits. Cycles are detected on the ancestor stack. | Parsing occurs upstream. JavaScript may allocate an own-key list before entries can be rejected. Synchronous calls execute on the caller's thread. |
| Unexpected values or callback failures | Typed sanitized errors. Validate callback results and the final output before returning. | Callbacks execute as trusted application code and can observe their detached copies or perform arbitrary side effects. |
| Misconfigured policies and schema drift | Strict projection defaults to an empty allowlist, active required matches and deterministic conflict rejection. | Preserve mode carries unconfigured fields. Partial hints can identify people. |
| Spoofed authorization context | Flat application-supplied context, strict scalar semantics, and failure on missing comparison attributes. | The integrating application owns identity and access enforcement. |
| Data leakage from logging or error recovery | Stable error codes and aggregate reports. Code does not emit reports or log raw values. | Caller logs, local-variable traceback collection, callback closures, and fallback paths need review. |
| Changed array indexes | Match original input indexes and compact only during rendering. | Consumers that depend on slot identity should use stable, separately permitted record IDs. |

The adversary controls payload fields and can supply malformed policy JSON where the application accepts it. Broader in-process code execution, authorization of users, initial JSON decoding, data at rest, encryption and erasure remain outside the policy engine's enforcement boundary.
