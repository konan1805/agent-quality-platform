from app.database.connection import get_connection


def get_quality_analytics(
    application_id: str | None = None,
    agent_id: str | None = None,
    pass_threshold: float = 0.8
):

    conditions = []
    filters = []

    if application_id:
        conditions.append("application_id = %s")
        filters.append(application_id)

    if agent_id:
        conditions.append("agent_id = %s")
        filters.append(agent_id)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    statistics = """
        COUNT(*) AS evaluation_count,

        COUNT(DISTINCT (application_id, run_id))
            AS run_count,

        COUNT(DISTINCT application_id)
            AS application_count,

        COUNT(DISTINCT (application_id, agent_id))
            AS agent_count,

        AVG(score) AS average_score,

        COUNT(*) FILTER (
            WHERE score >= %s
        ) AS passed_evaluations
    """

    params = [pass_threshold, *filters]

    def calculate_pass_rate(row):

        count = row["evaluation_count"]

        row["pass_rate"] = (
            row["passed_evaluations"] / count
            if count else None
        )

        return row

    with get_connection() as connection:

        # Overall quality summary
        summary = connection.execute(f"""
            SELECT {statistics}
            FROM quality_results
            {where_clause}
        """, params).fetchone()

        # Quality by application
        applications = connection.execute(f"""
            SELECT
                application_id,
                {statistics}
            FROM quality_results
            {where_clause}
            GROUP BY application_id
            ORDER BY application_id
        """, params).fetchall()

        # Quality by agent
        agents = connection.execute(f"""
            SELECT
                application_id,
                agent_id,
                {statistics}
            FROM quality_results
            {where_clause}
            GROUP BY application_id, agent_id
            ORDER BY application_id, agent_id
        """, params).fetchall()

        # Quality by evaluation metric
        metrics = connection.execute(f"""
            SELECT
                metric,
                {statistics}
            FROM quality_results
            {where_clause}
            GROUP BY metric
            ORDER BY metric
        """, params).fetchall()

        # Daily quality trends in UTC
        trends = connection.execute(f"""
            SELECT
                (evaluated_at AT TIME ZONE 'UTC')::date
                    AS date,
                {statistics}
            FROM quality_results
            {where_clause}
            GROUP BY 1
            ORDER BY 1
        """, params).fetchall()

    return {
        "pass_threshold": pass_threshold,
        "summary": calculate_pass_rate(summary),
        "by_application": [
            calculate_pass_rate(row)
            for row in applications
        ],
        "by_agent": [
            calculate_pass_rate(row)
            for row in agents
        ],
        "by_metric": [
            calculate_pass_rate(row)
            for row in metrics
        ],
        "daily_trends": [
            calculate_pass_rate(row)
            for row in trends
        ]
    }