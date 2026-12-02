import httpx

from fastapi import APIRouter, HTTPException, Path

from app.services.trace_service import (
    get_trace_details
)


router = APIRouter(
    prefix="/traces",
    tags=["Observability"]
)


@router.get("/{application_id}/{trace_id}")
def retrieve_trace(
    application_id: str,
    trace_id: str = Path(
        pattern=r"^[0-9a-fA-F]{32}$"
    )
):

    try:
        result = get_trace_details(
            application_id=application_id,
            trace_id=trace_id.lower()
        )

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve traces from Phoenix"
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No evaluations found for this trace"
        )

    return result