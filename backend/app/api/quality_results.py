from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.contracts.quality_result import (
    QualityResult,
    QualityResultCreate
)

from app.database.connection import get_connection


router = APIRouter(
    prefix="/quality-results",
    tags=["Quality Results"]
)


@router.post("", response_model=QualityResult)
def submit_quality_result(data: QualityResultCreate):

    result = QualityResult(
        **data.model_dump(),
        evaluated_at=datetime.now(timezone.utc)
    )

    with get_connection() as connection:

        application = connection.execute("""
            SELECT application_id
            FROM applications
            WHERE application_id = %s
        """, (result.application_id,)).fetchone()

        if application is None:
            raise HTTPException(
                status_code=404,
                detail="Application not registered"
            )

        connection.execute("""
            INSERT INTO quality_results (
                application_id,
                agent_id,
                run_id,
                trace_id,
                metric,
                score,
                reason,
                evaluated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

            ON CONFLICT (
                application_id, run_id, metric
            )
            DO UPDATE SET
                agent_id = excluded.agent_id,
                trace_id = excluded.trace_id,
                score = excluded.score,
                reason = excluded.reason,
                evaluated_at = excluded.evaluated_at
        """, (
            result.application_id,
            result.agent_id,
            result.run_id,
            result.trace_id,
            result.metric,
            result.score,
            result.reason,
            result.evaluated_at
        ))

    return result


@router.get("", response_model=list[QualityResult])
def list_quality_results(
    application_id: str | None = None
):

    with get_connection() as connection:

        if application_id:
            return connection.execute("""
                SELECT * FROM quality_results
                WHERE application_id = %s
                ORDER BY evaluated_at DESC
            """, (application_id,)).fetchall()

        return connection.execute("""
            SELECT * FROM quality_results
            ORDER BY evaluated_at DESC
        """).fetchall()