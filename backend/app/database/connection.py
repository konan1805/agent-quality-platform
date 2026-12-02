import os
from pathlib import Path
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


load_dotenv(
    Path(__file__).resolve().parents[2] / ".env"
)


@contextmanager
def get_connection():
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=int(os.environ["POSTGRES_PORT"]),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        row_factory=dict_row,
        connect_timeout=5
    ) as connection:
        yield connection


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                application_id VARCHAR(100) PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                environment TEXT,
                status TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS quality_results (
                application_id VARCHAR(100) NOT NULL,
                agent_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                trace_id TEXT,
                metric TEXT NOT NULL,
                score DOUBLE PRECISION NOT NULL
                    CHECK (score >= 0 AND score <= 1),
                reason TEXT,
                evaluated_at TIMESTAMPTZ NOT NULL,

                PRIMARY KEY (
                    application_id,
                    run_id,
                    metric
                ),

                FOREIGN KEY (application_id)
                    REFERENCES applications(application_id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
                idx_quality_results_application_date
            ON quality_results (
                application_id,
                evaluated_at DESC
            )
        """)