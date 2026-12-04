import { createMasker } from '../../dist/index.js';

export const sample = Object.freeze({
  id: 7,
  email: 'synthetic@example.test',
  secret: 'synthetic-secret',
});

export const expected = Object.freeze({ id: 7, email: 's***@example.test' });

export const masker = createMasker({
  schemaVersion: 1,
  id: 'integration-boundary',
  defaultAction: 'remove',
  allowPaths: ['id', 'email'],
  rules: [{ id: 'email', path: 'email', strategy: 'email' }],
});

export function sanitizedEvent(event) {
  return masker.apply(event);
}

export async function requestModel(client, record) {
  const context = sanitizedEvent(record);
  return client.send({ context });
}

export async function runAgentTool(tool, payload) {
  const result = await tool(sanitizedEvent(payload));
  return sanitizedEvent(result);
}

export async function serverless(event) {
  try {
    return { statusCode: 200, body: JSON.stringify(sanitizedEvent(JSON.parse(event.body))) };
  } catch {
    return { statusCode: 400, body: '{"error":"invalid-payload"}' };
  }
}

export async function requestOpenAI(client, model, record) {
  return client.responses.create({ model, input: JSON.stringify(sanitizedEvent(record)), store: false });
}

export async function requestAnthropic(client, model, record) {
  return client.messages.create({
    model,
    max_tokens: 64,
    messages: [{ role: 'user', content: JSON.stringify(sanitizedEvent(record)) }],
  });
}

export function buildAgentContext(memory, retrieved) {
  return {
    memory: memory.map(sanitizedEvent),
    retrieved: retrieved.map(item => ({ metadata: sanitizedEvent(item.metadata) })),
  };
}
