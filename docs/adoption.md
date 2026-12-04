# Adoption guide

1. Inventory the structured fields received or emitted by your API, logging, data and AI boundaries. Record each destination and the identifiers it needs.
2. Select an owner and version policies with the service that owns the disclosure. Keep strict allowlists for changing payload schemas and use a separate policy for each sanctioned view.
3. Review transformations, conditions, allowlists, override priorities and failure behavior. Persist synthetic fixtures and check the downstream output schema.
4. Normalize data at the boundary and compile a policy snapshot before serving requests. Authenticated context comes from the application. Capture safe counters only where they answer an operational question.
5. Test input schema expansion, missing fields, elevated and ordinary roles, and the error path. Review callbacks for side effects and memory handling.
6. Ship policy updates with code review, change control and a tested rollback to an earlier reviewed policy revision. Run the same fixture set in any service that shares the policy.

A monolith can compile a separate policy for its API and logging paths. A gateway can apply its own response contract after upstream authorization. Microservices and multi-tenant SaaS can version a shared JSON policy and supply verified request context at each deployment. Event consumers can project their outbound records independently. AI agents can sanitize both structured tool arguments and returned records before reuse.

The runtime packages have no telemetry, registration, fingerprints or usage reporting. Maintainers can inspect aggregate npm and PyPI downloads, GitHub public dependents, public repository references, stars, forks, issues, discussions and technical articles. Download tallies can include builds, automation, mirrors and reinstallations. They cannot establish unique people, organizations or actual production use.

## Voluntary disclosure

Share only information approved for publication. Include organization or project name, public link if available, ecosystem, broad integration purpose, version range, any public case study link and consent for attribution. Publishing or using the packages requires no adoption submission.
