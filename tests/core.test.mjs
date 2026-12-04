import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { test } from 'node:test';
import * as api from 'data-mask-policy';

const load = file => JSON.parse(readFileSync(new URL(file, import.meta.url), 'utf8'));
const policy = (...rules) => ({ schemaVersion: 1, rules });
const rule = (path = 'secret', strategy = 'redact', extras = {}) => ({ id: strategy, path, strategy, ...extras });
const code = expected => error => error instanceof api.MaskError && error.message === expected && error.code === expected;

for (const item of [...load('./conformance.json'), ...load('../examples/industry.json')]) {
  test(item.name, () => {
    const options = item.limits ? { limits: item.limits } : {};
    const input = structuredClone(item.data);
    if (item.compileError) {
      const result = api.validatePolicy(item.policy, options);
      assert.equal(result.valid, false);
      assert.equal(result.errors[0].code, item.error);
      assert.throws(() => api.compilePolicy(item.policy, options), code(item.error));
    } else {
      const masker = api.compilePolicy(item.policy, options);
      const applyOptions = 'context' in item ? { context: item.context } : {};
      if (item.error) assert.throws(() => masker.apply(input, applyOptions), code(item.error));
      else {
        const expected = JSON.stringify(item.output);
        assert.equal(JSON.stringify(masker.apply(input, applyOptions)), expected);
        assert.equal(JSON.stringify(masker.applyWithReport(input, applyOptions).data), expected);
      }
    }
    assert.deepEqual(input, item.data);
  });
}

test('scalar helpers and CJS share the same exports', () => {
  const cjs = createRequire(import.meta.url)('data-mask-policy');
  assert.equal(cjs.MaskError, api.MaskError);
  for (const [name, value, expected] of [
    ['maskString', 'sample', '***mple'], ['maskEmail', 'sample@example.test', 's***@example.test'],
    ['maskPhone', '000-000-0000', '***0000'], ['maskCard', '0000000000000000', '***0000'],
    ['maskName', 'Alice', 'A***'], ['maskIdentifier', 'sample', '***mple'], ['maskAccount', 'sample', '***mple'],
    ['maskIP', '192.0.2.1', '***'], ['redact', undefined, '[REDACTED]'],
  ]) assert.equal(cjs[name](value), expected);
  assert.equal(api.maskPhone(undefined), '[REDACTED]');
  assert.throws(() => api.maskName('', { invalidInput: 'error' }), code('INVALID_VALUE'));
});

test('policy snapshots, result isolation, and sanitized reports', () => {
  const source = policy(rule('secret'), rule('missing', 'full'), rule('tenant', 'remove', {
    when: { field: 'role', operator: 'equals', value: 'external' },
  }));
  const snapshot = api.createMasker(source);
  source.rules[0].path = 'unrelated';
  const data = { secret: 'sensitive-value', tenant: 'sensitive-role', nested: { value: 9 } };
  const { data: output, report } = snapshot.applyWithReport(data, { context: { role: 'staff' } });
  assert.deepEqual(report.rules.map(x => x.status), ['matched', 'unmatched', 'skipped']);
  assert.deepEqual([report.matchedRules, report.unmatchedRules, report.skippedRules, report.maskedFields], [1, 1, 1, 1]);
  assert.equal(output.secret, '[REDACTED]');
  output.nested.value = 10;
  assert.equal(data.nested.value, 9);
  assert.equal(JSON.stringify(report).includes('sensitive'), false);
  assert.deepEqual(api.validatePolicy(source), { valid: true, errors: [] });
  assert.equal(api.maskObject({ secret: 'hidden' }, policy(rule())).secret, '[REDACTED]');
  assert.equal(api.explainPolicy(policy(rule()), { secret: 'hidden' }).maskedFields, 1);
});

test('strict projection counts drops and omits empty structural nodes', () => {
  const p = { ...policy(rule('rows[0].id', 'remove')), defaultAction: 'remove', allowPaths: ['rows[*].id'] };
  const input = { rows: [{ id: 1, new: true }, { id: 2, new: true }], other: 3 };
  const { data, report } = api.createMasker(p).applyWithReport(input);
  assert.deepEqual(data, { rows: [{ id: 2 }] });
  assert.equal(report.removedFields, 1);
  assert.equal(report.projectedFields, 4);
});

test('untrusted values cannot run accessors, proxy traps or serialization hooks', () => {
  let observed = 0;
  const getter = { get secret() { observed++; return 'sensitive'; } };
  const proxy = new Proxy({}, { ownKeys() { observed++; return []; } });
  const array = [1];
  array.extra = true;
  const hidden = Object.defineProperty({}, 'hidden', { value: 1 });
  for (const input of [getter, proxy, array, hidden, new Array(2), NaN, Infinity, 2n,
    Object.create({ secret: 'inherited' }), { toJSON() { observed++; } }, new Date(), undefined,
    { [Symbol('unsafe')]: 1 }, JSON.parse('{"__proto__":{"polluted":true}}')]) {
    assert.throws(() => api.maskObject(input, policy()), code('UNSUPPORTED_INPUT'));
  }
  assert.equal(observed, 0);
  const cyclic = {};
  cyclic.self = cyclic;
  assert.throws(() => api.maskObject(cyclic, policy()), code('CIRCULAR_REFERENCE'));
  const shared = { value: 1 };
  const copy = api.maskObject({ a: shared, b: shared }, policy());
  assert.notEqual(copy.a, copy.b);
  assert.equal({}.polluted, undefined);
  assert.deepEqual(api.maskObject(Object.assign(Object.create(null), { safe: 9 }), policy()), { safe: 9 });
});

test('trusted callbacks only get detached values and errors are sanitized', async () => {
  const p = policy(rule('secret', 'custom', { options: { label: 'done' } }));
  const data = { secret: { raw: 'sensitive' } };
  const strategies = { custom(value, options) { value.raw = options.label; options.label = 'changed'; return value; } };
  const masker = api.createMasker(p, { strategies });
  strategies.custom = () => 'sensitive';
  assert.deepEqual(masker.apply(data), { secret: { raw: 'done' } });
  assert.deepEqual(masker.apply(data), { secret: { raw: 'done' } });
  assert.deepEqual(data, { secret: { raw: 'sensitive' } });
  for (const callback of [() => undefined, () => new Date(), () => Promise.reject(new Error('sensitive')),
    () => new Proxy({}, { ownKeys() { throw new Error('sensitive'); } }), () => ({ get x() { throw Error('sensitive'); } })]) {
    assert.throws(() => api.maskObject(data, p, { strategies: { custom: callback } }), code('INVALID_STRATEGY_RESULT'));
  }
  assert.throws(() => api.maskObject(data, p, { strategies: { custom() { throw Error('sensitive'); } } }), code('CUSTOM_STRATEGY_FAILED'));
  assert.throws(() => api.createMasker(p, { strategies: { async custom() {} } }), code('INVALID_POLICY'));
  assert.throws(() => api.createMasker(p, { strategies: { redact: () => 'raw' } }), code('INVALID_POLICY'));
  assert.throws(() => api.createMasker(p, { limits: { maxDepth: 999 } }), code('INVALID_POLICY'));
  await new Promise(resolve => setImmediate(resolve));
});

test('seeded nested records are deterministic, immutable and fully redacted', () => {
  let seed = 17;
  const random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed; };
  const masker = api.createMasker(policy(rule('rows[*].items[*].secret')));
  for (let iteration = 0; iteration < 50; iteration++) {
    const data = { rows: Array.from({ length: random() % 10 }, () => ({
      items: Array.from({ length: random() % 5 }, () => ({ secret: 'synthetic_' + random() })),
    })) };
    const original = structuredClone(data);
    const output = masker.apply(data);
    assert.deepEqual(output, masker.apply(data));
    assert.deepEqual(data, original);
    assert.equal(JSON.stringify(output).includes('synthetic_'), false);
  }
});
