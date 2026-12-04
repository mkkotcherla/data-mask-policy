# Verified integration examples

The runnable examples sanitize synthetic records at the boundary that hands them to a downstream API. Example dependencies are installed independently from the library. Each test asserts the emitted structured data or the failure response.

## JavaScript

```sh
npm ci
npm run build
npm ci --prefix examples/js
npm --prefix examples/js run prisma:generate
npm --prefix examples/js test
```

| Integration | What the test runs |
| --- | --- |
| Node.js ESM, CommonJS and TypeScript | Install the npm tarball in a clean consumer, compile ESM and CommonJS TypeScript inputs and run both compiled consumers. |
| Express | POST to a loopback server, project the response and request log, and exercise error middleware. |
| Fastify | Use `inject` to drive the actual `preSerialization` hook and error handler. |
| NestJS | Launch a loopback app with an injected compiled masker in a response interceptor. |
| Next.js | Call an App Router `GET` handler using the actual `NextResponse.json` implementation. |
| GraphQL | Execute a query against a resolver that returns the sanitized JSON shape. |
| Pino and Winston | Capture serialized logs in memory. |
| Prisma | Generate the Prisma client and read a result from an ephemeral local SQLite database. |
| PostgreSQL, MongoDB and generic database results | Use the `pg` type parser and the MongoDB BSON codec, then project decoded records. |
| LangChain | Run the actual `RunnableLambda` API. |
| LLMs, RAG and AI tools | Use mock provider clients and tools to verify outbound data and metadata. |
| Webhooks and serverless | Check the original-byte HMAC before projecting the parsed JSON and verify handler errors. |

The example dependencies are for running the local harness. The [release audit](checkpoint-dmp-01.md#security-and-residual-issues) documents findings in the optional Next.js and Prisma dependency trees. Check and update framework versions for your own deployments.

The executable harness is [verify.test.mjs](../examples/js/verify.test.mjs). Reusable serverless and LLM functions are in [masking.mjs](../examples/js/masking.mjs). The mock request bodies follow the provider APIs. [OpenAI Responses](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Anthropic Messages](https://platform.claude.com/docs/en/api/messages/create)

When integrating, construct authorized response data before calling the masker. Pass server-verified roles as `{context: {role}}` if the policy requires them. Return an error if masking fails. Configure access logs separately so request headers and error metadata stay within their own approved policy. For signed webhooks, verify the raw bytes before decoding, then mask the structured record.

## Python

```sh
python3.12 -m venv .venv-example
source .venv-example/bin/activate
python -m pip install -r examples/py/requirements.txt
PYTHONPATH="$PWD/python" python examples/py/verify.py
```

PySpark runs in local mode with Java 17 and a loopback driver. Jupyter starts a local ipykernel and executes the example notebook. The example requirements list the direct versions used during verification. Use `PYTHONPATH` for a source checkout or install the wheel in the example environment.

| Integration | What the test runs |
| --- | --- |
| Standard apps and data pipelines | Reuse a compiled masker across a record iterator. |
| FastAPI, Django and Flask | Test clients exercise request handling and JSON responses. |
| Pydantic | Dump a JSON-compatible input model and validate the projected output model. |
| Python logging | Serialize a sanitized record to a captured stream. |
| Pandas | Convert synthetic frame rows to dictionaries. |
| PySpark | Run real Spark in `local[1]` and transform JSON-shaped rows on the local driver. |
| SQLAlchemy and generic database results | Read row mappings from in-memory SQLite and project them as dictionaries. |
| Jupyter | Execute a local notebook and assert its displayed output. |
| Structured LLMs and agent tools | Verify mock-client payloads and both arguments and results around a tool call. |
| LangChain and LlamaIndex | Invoke `RunnableLambda` and `FunctionTool` locally. |
| Serverless | Invoke the handler with a synthetic body and check response and error JSON. |

Use [verify.py](../examples/py/verify.py) and [masking.ipynb](../examples/py/masking.ipynb) for the executable examples. The database and AI checks verify framework boundaries with local services or mocks. Hosted APIs, cloud runtimes, distributed Spark, live PostgreSQL and live MongoDB were outside those checks.
