import assert from 'node:assert/strict';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Writable } from 'node:stream';
import { test } from 'node:test';
import 'reflect-metadata';
import { Controller, Get, Module } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { PrismaClient } from '@prisma/client';
import { RunnableLambda } from '@langchain/core/runnables';
import express from 'express';
import Fastify from 'fastify';
import { buildSchema, graphql } from 'graphql';
import { BSON } from 'mongodb';
import pg from 'pg';
import pino from 'pino';
import winston from 'winston';
import { map } from 'rxjs/operators';
import { GET } from './app/api/masked/route.js';
import {
  buildAgentContext, expected, masker, requestAnthropic, requestModel, requestOpenAI,
  runAgentTool, sample, sanitizedEvent, serverless,
} from './masking.mjs';

const loopback = '127.0.0.1';

test('Express response and request log sanitization with centralized errors', async t => {
  const app = express();
  const log = [];
  app.use(express.json());
  app.post('/record', (req, res) => {
    const safe = sanitizedEvent(req.body);
    log.push(safe);
    res.json(safe);
  });
  app.use((_error, _req, res, _next) => res.status(400).json({ error: 'masking-failed' }));
  const server = app.listen(0, loopback);
  t.after(() => new Promise(resolve => server.close(resolve)));
  await once(server, 'listening');
  const url = 'http://' + loopback + ':' + server.address().port + '/record';
  const post = body => fetch(url, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body,
  });
  assert.deepEqual(await (await post(JSON.stringify(sample))).json(), expected);
  assert.deepEqual(await (await post('{"constructor":{"secret":"synthetic"}}')).json(), { error: 'masking-failed' });
  assert.deepEqual(log, [expected]);
});

test('Fastify preSerialization response hook and safe error response', async t => {
  const app = Fastify();
  t.after(() => app.close());
  app.addHook('preSerialization', async (_request, _reply, payload) => sanitizedEvent(payload));
  app.setErrorHandler((_error, _request, reply) => reply.code(500).send('masking-failed'));
  app.get('/', async () => sample);
  app.get('/invalid', async () => ({ constructor: 'unsafe' }));
  assert.deepEqual((await app.inject('/')).json(), expected);
  assert.equal((await app.inject('/invalid')).statusCode, 500);
});

test('NestJS interceptor with an injected reusable masker', async t => {
  const token = Symbol('masker');
  class MaskInterceptor {
    constructor(instance) { this.masker = instance; }
    intercept(_context, next) {
      return next.handle().pipe(map(data => this.masker.apply(data)));
    }
  }
  class RecordsController {
    get() { return sample; }
  }
  Controller()(RecordsController);
  Get('record')(RecordsController.prototype, 'get', Object.getOwnPropertyDescriptor(RecordsController.prototype, 'get'));
  class AppModule {}
  Module({
    controllers: [RecordsController],
    providers: [
      { provide: token, useValue: masker },
      { provide: MaskInterceptor, useFactory: instance => new MaskInterceptor(instance), inject: [token] },
    ],
  })(AppModule);
  const app = await NestFactory.create(AppModule, { logger: false });
  t.after(() => app.close());
  app.useGlobalInterceptors(app.get(MaskInterceptor));
  await app.listen(0, loopback);
  const response = await fetch((await app.getUrl()) + '/record');
  assert.deepEqual(await response.json(), expected);
});

test('Next.js App Router GET handler and NextResponse', async () => {
  const response = await GET();
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), expected);
});

test('GraphQL resolver produces schema-compatible masked output', async () => {
  const result = await graphql({
    schema: buildSchema('type Record { id: Int!, email: String! } type Query { record: Record! }'),
    source: '{ record { id email } }',
    rootValue: { record: () => sanitizedEvent(sample) },
  });
  assert.deepEqual(JSON.parse(JSON.stringify(result)), { data: { record: expected } });
});

test('Pino and Winston receive sanitized records', async () => {
  const pinoLines = [];
  const logger = pino({}, { write: line => pinoLines.push(JSON.parse(line)) });
  logger.info(sanitizedEvent(sample));
  assert.equal(pinoLines[0].email, expected.email);
  assert.equal('secret' in pinoLines[0], false);
  const winstonLines = [];
  const stream = new Writable({ write(line, _encoding, callback) { winstonLines.push(JSON.parse(line)); callback(); } });
  const winstonLogger = winston.createLogger({ format: winston.format.json(), transports: [new winston.transports.Stream({ stream })] });
  winstonLogger.info('safe event', sanitizedEvent(sample));
  winstonLogger.end();
  await once(winstonLogger, 'finish');
  assert.equal(winstonLines[0].email, expected.email);
  assert.equal('secret' in winstonLines[0], false);
});

test('Prisma SQLite result transformation', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'dmp-prisma-'));
  const db = new PrismaClient({ datasources: { db: { url: 'file:' + join(directory, 'example.db') } } });
  try {
    await db.$executeRaw`CREATE TABLE Record (id INTEGER PRIMARY KEY, secret TEXT NOT NULL)`;
    await db.record.create({ data: { id: sample.id, secret: sample.secret } });
    const row = await db.record.findUniqueOrThrow({ where: { id: sample.id } });
    assert.deepEqual(sanitizedEvent(row), { id: sample.id });
  } finally {
    await db.$disconnect();
    await rm(directory, { recursive: true, force: true });
  }
});

test('Database driver decoding and ORM-independent transformation', () => {
  const pgId = pg.types.getTypeParser(23)('7');
  assert.deepEqual(sanitizedEvent({ id: pgId, email: sample.email }), expected);
  const bsonRow = BSON.deserialize(BSON.serialize(sample));
  assert.deepEqual(sanitizedEvent(bsonRow), expected);
  assert.deepEqual([sample].map(sanitizedEvent), [expected]);
});

test('LangChain runnable, structured client request and tool boundaries', async () => {
  const runnable = RunnableLambda.from(sanitizedEvent);
  assert.deepEqual(await runnable.invoke(sample), expected);
  const client = { send: async payload => payload };
  assert.deepEqual(await requestModel(client, sample), { context: expected });
  const openai = { responses: { create: async request => request } };
  const anthropic = { messages: { create: async request => request } };
  assert.equal((await requestOpenAI(openai, 'synthetic-model', sample)).input, JSON.stringify(expected));
  assert.equal((await requestAnthropic(anthropic, 'synthetic-model', sample)).messages[0].content, JSON.stringify(expected));
  assert.deepEqual(buildAgentContext([sample], [{ metadata: sample, text: 'synthetic document' }]), {
    memory: [expected], retrieved: [{ metadata: expected }],
  });
  const tool = async request => {
    assert.deepEqual(request, expected);
    return { id: request.id, email: sample.email, anotherSecret: sample.secret };
  };
  assert.deepEqual(await runAgentTool(tool, sample), expected);
});

test('Webhook verifies original bytes and serverless returns a safe fallback', async () => {
  const raw = Buffer.from(JSON.stringify(sample));
  const mac = createHmac('sha256', 'synthetic-key').update(raw).digest();
  function webhook(rawBody, signature) {
    const digest = createHmac('sha256', 'synthetic-key').update(rawBody).digest();
    if (signature.length !== digest.length || !timingSafeEqual(signature, digest)) throw Error('invalid signature');
    return sanitizedEvent(JSON.parse(rawBody));
  }
  assert.deepEqual(webhook(raw, mac), expected);
  assert.throws(() => webhook(Buffer.from('{}'), mac), /invalid signature/u);
  const response = await serverless({ body: raw.toString() });
  assert.deepEqual(JSON.parse(response.body), expected);
  assert.equal((await serverless({ body: '!' })).statusCode, 400);
});
