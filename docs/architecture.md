# Architecture

The TypeScript core and Python core are independent implementations of [schema 1](../specification/semantics.md). Neither package starts a service or loads a policy from an external source. npm ships the TypeScript-compiled CommonJS core and an ESM named-export entry. Both entry points use the same error class. Python ships one standard-library package with PEP 561 typing.

```mermaid
flowchart LR
    P[Policy and trusted callbacks] --> C[Validate and compile]
    C --> S[Reusable policy snapshot]
    D[JSON data and trusted context] --> V[Validate and detach input]
    S --> R[Evaluate conditions and resolve paths]
    V --> R
    R --> T[Render masking and projection]
    T --> O[Validate the complete output]
    O --> J[Sanitized JSON]
    O --> U[Optional report]
```

Compilation checks structural fields, options, named strategy availability, condition depth and pairwise path compatibility. It parses paths once and closes over detached policy data. Pairwise overlap checks are bounded by the rule and allowlist caps. Registry mappings are copied. Callback closures can hold their own application state.

Each apply call validates its context and input and builds a plan from concrete matches. The engine resolves allowlist paths and active rules against the original indices, then renders the selected output. Prototype hazards are rejected before lookup. A separate rendering pass prevents removal from changing later matches and allows projection to omit unapproved subtrees. When options request a report, the same run records rule and field counters without attaching payloads. Final validation enforces limits on the combined output.

For N validated JSON nodes, D nesting depth, and P path visits, apply time is proportional to N plus P plus copied text and transformation work. Planning space is bounded by the input and path-work limits. Synchronous callback execution time and allocation are application-owned. See [performance](performance.md) for measurements and the [threat model](security/threat-model.md) for residual risks.
