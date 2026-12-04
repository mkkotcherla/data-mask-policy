# Competitive analysis

Registry metadata and publisher documentation reviewed on 4 December 2026. npm sizes below are registry-reported unpacked sizes. Dependency counts are direct runtime declarations. The Presidio row describes the analyzer wheel and published components. These figures compare packaging, not equivalent capabilities or workloads.

| Project | Observed release, license and package | Documented capabilities and scope |
| --- | --- | --- |
| fast-redact | 3.5.0 · MIT · 0 deps · 92,665 B | Compiles path-based redaction, supports nested properties and wildcards, and can remove fields. Normal operation mutates earlier values during serialization and can restore them. Its maintainers document their benchmark and path-trust assumptions. [Project](https://github.com/davidmarkclements/fast-redact) |
| @pinojs/redact | 0.4.0 · MIT · 0 deps · 97,351 B | Nested paths, wildcards, static or callable censor, removal, and selective immutable copies. The documentation includes redaction compatibility and its own benchmarks. [Project](https://github.com/pinojs/redact) |
| Pino | 10.4.0 · MIT · 11 deps · 705,711 B | A logger with path-based redaction, censor and removal options. Logger-centric documentation covers syntax and serialization behavior. [Redaction documentation](https://github.com/pinojs/pino/blob/main/docs/redaction.md) |
| redact-pii | 3.4.0 · MIT · 2 deps · 462,071 B | Text detection and redaction, with configurable matching options and sync/async interfaces. It addresses a different data model from structured path policies. [Project](https://github.com/solvvy/redact-pii) |
| maskdata | 1.3.6 · MIT · 1 dep · 239,527 B | Broad scalar and JSON masking, including configurable masking and field selection. Several strategy families overlap directly. [Project](https://github.com/Sumukha1496/maskdata) |
| json-mask | 2.0.0 · MIT · 0 deps · 27,155 B | Field selection and compiled selectors for structured objects, including nested data. Projection is a core overlap. [Project](https://github.com/nemtsov/json-mask) |
| Presidio | Analyzer 2.2.366 · MIT · 295,229 B wheel · 11 default direct dependency names | Python components for analyzer, anonymizer, structured processing and image redaction. Extensible recognizers and operators support broader detection and transformations. [Project](https://github.com/data-privacy-stack/presidio) · [Analyzer metadata](https://pypi.org/project/presidio-analyzer/) |
| Google Sensitive Data Protection | Managed service · client distributions vary | Cloud inspection and field-level or detected-data transformation, including templates and de-identification operators. Documentation describes examples and APIs. [Product docs](https://cloud.google.com/sensitive-data-protection/docs/deidentify-sensitive-data) |

| Dimension | Observed overlap and decisions |
| --- | --- |
| Strategies and extension | Redaction, configurable censoring and mask strategies are established. The engines use an explicitly registered synchronous callback and shared JSON-only policy definitions. |
| Paths and projection | Nested fields and wildcards appear in redaction tools. json-mask provides selector-based projection. This project combines explicit terminal allowlists with masks against the original input indexes. |
| Policies and conditions | In the reviewed JavaScript project documents, a shared schema across native npm and PyPI packages with explicit application-context comparisons, static rule conflicts, and normalized reports was not documented. Cloud templates and Presidio transformations cover different policy and deployment surfaces. |
| Compilation, validation and immutability | Existing projects compile paths or selectors and offer different cloning and mutation models. This project validates a schema version, rejects conflicts, snapshots configuration and returns independent output. A full JSON validation and detachment pass has measurable cost. |
| Distribution and offline behavior | The npm tools run in the Node application. Presidio can run locally depending on recognizers and models. Google's service requires an external deployment boundary. Package documentation and release metadata differ in how they expose types and module entry points. The local acceptance checks here run installed ESM, CommonJS, TypeScript declarations and Python typing. |
| Integrations and AI | Pino has first-party logging integration. Presidio and Google provide identification workflows that extend beyond structured masking. Here examples apply reviewed policies at local framework and structured LLM boundaries. |
| Performance and documentation | Maintainer benchmarks exercise project-specific operations. This release records its own compilation, projection, diagnostic and size measurements. No cross-project comparative benchmark was run. |

The main design opportunity is to share a versioned policy and its behavioral tests across JavaScript and Python services. Use the same fixture for trusted context, strict projection, precedence and failure semantics. Release dates and documentation establish that the compared tools overlap in capability. They do not establish market demand or competitor performance.
