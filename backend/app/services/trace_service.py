from app.database.connection import get_connection
from app.integrations.phoenix import get_trace_spans


def get_trace_details(
    application_id: str,
    trace_id: str
):

    with get_connection() as connection:

        results = connection.execute("""
            SELECT *
            FROM quality_results
            WHERE application_id = %s
              AND trace_id = %s
            ORDER BY evaluated_at DESC
        """, (
            application_id,
            trace_id
        )).fetchall()

    if not results:
        return None

    trace_data = get_trace_spans(
        project_name=application_id,
        trace_id=trace_id
    )

    spans = trace_data["spans"]

    return {
        "application_id": application_id,
        "trace_id": trace_id,
        "trace_found": bool(spans),
        "span_count": len(spans),
        "spans_truncated": trace_data["truncated"],
        "spans": spans,
        "evaluation_count": len(results),
        "evaluations": results
    }