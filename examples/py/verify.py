"""Run synthetic integrations against actual framework APIs."""

import io
import json
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from data_mask_policy import MaskError
from masking import EXPECTED, SAMPLE, handle_serverless, pipeline, request_model, sanitize


class IntegrationTests(unittest.TestCase):
    def test_standard_application_and_pipeline(self):
        self.assertEqual(sanitize(SAMPLE), EXPECTED)
        self.assertEqual(list(pipeline([SAMPLE, SAMPLE])), [EXPECTED, EXPECTED])

    def test_fastapi(self):
        from fastapi import FastAPI, HTTPException
        from fastapi.testclient import TestClient

        app = FastAPI()

        @app.post("/record")
        def record(data: dict):
            try:
                return sanitize(data)
            except MaskError:
                raise HTTPException(status_code=400, detail="masking-failed") from None

        with TestClient(app) as client:
            self.assertEqual(client.post("/record", json=SAMPLE).json(), EXPECTED)
            self.assertEqual(client.post("/record", json={"constructor": True}).status_code, 400)

    def test_django(self):
        import django
        from django.conf import settings
        from django.http import JsonResponse
        from django.test import Client
        from django.urls import path

        if not settings.configured:
            settings.configure(ROOT_URLCONF=__name__, SECRET_KEY="synthetic-django-test", ALLOWED_HOSTS=["testserver"])
            django.setup()

        def view(_request):
            return JsonResponse(sanitize(SAMPLE))

        globals()["urlpatterns"] = [path("record/", view)]
        response = Client().get("/record/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), EXPECTED)

    def test_flask(self):
        from flask import Flask, jsonify

        app = Flask(__name__)

        @app.get("/record")
        def record():
            return jsonify(sanitize(SAMPLE))

        response = app.test_client().get("/record")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), EXPECTED)

    def test_pydantic(self):
        from pydantic import BaseModel

        class InternalRecord(BaseModel):
            id: int
            email: str
            secret: str

        class SharedRecord(BaseModel):
            id: int
            email: str

        internal = InternalRecord.model_validate(SAMPLE)
        sanitized = sanitize(internal.model_dump(mode="json"))
        self.assertEqual(SharedRecord.model_validate(sanitized).model_dump(), EXPECTED)

    def test_logging(self):
        stream = io.StringIO()
        logger = logging.getLogger("data-mask-policy.example")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        handler = logging.StreamHandler(stream)
        try:
            logger.addHandler(handler)
            logger.info("%s", json.dumps(sanitize(SAMPLE)))
            self.assertEqual(json.loads(stream.getvalue()), EXPECTED)
        finally:
            logger.removeHandler(handler)
            handler.close()

    def test_pandas(self):
        import pandas as pd

        frame = pd.DataFrame([SAMPLE])
        self.assertEqual(list(pipeline(frame.to_dict(orient="records"))), [EXPECTED])

    def test_pyspark(self):
        from pyspark.sql import SparkSession

        with tempfile.TemporaryDirectory(prefix="dmp-spark-") as local:
            spark = (
                SparkSession.builder.master("local[1]")
                .appName("data-mask-policy-example")
                .config("spark.ui.enabled", "false")
                .config("spark.driver.bindAddress", "127.0.0.1")
                .config("spark.driver.host", "127.0.0.1")
                .config("spark.local.dir", local)
                .config("spark.sql.warehouse.dir", local)
                .getOrCreate()
            )
            try:
                frame = spark.createDataFrame([SAMPLE])
                rows = (row.asDict(recursive=True) for row in frame.toLocalIterator())
                self.assertEqual(list(pipeline(rows)), [EXPECTED])
            finally:
                spark.stop()

    def test_sqlalchemy_and_database_rows(self):
        from sqlalchemy import create_engine, text

        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE records (id INTEGER, email TEXT, secret TEXT)"))
                connection.execute(text("INSERT INTO records VALUES (:id, :email, :secret)"), SAMPLE)
                rows = connection.execute(text("SELECT id, email, secret FROM records")).mappings()
                self.assertEqual(list(pipeline(dict(row) for row in rows)), [EXPECTED])
        finally:
            engine.dispose()

    def test_jupyter(self):
        import nbformat
        from nbconvert.preprocessors import ExecutePreprocessor

        path = Path(__file__).with_name("masking.ipynb")
        with path.open() as source:
            notebook = nbformat.read(source, as_version=4)
        ExecutePreprocessor(timeout=60, kernel_name="python3").preprocess(
            notebook, {"metadata": {"path": str(path.parent)}}
        )
        result = next(cell for cell in notebook.cells if cell.cell_type == "code")
        self.assertEqual(json.loads(result.outputs[-1].text), EXPECTED)

    def test_langchain_and_llamaindex(self):
        from langchain_core.runnables import RunnableLambda
        from llama_index.core.tools import FunctionTool

        self.assertEqual(RunnableLambda(sanitize).invoke(SAMPLE), EXPECTED)

        def tool(record: dict) -> dict:
            """Return the selected fields of a synthetic record."""
            return sanitize(record)

        self.assertEqual(FunctionTool.from_defaults(fn=tool).call(record=SAMPLE).raw_output, EXPECTED)

    def test_structured_llm_and_agent_tools(self):
        client = Mock()
        client.send.side_effect = lambda request: request
        self.assertEqual(request_model(client, SAMPLE), {"context": EXPECTED})
        tool = Mock(return_value={"id": 7, "secret": "synthetic-result"})
        cleaned_result = sanitize(tool(sanitize(SAMPLE)))
        tool.assert_called_once_with(EXPECTED)
        self.assertEqual(cleaned_result, {"id": 7})

    def test_serverless(self):
        response = handle_serverless({"body": json.dumps(SAMPLE)})
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"]), EXPECTED)
        self.assertEqual(handle_serverless({"body": "{"})["statusCode"], 400)
        self.assertEqual(handle_serverless({"body": '{"prototype": 1}'})["statusCode"], 400)


if __name__ == "__main__":
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    unittest.main(verbosity=2)
