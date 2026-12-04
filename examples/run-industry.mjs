import { readFileSync } from 'node:fs';
import { createMasker } from 'data-mask-policy';

const fixtures = JSON.parse(readFileSync(new URL('./industry.json', import.meta.url), 'utf8'));
const example = fixtures.find(({ name }) => name === process.argv[2]);

if (!example || process.argv.length !== 3) {
  console.error('Pass one industry ID to node examples/run-industry.mjs.');
  console.error(fixtures.map(({ name }) => name).join(', '));
  process.exitCode = 2;
} else {
  const masker = createMasker(example.policy);
  const output = masker.apply(example.data, example.context ? { context: example.context } : {});
  console.log(JSON.stringify(output));
}
