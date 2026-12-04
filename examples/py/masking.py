"""Example boundary shared by local Python framework integrations."""

import json
from collections.abc import Iterable
from typing import Protocol

from data_mask_policy import JsonValue, MaskError, MaskPolicy, create_masker

SAMPLE: dict[str, JsonValue] = {"id": 7, "email": "synthetic@example.test", "secret": "synthetic-secret"}
EXPECTED: dict[str, JsonValue] = {"id": 7, "email": "s***@example.test"}
POLICY: MaskPolicy = {
    "schemaVersion": 1,
    "id": "integration-boundary",
    "defaultAction": "remove",
    "allowPaths": ["id", "email"],
    "rules": [{"id": "email", "path": "email", "strategy": "email"}],
}
MASKER = create_masker(POLICY)


def sanitize(record: JsonValue) -> JsonValue:
    return MASKER.apply(record)


def pipeline(records: Iterable[JsonValue]) -> Iterable[JsonValue]:
    for record in records:
        yield sanitize(record)


class ModelClient(Protocol):
    def send(self, payload: dict[str, JsonValue]) -> JsonValue: ...


def request_model(client: ModelClient, record: JsonValue) -> JsonValue:
    return client.send({"context": sanitize(record)})


def handle_serverless(event: dict[str, str]) -> dict[str, str | int]:
    try:
        safe = sanitize(json.loads(event["body"]))
    except (ValueError, KeyError, TypeError):
        return {"statusCode": 400, "body": '{"error":"invalid-payload"}'}
    except MaskError:
        return {"statusCode": 400, "body": '{"error":"masking-failed"}'}
    return {"statusCode": 200, "body": json.dumps(safe)}
