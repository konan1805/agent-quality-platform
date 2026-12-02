from pydantic import BaseModel, Field


class ApplicationCreate(BaseModel):
    application_id: str = Field(min_length=1, max_length=100)
    name: str
    description: str = ""
    environment: str = "development"


class Application(ApplicationCreate):
    status: str = "active"