# DMP-01 release verification

**DMP-01 — JavaScript and Python v0.1.0 verified.**

Verified on 4 December 2026. The local project is `data-mask-policy` v0.1.0 under MIT. Both distributable runtimes have zero runtime dependencies and use the same schema-1 policies. The project was initialized independently in the supplied workspace. Implementation, fixtures, build files and development changes were confined to the new standalone project. The Enterprise Application SDK and `data-mask-lite` were outside the workspace changes.

## Name verification

| Check | Command | Result |
| --- | --- | --- |
| npm exact name | `curl -sSL -w '\nHTTP %{http_code}\n' https://registry.npmjs.org/data-mask-policy` | PASS · Official registry returned HTTP 404 and a “Not found” JSON payload. |
| PyPI exact name | `curl -sSL -w '\nHTTP %{http_code}\n' https://pypi.org/pypi/data-mask-policy/json` | PASS · Official registry returned HTTP 404 and a “Not Found” JSON payload. |
| Public repository names | `curl -fsSL 'https://api.github.com/search/repositories?q=data-mask-policy+in:name'` | PASS · Filtered 20 results by exact case-insensitive repository name and found zero. Nearby results included `data-masking-policy-service` and `gravitee-policy-json-data-masking`. |

The npm queries for the illustrative alternative names in the original checkpoint returned no current package metadata. The reviewed package names and features closest to this project are documented in the [competitive analysis](competitive-analysis.md). The observed distinction is a common declarative contract for native offline TypeScript and Python services that combines context conditions, masking and explicit projection. The registry results are observations at verification time. Recheck name availability and account access immediately before publication.

## Implementation and scope

| Area | Evidence | Status |
| --- | --- | --- |
| Native engines | `src/core.cts` and `src/index.ts` provide named ESM exports and synchronous CommonJS from one TypeScript implementation. `python/data_mask_policy/__init__.py` implements the Python API independently. | PASS |
| Public functions | Compile, create, validate, explain and one-shot application, reusable plain or reported runs, eight scalar mask helpers and full redaction. Public types and typed errors are described in the native API references. | PASS |
| Strategy inventory | Redact, remove, replace, partial, prefix, suffix, full, email, phone, card, name, identifier, account, IP, six regional presets and trusted synchronous callback registration. | PASS |
| Policy behavior | Validated snapshots, escaped paths, nested array indexes and wildcards, application context, priority conflicts, required matches, strict projection, explicit terminals and stable array removal. | PASS |
| Safe processing | Descriptor-only Node reads, exact Python JSON types, prohibited keys, cycle and resource limits, fail-closed typed errors, sanitized callback failures and reports containing counts and configured IDs. | PASS |
| Shared contract | Draft 2020-12 policy schema, common semantics, 82 shared conformance fixtures and 20 industry cases. 85 structurally valid fixture policies passed schema validation. | PASS |
| Documentation | README, two API references, strategy and policy references, application security docs, threat model, adoption guide, framework and industry examples, performance report and release instructions. Fourteen JavaScript/Python README, API and industry code blocks executed and matched their documented outputs. | PASS |
| Project independence | Local project includes separate package manifests and lockfiles, its own code, synthetic fixtures and packaging scripts. There are no private imports, hosted runtime dependencies or project integrations with enterprise code. | PASS |

## Automated checks and compatibility

| Environment or check | Result |
| --- | --- |
| Node.js 22.23.5, 24.23.0 and 26.14.0 | 108 tests passed on each version, including 102 shared conformance and industry cases and six native checks. |
| CPython 3.10.20, 3.11.15, 3.12.8, 3.13.13 and 3.14.4 | Six unittest groups passed on each version, exercising the same 102 shared cases and Python-specific scalar, snapshot, callback, type and randomized behavior. |
| Direct parity | Normalized output, report fields and stable error metadata agreed across all 102 shared cases. |
| JavaScript static checks and coverage | ESLint and TypeScript 5.9.3 passed. V8 coverage reported 98.50% lines, 92.92% branches and 100% functions on the emitted core. |
| Python static checks and coverage | Ruff and strict mypy passed. Coverage.py reported 96.63% statements, 91.42% branches, and 95.11% combined. |
| Local framework integration | 10 JavaScript checks and 13 Python checks passed, in addition to installed-package checks for ESM, CommonJS and TypeScript. Next.js verification covered the route handler and real NextResponse API. PySpark used Java 17.0.17 in local mode. |
| Industry examples | All 20 examples produced their expected outputs in both engines. Each exercises removal of a newly introduced unapproved field. |

Untaken coverage includes malformed option combinations, additional invalid root and path shapes, and defensive error propagation branches.

## Packaging and integrity

| Artifact | Packed bytes | Unpacked file bytes | Files | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| data-mask-policy-0.1.0.tgz | 17,719 | 69,416 | 10 | 5d2b8b7962170baf61876b3cedbb83581e39401767072055ff82f9e69b6c8f8a |
| data_mask_policy-0.1.0-py3-none-any.whl | 13,931 | 44,949 | 7 | 558f304f4cb3530620e781acdb9eb981970245846ab8c03124c1149d76ac8dc7 |
| data_mask_policy-0.1.0.tar.gz | 22,482 | 88,079 | 15 | dcc327dd697dc987e4746f2b9ffd7f103f91243ac2550820454c5bb747666fe7 |

The npm tarball passed both pack commands and npm publish dry run under npm 10.9.3. It installed into an isolated consumer and passed ESM, synchronous CommonJS, both TypeScript declaration modes and the schema export. The wheel and source distribution passed strict Twine checks and installed into separate Python 3.12.8 environments. Archive allowlists, version and MIT metadata, and the wheel RECORD hashes were verified. The package metadata declares zero runtime dependencies in each ecosystem. Artifacts are in the local `artifacts/` directory.

## Benchmarks

Node 22.23.5 recorded warmed p50 latencies of 31.5 µs for the one-record compiled fixture and 158.7 ms for 10,000 records. CPython 3.12.8 recorded 92.0 µs and 517.1 ms for those fixtures. These are measurements on one system, with separate runtime processes. The [performance report](performance.md) includes individual strategy throughput, first invocation times, compilation, context, projection, report costs, limit rejection, percentiles and memory observations.

## Security and residual issues

Core regression tests verified prototype and accessor handling, unsupported data, unsafe keys, numeric and string boundaries, cycles, bounded traversal, callback errors and validated output. npm reported zero advisories for the core tree including its JavaScript development dependencies. The Python advisory scan reported zero advisories across the checked Python environments, with 57 build-tool and 157 optional-example packages inspected. A credential-pattern scan across the authored source found no matching keys or tokens. Archive allowlists excluded tests, local environments, dependency caches and machine-local configuration. The [threat model](security/threat-model.md) defines limits around hostile code, caller logging and upstream decoding.

The optional JavaScript example dependency tree reported one moderate and five high audit entries rooted in Next.js/PostCSS and Prisma configuration dependencies. The registry recommended major changes to those example dependencies. The examples use synthetic local data and these dependencies are outside both core distributions. The example pins were used only to verify the documented local APIs. [PostCSS advisory](https://github.com/advisories/GHSA-fxqj-rqcc-2cmp) · [deepmerge-ts advisory](https://github.com/advisories/GHSA-ggr8-5vv4-36mx) · [Effect advisory](https://github.com/advisories/GHSA-7589-6fvf-x4pw)

Framework tests used loopback or in-memory services and mock provider clients. Live cloud, live PostgreSQL and live MongoDB service behavior are outside the verification. Optional Jupyter and PySpark dependencies emitted local transport or socket lifecycle warnings with synthetic data. Partial values may still be identifying. The engines process JSON in memory and callbacks run with application privileges.

## Release distribution

Kotcherla Murali Krishna approved public release of v0.1.0 on 4 December 2026. The distribution artifacts include the final author and repository metadata and the expanded package README. The [GitHub release](https://github.com/mkkotcherla/data-mask-policy/releases/tag/v0.1.0) provides the installers and SHA-256 checksums. The registries expose their own availability. [npm](https://www.npmjs.com/package/data-mask-policy) · [PyPI](https://pypi.org/project/data-mask-policy/)

See the [publication instructions](release.md) for commands used to verify the distributions and publish them from an authorized account.
