from fastapi import APIRouter, Query

from app.services.analytics_service import (
    get_quality_analytics
)


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)


@router.get("/summary")
def quality_summary(
    application_id: str | None = None,
    agent_id: str | None = None,
    pass_threshold: float = Query(
        default=0.8,
        ge=0,
        le=1
    )
):

    return get_quality_analytics(
        application_id=application_id,
        agent_id=agent_id,
        pass_threshold=pass_threshold
    )