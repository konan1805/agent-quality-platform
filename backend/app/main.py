from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.applications import router as applications_router
from app.api.quality_results import router as quality_router
from app.api.analytics import router as analytics_router
from app.api.traces import router as traces_router

from app.database.connection import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Agent Quality Platform",
    description=(
        "Centralized enterprise AI agent observability, "
        "evaluation, monitoring and quality analytics."
    ),
    version="0.1.0",
    lifespan=lifespan
)


app.include_router(applications_router)
app.include_router(quality_router)
app.include_router(analytics_router)
app.include_router(traces_router)


@app.get("/")
def root():
    return {
        "platform": "Agent Quality Platform",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }