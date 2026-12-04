#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir "$scratch/node"
cd "$scratch/node"
npm init -y >/dev/null
npm install --ignore-scripts --no-audit --no-fund "$repo/artifacts/data-mask-policy-0.1.0.tgz" >/dev/null

cat > consumer.mts <<'TS'
import assert from 'node:assert/strict';
import { createMasker, maskEmail } from 'data-mask-policy';
import type { JsonValue, MaskPolicy } from 'data-mask-policy';

const policy: MaskPolicy = {
  schemaVersion: 1,
  rules: [{ id: 'drop-secret', path: 'secret', strategy: 'remove' }],
};
const result: JsonValue = createMasker(policy).apply({ id: 7, secret: 'synthetic' });
assert.deepEqual(result, { id: 7 });
assert.equal(maskEmail('demo@example.test'), 'd***@example.test');
TS

cat > consumer.cts <<'TS'
import dmp = require('data-mask-policy');
import assert = require('node:assert/strict');

const policy: dmp.MaskPolicy = {
  schemaVersion: 1,
  rules: [{ id: 'drop-secret', path: 'secret', strategy: 'remove' }],
};
assert.deepEqual(dmp.createMasker(policy).apply({ id: 7, secret: 'synthetic' }), { id: 7 });
TS

"$repo/node_modules/.bin/tsc" --strict --module NodeNext --target ES2022 \
  --typeRoots "$repo/node_modules/@types" consumer.mts consumer.cts
node consumer.mjs
node consumer.cjs
node -e 'const assert = require("node:assert"); assert.equal(require("data-mask-policy/policy-schema.json").title, "Data Mask Policy v1")'
echo 'npm tarball: ESM, synchronous CommonJS, dual TypeScript declarations and schema export verified'

for artifact in "$repo/artifacts/data_mask_policy-0.1.0-py3-none-any.whl" "$repo/artifacts/data_mask_policy-0.1.0.tar.gz"; do
  consumer="$scratch/$(basename "$artifact")-consumer"
  uv venv --python 3.12 "$consumer"
  uv --system-certs pip install --no-deps --python "$consumer/bin/python" "$artifact"
  "$consumer/bin/python" -I - <<'PY'
import importlib.metadata as metadata
import data_mask_policy as api

assert metadata.version("data-mask-policy") == "0.1.0"
assert metadata.requires("data-mask-policy") in (None, [])
assert all(hasattr(api, name) for name in api.__all__)
assert api.mask_email("demo@example.test") == "d***@example.test"
policy = {"schemaVersion": 1, "rules": [{"id": "secret", "path": "secret", "strategy": "remove"}]}
assert api.mask_object({"id": 7, "secret": "synthetic"}, policy) == {"id": 7}
PY
  echo "$(basename "$artifact"): isolated install, typed public imports and masking verified"
done
