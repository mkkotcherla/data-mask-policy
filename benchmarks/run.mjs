import { cpus, platform, release, arch } from 'node:os';
import { performance } from 'node:perf_hooks';
import { compilePolicy, maskCard, maskEmail, maskObject, maskPhone, MaskError } from '../dist/index.js';

const record = { id: 1, email: 'synthetic@example.test', token: 'synthetic-secret' };
const rows = n => ({ rows: Array.from({ length: n }, () => ({ ...record })) });
const policy = {
  schemaVersion: 1,
  rules: [
    { id: 'email', path: 'rows[*].email', strategy: 'email' },
    { id: 'token', path: 'rows[*].token', strategy: 'remove' },
  ],
};
const masker = compilePolicy(policy);
const strict = compilePolicy({ ...policy, defaultAction: 'remove', allowPaths: ['rows[*].id', 'rows[*].email', 'rows[*].token'] });
const conditional = compilePolicy({ ...policy, rules: [
  { ...policy.rules[0], when: { field: 'role', operator: 'notEquals', value: 'staff' } },
] });
const nested = compilePolicy({ schemaVersion: 1, rules: [{ id: 'nested', path: 'rows[*][*].email', strategy: 'email' }] });
const limited = compilePolicy(policy, { limits: { maxWildcardMatches: 2 } });
const manyRules = {
  schemaVersion: 1,
  rules: Array.from({ length: 200 }, (_, index) => ({ id: 'rule-' + index, path: 'field' + index, strategy: 'redact' })),
};
const small = rows(1);
const medium = rows(100);
const large = rows(1000);
const largest = rows(10000);
const nestedData = { rows: Array.from({ length: 5 }, () => medium.rows.slice(0, 5)) };
const deepPath = Array(20).fill('child').join('.') + '.email';
const deepData = Array(20).fill(0).reduce(value => ({ child: value }), record);
const deep = compilePolicy({ schemaVersion: 1, rules: [{ id: 'deep', path: deepPath, strategy: 'email' }] });

function reject() {
  try {
    limited.apply(medium);
  } catch (error) {
    if (!(error instanceof MaskError) || error.code !== 'WILDCARD_LIMIT_EXCEEDED') throw error;
    return;
  }
  throw Error('Expected wildcard limit');
}

function measure(name, action, count, batch = 1) {
  const coldStart = performance.now();
  action();
  const firstUs = (performance.now() - coldStart) * 1000;
  for (let index = 0; index < Math.min(count * batch, 40); index++) action();
  global.gc?.();
  const heap = process.memoryUsage().heapUsed;
  const samples = [];
  for (let sample = 0; sample < count; sample++) {
    const start = performance.now();
    for (let item = 0; item < batch; item++) action();
    samples.push((performance.now() - start) * 1000 / batch);
  }
  const heapDelta = process.memoryUsage().heapUsed - heap;
  samples.sort((a, b) => a - b);
  const percentile = p => samples[Math.ceil(count * p) - 1];
  return { name, count, batch, firstUs, opsPerSecond: 1e6 * count / samples.reduce((a, b) => a + b),
    p50Us: percentile(.5), p95Us: percentile(.95), p99Us: percentile(.99), heapDelta };
}

const results = [
  measure('email', () => maskEmail(record.email), 100, 100),
  measure('phone', () => maskPhone('000-000-1234'), 100, 100),
  measure('card', () => maskCard('0000000000001234'), 100, 100),
  measure('compile', () => compilePolicy(policy), 100, 30),
  measure('small compiled', () => masker.apply(small), 100, 30),
  measure('small compile and apply', () => maskObject(small, policy), 100, 30),
  measure('deep record', () => deep.apply(deepData), 100),
  measure('nested arrays', () => nested.apply(nestedData), 100),
  measure('100 rows', () => masker.apply(medium), 100),
  measure('1000 rows', () => masker.apply(large), 50),
  measure('10000 rows', () => masker.apply(largest), 25),
  measure('100 rows with context', () => conditional.apply(medium, { context: { role: 'external' } }), 100),
  measure('100 rows with projection', () => strict.apply(medium), 100),
  measure('100 rows with report', () => masker.applyWithReport(medium), 100),
  measure('compile 200 rules', () => compilePolicy(manyRules), 50),
  measure('wildcard limit', reject, 100),
];
console.log(JSON.stringify({
  runtime: process.version, platform: platform(), release: release(), arch: arch(),
  cpu: cpus()[0]?.model, logicalProcessors: cpus().length, results,
}, null, 2));
