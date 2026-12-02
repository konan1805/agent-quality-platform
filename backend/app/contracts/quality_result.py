from datetime import datetime
from pydantic import BaseModel, Field


class QualityResultCreate(BaseModel):
    application_id: str
    agent_id: str
    run_id: str
    trace_id: str | None = None
    metric: str
    score: float = Field(ge=0, le=1)
    reason: str


class QualityResult(QualityResultCreate):
    evaluated_at: datetime