import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from phoenix.client import Client


load_dotenv(
    Path(__file__).resolve().parents[2] / ".env"
)


def get_trace_spans(
    project_name: str,
    trace_id: str
):

    endpoint = os.getenv(
        "PHOENIX_ENDPOINT",
        "http://127.0.0.1:6006"
    ).rstrip("/")

    with httpx.Client(
        base_url=endpoint,
        timeout=10.0
    ) as http_client:

        client = Client(
            base_url=endpoint,
            http_client=http_client
        )

        spans = client.spans.get_spans(
            project_identifier=project_name,
            trace_ids=[trace_id],
            limit=101,
            timeout=10
        )

    return {
        "spans": [
            {
                "name": span.get("name"),
                "context": span.get("context"),
                "parent_id": span.get("parent_id"),
                "span_kind": span.get("span_kind"),
                "status_code": span.get("status_code"),
                "start_time": span.get("start_time"),
                "end_time": span.get("end_time")
            }
            for span in spans[:100]
        ],
        "truncated": len(spans) > 100
    }