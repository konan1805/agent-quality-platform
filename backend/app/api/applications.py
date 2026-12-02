from psycopg.errors import UniqueViolation
from fastapi import APIRouter, HTTPException

from app.contracts.application import (
    Application,
    ApplicationCreate
)

from app.database.connection import get_connection


router = APIRouter(
    prefix="/applications",
    tags=["Applications"]
)


@router.post(
    "",
    response_model=Application,
    status_code=201
)
def register_application(data: ApplicationCreate):

    application = Application(**data.model_dump())

    try:
        with get_connection() as connection:
            connection.execute("""
                INSERT INTO applications (
                    application_id,
                    name,
                    description,
                    environment,
                    status
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                application.application_id,
                application.name,
                application.description,
                application.environment,
                application.status
            ))

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Application already exists"
        )

    return application


@router.get("", response_model=list[Application])
def list_applications():

    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM applications"
        ).fetchall()


@router.get(
    "/{application_id}",
    response_model=Application
)
def get_application(application_id: str):

    with get_connection() as connection:
        row = connection.execute("""
            SELECT * FROM applications
            WHERE application_id = %s
        """, (application_id,)).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return row