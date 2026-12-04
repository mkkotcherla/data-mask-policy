# Release and publication

Repository slug and both distribution names are `data-mask-policy`. Suggested repository description is “PII masking and JSON redaction for Node.js, TypeScript, and Python. Reusable policies protect sensitive fields in API responses, logs, data exports, and AI payloads.” Core topics include `data-masking`, `pii-masking`, `json-redaction`, `nodejs`, `javascript`, `typescript`, and `python`. The public source and versioned documentation live on GitHub. Use private vulnerability reporting for security issues. See [release notes](../CHANGELOG.md).

## Local package verification

```sh
npm ci
npm run build
mkdir -p artifacts
npm pack --dry-run
npm pack --pack-destination artifacts
python -m build --outdir artifacts
python -m twine check --strict artifacts/*.whl artifacts/*.tar.gz
python scripts/check-distributions.py
scripts/verify-consumers.sh
npm publish ./artifacts/data-mask-policy-0.1.0.tgz --dry-run --access public --registry=https://registry.npmjs.org
```

The npm dry run exercises packaging and invocation. Registry account permission and version reservation need actual authorized publication. Twine check is a local metadata check.

## First registry uploads for v0.1.0

Build the registry candidates from the current README and package manifests. The GitHub v0.1.0 release lists its own downloadable artifacts and checksums.

    mkdir -p artifacts/npm artifacts/pypi
    npm pack --pack-destination artifacts/npm
    python -m build --outdir artifacts/pypi
    python -m twine check --strict artifacts/pypi/*.whl artifacts/pypi/*.tar.gz
    shasum -a 256 artifacts/npm/*.tgz artifacts/pypi/*.whl artifacts/pypi/*.tar.gz

Use these candidates for the first npm and PyPI uploads so both registry pages display the current industry field matrix and examples.

## Publish an approved release

Recheck the official endpoints immediately before publication.

```sh
curl -sS -w '\nHTTP %{http_code}\n' https://registry.npmjs.org/data-mask-policy
curl -sS -w '\nHTTP %{http_code}\n' https://pypi.org/pypi/data-mask-policy/json
npm whoami --registry=https://registry.npmjs.org
```

A registry-origin 404 means no listing was returned at that time. Check for a project name conflict or reservation error if registration fails. Treat authentication, rate-limit and transport errors as unresolved. Verify the reviewed registry candidates against their recorded SHA-256 values. For the published GitHub assets, verify SHA-256 against the release report. Follow npm's account and publishing flow using 2FA or eligible configured publishing credentials. Use an approved PyPI token stored through the supported credential flow or a configured trusted publisher. Keep credentials out of chat, shell history, and repository files. [npm public packages](https://docs.npmjs.com/creating-and-publishing-unscoped-public-packages/) · [npm publishing security](https://docs.npmjs.com/requiring-2fa-for-package-publishing-and-settings-modification/) · [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/) · [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/)

```sh
npm publish ./artifacts/npm/data-mask-policy-0.1.0.tgz --access public --registry=https://registry.npmjs.org
python -m twine upload --repository pypi \
  artifacts/pypi/data_mask_policy-0.1.0-py3-none-any.whl artifacts/pypi/data_mask_policy-0.1.0.tar.gz
```

Create the GitHub release and attach the verified archives and checksums. Verify the published files against the local release artifacts. Links to versioned documentation use the matching Git tag.
