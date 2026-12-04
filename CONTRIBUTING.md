# Contributing

Use Node.js 22, 24 or 26 and Python 3.10–3.14. Install JavaScript development dependencies with `npm ci`. Use a separate Python environment for Ruff, mypy, coverage, build, twine and jsonschema.

```sh
npm run lint
npm run typecheck
npm test
npm run test:coverage
PYTHONPATH=python python -m unittest discover -s tests
PYTHONPATH=python python scripts/compare-conformance.py
python scripts/verify-schema.py
python scripts/verify-docs.py
ruff check python tests examples/py benchmarks
mypy python
```

Add schema changes to the shared specification and cover them with a synthetic cross-language fixture. Keep runtime code offline and preserve stable error codes. Prefer assertions for actual observable behavior and separate language-specific type and object handling tests. See the [integration guide](docs/integrations.md) for optional framework setup and [release instructions](docs/release.md) for packaging verification.

Use respectful, technical discussion, protect privacy, and keep reproductions synthetic. See the [Code of Conduct](CODE_OF_CONDUCT.md) and [security reporting guidance](SECURITY.md).
