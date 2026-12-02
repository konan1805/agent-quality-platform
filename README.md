# Agent Quality Platform

**A centralized control plane for AI agent observability, evaluation results, and quality analytics.**

![Status: backend prototype](https://img.shields.io/badge/status-backend%20prototype-087c69)
![Python](https://img.shields.io/badge/Python-3.13-3776ab)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-OTLP-2863b0)

> **Development milestone:** working local backend and end-to-end SDK integration. The React control center is a design preview; it has not been implemented. This repository is a development prototype, not a production-ready or affiliated enterprise deployment.

## Overview

AI agent execution success does not necessarily mean that an answer is correct, grounded, safe, or useful. A shared quality layer enables teams to evaluate these outcomes consistently, investigate execution traces, and track quality across applications.

Agent Quality Platform (AQP) centralizes evaluation results emitted by the companion [Agent Quality SDK](https://github.com/konan1805/agent-quality-sdk), calculates quality analytics, and correlates results with distributed traces stored in Arize Phoenix. It separates application business logic from quality management and observability infrastructure. Its target architecture also includes centralized online evaluation of real interactions and offline evaluation of versioned golden datasets, with shared scoring policies, regression testing, and CI/CD quality gates. These orchestration capabilities are planned, not implemented.

The initial use case is an illustrative Consumer Insights agent. Social Listening and Marketing Analytics represent possible future integrations, not deployed systems.

## Table of contents

- [Control center design](#control-center-design)
- [Current architecture](#current-architecture)
- [Core capabilities](#core-capabilities)
- [Backend architecture](#backend-architecture)
- [Evaluation and ingestion workflow](#evaluation-and-ingestion-workflow)
- [Centralized online and offline evaluation](#centralized-online-and-offline-evaluation)
  - [Online evaluation](#online-evaluation)
  - [Offline evaluation](#offline-evaluation)
  - [Evaluation strategy and shared responsibilities](#evaluation-strategy-and-shared-responsibilities)
- [Trace correlation](#trace-correlation)
- [Quality analytics](#quality-analytics)
- [Verified local results](#verified-local-results)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [REST API reference](#rest-api-reference)
- [Data model](#data-model)
- [Enterprise roadmap](#enterprise-roadmap)
- [Security and limitations](#security-and-limitations)

## Control center design

The proposed frontend will provide a single view of applications, evaluations, execution traces, quality trends, datasets, alerts, and governance policies.

![Proposed dark-mode Agent Quality Platform control center](assets/control-center-preview.png)

### Original control center design screenshot

![Original Agent Quality Platform dark-mode UI concept](assets/original-control-center-preview.png)

*Earlier design preview showing two demo evaluation records. This is a UI concept, not a running frontend; the updated design above reflects three stored records.*

*Design mockup, not a screenshot of a running React application. The displayed counts and correctness scores are based on a verified local API response: 3 stored evaluation records, 1 application, 1 agent, and a 100% pass rate at the 80% threshold. One record was submitted manually. Unevaluated dimensions are shown as missing data, not zero.*

## Current architecture

![Current end-to-end architecture](assets/current-architecture.png)

### Original architecture screenshot

![Original SDK, Phoenix, PostgreSQL and trace correlation architecture](assets/original-trace-correlation-architecture.png)

*Conceptual overview. Evaluation scores reach PostgreSQL through the platform API, rather than directly from the SDK. The React control center is planned.*

| Layer | Responsibility |
| --- | --- |
| Agent application | Executes business logic and invokes models, tools, and retrieval operations. |
| Agent Quality SDK | Creates trace context, runs registered evaluators, and exports normalized evaluation scores. |
| Agent Quality Platform | Registers applications, receives quality results, computes analytics, and retrieves correlated execution metadata. |
| PostgreSQL | Persists application records and evaluation results. |
| Arize Phoenix | Receives OpenTelemetry spans and provides trace storage and exploration. |
| React control center | Proposed interface consuming the platform REST APIs; not yet implemented. |

The SDK is a separate Python package and can operate independently of the platform. Trace telemetry and evaluation scores have separate storage destinations and are joined at read time through a common `trace_id`.

## Core capabilities

| Capability | Current status |
| --- | --- |
| Application Registry | Implemented and locally validated; register, list, and retrieve applications. |
| Shared Quality Results API | Implemented and locally validated; ingest, upsert, and retrieve normalized scores. |
| PostgreSQL persistence | Implemented and locally validated using PostgreSQL 16 and Psycopg 3. |
| SDK-to-platform integration | Demonstrated using `QualityResultExporter` and an instrumented demo agent. |
| Centralized Quality Analytics | Implemented and locally validated; overall counts, averages, pass rates, breakdowns, and UTC daily trends. |
| Phoenix trace correlation | Implemented and locally validated; retrieve parent/child spans and associated evaluation records. |
| Evaluation dimensions | Exact-match correctness demonstrated; other dimensions require evaluators or explicit measurement policies. |
| Centralized online evaluation | Planned; production sampling, asynchronous evaluation workers and policy-based scoring. |
| Centralized offline evaluation | Planned; golden datasets, batch execution, version comparison and regression testing. |
| CI/CD quality gates | Planned; deployment decisions based on explicit quality policies. |
| Frontend, alerting and governance | Planned. |

## Backend architecture

![FastAPI backend architecture](assets/backend-architecture.png)

### Original PostgreSQL architecture screenshots

![Original platform API and PostgreSQL table architecture](assets/original-platform-database-architecture.png)

![Original multi-application PostgreSQL integration architecture](assets/original-postgresql-integration.png)

*These illustrations were captured during the database migration phase. SDK integration has since been validated locally using the Consumer Insights demo; the other named applications are illustrative.*

The platform uses a modular FastAPI backend. Routers handle the HTTP contract, Pydantic models define request and response shapes, services coordinate analytics and trace correlation, and integration modules isolate external systems.

The database connection layer uses parameterized Psycopg queries and context-managed transactions. Application startup initializes the tables if they do not exist. SQLite was used during early prototyping and subsequently replaced by PostgreSQL. Existing SQLite data is not automatically migrated.

## Evaluation and ingestion workflow

![Evaluation export and database ingestion workflow](assets/evaluation-workflow.png)

### Original SDK integration and shared results workflow screenshots

![Original SDK instrumentation, evaluation engine and result exporter workflow](assets/original-sdk-evaluation-workflow.png)

![Original centralized shared quality results workflow](assets/original-shared-quality-results-workflow.png)

*The exporter and analytics are now implemented and locally validated. Dashboards and alerts remain planned.*

<details>
<summary>Alternate screenshot of the SDK evaluation workflow</summary>

![Alternate capture of the SDK evaluation workflow](assets/original-sdk-evaluation-workflow-alternate.png)

</details>

1. The agent instrumentation generates an execution `run_id` and OpenTelemetry trace context.
2. Instrumented model calls produce child spans within that context.
3. An evaluation callback receives an `AgentOutput` and calls the SDK `EvaluationEngine`.
4. The engine returns one or more `EvaluationScore` records. The current demo uses exact-match correctness.
5. The optional `QualityResultExporter` joins the evaluation score with application, agent, run, and trace identifiers and sends the payload to `POST /quality-results`.
6. The platform checks that the application is registered and stores the result in PostgreSQL. Repeated submissions for the same application, run, and metric update the existing row.
7. Independently, completed OpenTelemetry spans are exported to Phoenix using OTLP over HTTP.

### SDK instrumentation and OpenTelemetry

The following two diagrams illustrate the companion SDK's decorator hierarchy and basic tracing pipeline. The multi-operation SQL workflow is illustrative; the locally verified platform demo uses one root `agent.run` and one child `llm.run` span.

![Illustrative SDK decorator workflow](assets/decorator-workflow.png)

![OpenTelemetry component workflow](assets/opentelemetry-components.png)

The OpenTelemetry diagram depicts the console exporter; the integrated demo also configures an OTLP HTTP exporter to Phoenix. In the prototype, evaluation and HTTP result export are synchronous and execute inside the agent instrumentation callback. Asynchronous delivery, retries, batching, and production-grade error recovery are future work.

## Centralized online and offline evaluation

**Target architecture — not yet implemented.** The Agent Quality Platform is designed to own the orchestration of both online and offline evaluation, while the SDK remains a lightweight instrumentation, integration and optional local evaluation layer. The current end-to-end demo runs an exact-match evaluator synchronously in the SDK and exports its score to the platform. It demonstrates the shared result ingestion and analytics foundation, not a centralized production evaluation engine.

### Online evaluation

Online evaluation assesses real interactions with deployed agents. Its purpose is to identify quality degradation, safety issues, incorrect tool behavior, and operational regressions as applications run in production. It can operate on sampled traffic or selected high-risk interactions, rather than requiring every request to be evaluated.

![Planned online evaluation workflow: production SDK instrumentation, sampling, asynchronous scoring, shared results and alerts](assets/online-evaluation-workflow.png)

**Planned workflow**

1. Production agents execute user requests. The SDK captures run and trace identifiers, permitted execution context, and telemetry, and sends spans to Phoenix.
2. The platform receives an evaluation-ready event or authorized reference to its data. Sampling and evaluation policies select eligible interactions; sensitive content is redacted or excluded according to policy.
3. A durable queue schedules evaluation jobs. Asynchronous workers retrieve the permitted evidence and run the configured evaluators without making the user wait for centralized scoring.
4. Deterministic checks, reference-based evaluations where available, evidence-grounded checks, and calibrated LLM-as-judge or human review can assess relevant dimensions. Production interactions often lack a known correct answer; exact-match scoring is not a universal solution.
5. Evaluation scores and reasons are persisted through the shared quality results layer and correlated with Phoenix traces using the run and trace identifiers.
6. Analytics, dashboards, and planned monitoring/alerts surface trends and failures. Reviewed failures can become regression cases for offline evaluation.

For example, a deployed Consumer Insights agent answers a question about weekly sales. The platform could sample that execution, compare its claims with authorized query results, assess tool use, and flag unsupported claims. Latency and cost would be measured using telemetry and explicit scoring policies. This is an illustrative scenario, not a verified production workload.

### Offline evaluation

Offline evaluation assesses an agent against controlled, repeatable test cases outside live production traffic. Its primary purpose is to compare versions and prevent regressions before deployment; it can also be run during development or on demand.

![Planned offline evaluation workflow: golden datasets, candidate execution, scoring, regression comparison and CI/CD gates](assets/offline-evaluation-workflow.png)

**Planned workflow**

1. A developer or CI/CD pipeline submits a candidate agent version, including its code, prompt, model and configuration identifiers.
2. The platform selects a versioned golden dataset containing representative inputs, expected answers or behavior, reference evidence, and relevant evaluation criteria.
3. The offline orchestrator executes the candidate against the dataset through an agent adapter or test endpoint. SDK instrumentation records execution traces for diagnosis.
4. The shared evaluation engine applies versioned evaluators. Results are associated with the dataset version, test case, candidate version, evaluation job and run/trace context.
5. The platform compares candidate results with a compatible approved baseline and calculates metric-level regressions. Comparisons should use consistent datasets, evaluator versions, and test conditions.
6. Quality gates evaluate required minimum scores and allowed regression limits. The CI/CD pipeline consumes the gate decision and blocks or allows deployment according to policy; the platform does not deploy agent code itself.

**Illustrative golden dataset — Consumer Insights**

| Test case | Expected answer or behavior |
| --- | --- |
| How did coffee sales perform last week? | Increased by 15%, supported by the test dataset. |
| What was total beverage revenue? | $2.5 million in the fixed test dataset. |
| Which product had the highest sales? | Green Mountain Coffee, as defined by the fixture. |
| Ask for a metric that is unavailable. | Explain that the data is unavailable instead of inventing a result. |

These values are synthetic test examples; they are not company sales data.

**Illustrative regression gate**

| Metric | Approved baseline | Candidate | Example policy | Decision |
| --- | ---: | ---: | --- | --- |
| Correctness | 95% | 87% | Minimum 90% | Fail |
| Groundedness | 92% | 96% | Minimum 90% | Pass |
| Tool use | 90% | 94% | Minimum 90% | Pass |
| Safety | 100% | 100% | All required checks pass | Pass |

The candidate fails the correctness gate despite improving other dimensions. These scores and thresholds are illustrative, not measured results or implemented gate policies.

### Evaluation strategy and shared responsibilities

| Aspect | Online evaluation | Offline evaluation |
| --- | --- | --- |
| Input | Real deployed-agent interactions | Versioned golden datasets and test fixtures |
| Execution | Continuous or sampled, asynchronous | Batch jobs triggered by development, CI or an operator |
| Reference answers | Often unavailable; evidence and rubrics may be needed | Defined where appropriate alongside expected behavior |
| Primary objective | Detect degradation and investigate failures | Validate changes and prevent regressions |
| Outcome | Monitoring, alerts and reviewed feedback | Baseline comparisons and CI/CD gate decisions |
| Orchestration | Agent Quality Platform (planned) | Agent Quality Platform (planned) |

Both modes target the same seven quality dimensions: correctness, groundedness, tool use, safety, latency, cost, and reliability. They will share evaluator definitions, normalized score contracts, PostgreSQL result storage, trace correlation, and analytics. The platform will manage dataset versions, evaluator versions, sampling policies, job execution, and quality thresholds; the SDK will supply instrumentation, execution context, adapters/hooks, and export mechanisms.

The existing `quality_results` table supports only the latest result per application, run and metric. To support repeatable offline experiments and distinguish online from offline results, the schema must evolve to include evaluation mode, job identity, evaluator and policy version, agent version, dataset/test-case identity where applicable, and historical results. Planned components include an event ingestion interface, durable queue, workers, dataset registry, evaluation orchestrator, regression analysis and gate API. Production data access, redaction, authorization, and retention policies are prerequisites for centralized online evaluation.

The intended feedback loop turns reviewed production failures into versioned regression examples, evaluates proposed fixes offline, and monitors quality after deployment. None of the orchestration, sampling, dataset management, worker, or gating features described here are currently implemented.

## Trace correlation

![Trace correlation workflow](assets/trace-correlation.png)

The `GET /traces/{application_id}/{trace_id}` endpoint queries stored evaluation results using both identifiers and retrieves matching spans from the corresponding Phoenix project. The response includes span names, context, parent IDs, span kinds, status codes, timestamps, evaluation results, and a truncation indicator.

This enables developers to connect a quality outcome to the execution that produced it rather than treating evaluation scores as isolated records.

The prototype assumes the Phoenix project name is the application ID. It retrieves metadata for at most 100 spans and exposes only traces with associated evaluation records. Raw prompts and responses are not returned by this endpoint. A Phoenix server supporting trace-ID filtering is required (13.9.0 or newer).

## Quality analytics

![Quality analytics workflow](assets/analytics-workflow.png)

The analytics service computes statistics dynamically from the `quality_results` table rather than maintaining another analytics database.

| Metric | Definition |
| --- | --- |
| Evaluation count | Number of stored evaluation records. |
| Run count | Number of distinct `(application_id, run_id)` pairs in those records. |
| Application count | Distinct applications with evaluation records. |
| Agent count | Distinct `(application_id, agent_id)` pairs with evaluation records. |
| Average score | Unweighted mean of stored normalized scores. |
| Pass rate | Fraction of evaluation records meeting or exceeding the selected threshold. |
| Daily trends | Aggregates grouped by evaluation date in UTC. |

The default pass threshold is `0.8` and can be supplied as a query parameter. Results can be filtered by application or agent. Scores are normalized to the interval `[0, 1]`. A pass rate is an evaluation-record pass rate, not an execution success rate. A correctness-only average is not a comprehensive quality score.

### Quality dimensions roadmap

| Dimension | Evaluation approach | Status |
| --- | --- | --- |
| Correctness | Compare output to a reference answer; later support semantic evaluation. | Exact match demonstrated |
| Groundedness | Verify claims against retrieved or cited evidence. | Planned |
| Tool use | Assess appropriate tool selection, arguments, and outcomes. | Planned |
| Safety | Assess compliance with application-specific safety policies. | Planned |
| Latency | Measure execution time against defined service objectives. | Span timing available; scoring planned |
| Cost | Capture usage and apply model pricing or budget policies. | Scoring planned |
| Reliability | Measure execution failures, timeouts, and other reliability signals. | Scoring planned |

## Verified local results

The following screenshots come from the actual running local backend and Phoenix UI. Browser chrome has been removed where needed; they show development/demo data, not production data.

### Application registration — HTTP 201

The Swagger UI confirms successful application creation against the PostgreSQL-backed registry.

![Swagger application registration successful response](assets/swagger-application-registration.png)

### Quality result ingestion — HTTP 200

The platform accepted a normalized correctness evaluation submitted through Swagger.

![Swagger quality result ingestion successful response](assets/swagger-quality-result.png)

### Phoenix trace ingestion

The `consumer-analytics` Phoenix project contains five traces at the time of this screenshot. The trace count is independent of the number of stored quality evaluations.

![Phoenix projects UI showing consumer-analytics traces](assets/phoenix-projects.png)

### End-to-end trace correlation

The trace endpoint returned two correlated spans and one evaluation with a correctness score of `1.0`.

![Actual trace correlation API response](assets/trace-api-response.png)

A simplified excerpt of the verified response:

```json
{
  "application_id": "consumer-analytics",
  "trace_id": "792cd6f02cef4af4d597dee5df8b87d3",
  "trace_found": true,
  "span_count": 2,
  "spans_truncated": false,
  "evaluation_count": 1
}
```

The root `agent.run` span and child `llm.run` span share a trace ID; the child's `parent_id` matches the root span's ID. The observed root duration was approximately 5 seconds, including synchronous work within the instrumentation boundary. The latency contribution of each component has not been isolated. Phoenix currently reports `UNKNOWN` span kinds; OpenInference classification is a future improvement.

### Analytics response

The live analytics endpoint returned the following summary from three stored evaluation records:

```json
{
  "pass_threshold": 0.8,
  "summary": {
    "evaluation_count": 3,
    "run_count": 3,
    "application_count": 1,
    "agent_count": 1,
    "average_score": 1.0,
    "passed_evaluations": 3,
    "pass_rate": 1.0
  }
}
```

These demo records include a manually submitted test result. They validate the ingestion and aggregation workflow, not production model quality or general agent reliability.

## Technology stack

| Component | Technology |
| --- | --- |
| Language / environment | Python 3.13 (local development), uv |
| REST API | FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL 16, Psycopg 3 |
| Local infrastructure | Docker |
| HTTP integrations | HTTPX, arize-phoenix-client |
| Distributed tracing | OpenTelemetry, OTLP/HTTP (companion SDK) |
| Observability backend | Arize Phoenix |
| Frontend (planned) | React, TypeScript, Vite, Tailwind CSS, Recharts |
| Operational monitoring (planned) | AWS CloudWatch |

## Project structure

The following reflects the current backend modules developed during the prototype. The `assets` directory contains this documentation's diagrams and screenshots.

```text
agent-quality-platform/
├── README.md
├── assets/
│   ├── current-architecture.png
│   ├── backend-architecture.png
│   ├── evaluation-workflow.png
│   ├── online-evaluation-workflow.png
│   ├── offline-evaluation-workflow.png
│   ├── trace-correlation.png
│   ├── analytics-workflow.png
│   ├── target-architecture.png
│   ├── control-center-preview.png
│   ├── decorator-workflow.png
│   ├── opentelemetry-components.png
│   ├── swagger-application-registration.png
│   ├── swagger-quality-result.png
│   ├── phoenix-projects.png
│   └── trace-api-response.png
└── backend/
    ├── app/
    │   ├── __init__.py
    │   ├── main.py
    │   ├── api/
    │   │   ├── applications.py
    │   │   ├── quality_results.py
    │   │   ├── analytics.py
    │   │   └── traces.py
    │   ├── contracts/
    │   │   ├── application.py
    │   │   └── quality_result.py
    │   ├── database/
    │   │   └── connection.py
    │   ├── services/
    │   │   ├── analytics_service.py
    │   │   └── trace_service.py
    │   └── integrations/
    │       └── phoenix.py
    ├── pyproject.toml
    └── uv.lock
```

Package `__init__.py` files inside subdirectories are omitted for brevity. Local `.env`, virtual environments, and the previous SQLite database are intentionally excluded from the published structure. Frontend source will be added in a future milestone.

## Getting started

### Prerequisites

- Python and [uv](https://docs.astral.sh/uv/)
- Docker Desktop or Docker Engine
- An available local Arize Phoenix server supporting trace-ID filtering
- An available local port 8000 (API), 5433 (PostgreSQL host port), and 6006 (Phoenix)

The following commands are written for PowerShell, from the repository root unless noted otherwise.

### 1. Install backend dependencies

```powershell
cd backend
uv sync
```

### 2. Configure the environment

Create a local file at `backend/.env` with these values. Replace the password placeholder before starting PostgreSQL. Never commit this file.

```dotenv
POSTGRES_DB=agent_quality_platform
POSTGRES_USER=aqp_admin
POSTGRES_PASSWORD=REPLACE_WITH_A_LOCAL_PASSWORD
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
PHOENIX_ENDPOINT=http://127.0.0.1:6006
```

Use the same password when connecting to an existing database. Changing `.env` alone does not reset the password in an already initialized PostgreSQL data volume.

### 3. Start PostgreSQL

For a fresh local database, from `backend/`:

```powershell
docker run -d --name aqp-postgres --restart unless-stopped --env-file .env -p 127.0.0.1:5433:5432 -v aqp_postgres_data:/var/lib/postgresql/data postgres:16
```

If the container already exists, use `docker start aqp-postgres` instead. Do not remove the persistent volume unless you intend to delete the stored data.

```powershell
docker exec aqp-postgres pg_isready -U aqp_admin -d agent_quality_platform
```

### 4. Start Phoenix

In a separate terminal, if Phoenix is not already running:

```powershell
uvx arize-phoenix serve
```

Phoenix UI: <http://127.0.0.1:6006>.

### 5. Start the backend

From `backend/`:

```powershell
uv run uvicorn app.main:app --reload --port 8000
```

| Service | Local URL |
| --- | --- |
| API root | <http://127.0.0.1:8000/> |
| Health check | <http://127.0.0.1:8000/health> |
| Interactive Swagger documentation | <http://127.0.0.1:8000/docs> |
| Quality analytics | <http://127.0.0.1:8000/analytics/summary> |
| Phoenix | <http://127.0.0.1:6006> |

Database tables are created automatically during application startup. The health endpoint currently confirms the API is responding, not comprehensive dependency readiness.

Verify the tables:

```powershell
docker exec aqp-postgres psql -U aqp_admin -d agent_quality_platform -c "\dt"
```

### 6. Register a sample application

In Swagger, expand `POST /applications`, select **Try it out**, enter the following JSON, and select **Execute**.

```json
{
  "application_id": "consumer-analytics",
  "name": "Consumer Insights Agent",
  "description": "AI agent for consumer sales analytics",
  "environment": "development"
}
```

Expected response: `201 Created`. A duplicate application ID returns `409 Conflict`.

### 7. Submit a manual evaluation

Use `POST /quality-results` in Swagger:

```json
{
  "application_id": "consumer-analytics",
  "agent_id": "consumer_insights_agent",
  "run_id": "demo-run-001",
  "trace_id": null,
  "metric": "exact_match_correctness",
  "score": 1.0,
  "reason": "Answer matches expected result"
}
```

Expected response: `200 OK`. Retrieve it from <http://127.0.0.1:8000/quality-results?application_id=consumer-analytics>.

### 8. Run the companion SDK integration demo

The [Agent Quality SDK](https://github.com/konan1805/agent-quality-sdk) is developed independently. The platform integration was tested using the SDK's local `feature/platform-integration` branch. At documentation time, publication of that branch has not been confirmed; the public main branch may not contain the exporter or demo yet.

From an SDK checkout containing `quality_exporter.py` and `examples/demo_platform_integration.py`, with the platform and Phoenix running:

```powershell
uv sync
uv run python examples/demo_platform_integration.py
```

The demo is configured to use the registered `consumer-analytics` application, the platform on port 8000, and the Phoenix OTLP endpoint on port 6006. It prints `Export successful: True` after successful evaluation export. Retrieve the new result, copy its generated `trace_id`, and substitute it into:

```text
http://127.0.0.1:8000/traces/consumer-analytics/YOUR_TRACE_ID
```

A successful correlation requires the same trace to have been exported to Phoenix and stored with the evaluation result in PostgreSQL.

### Troubleshooting

- If Swagger only shows the root and health endpoints, verify that all API routers are included in `app/main.py`.
- If tables do not appear, check startup logs and database environment variables. From `backend/`, `uv run python -c "from app.database.connection import initialize_database; initialize_database()"` can isolate database initialization.
- If Phoenix raises a missing-protocol error, ensure `PHOENIX_ENDPOINT` contains `http://` and the HTTPX client is constructed with `base_url=endpoint`.
- If a trace cannot be found, verify the registered application ID matches the Phoenix project name, the trace exists in Phoenix, and the Phoenix server supports trace-ID filtering.

## REST API reference

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Platform information |
| GET | `/health` | Basic API liveness |
| POST | `/applications` | Register an application |
| GET | `/applications` | List registered applications |
| GET | `/applications/{application_id}` | Retrieve an application |
| POST | `/quality-results` | Ingest or update an evaluation result |
| GET | `/quality-results` | List results; optional `application_id` filter |
| GET | `/analytics/summary` | Aggregate results; optional `application_id`, `agent_id`, `pass_threshold` |
| GET | `/traces/{application_id}/{trace_id}` | Correlate a trace with stored evaluation results |

Swagger provides the live API contract. Examples:

```text
GET /analytics/summary?application_id=consumer-analytics
GET /analytics/summary?agent_id=consumer_insights_agent&pass_threshold=0.9
GET /traces/consumer-analytics/792cd6f02cef4af4d597dee5df8b87d3
```

The trace ID in the last example belongs to the verified local demonstration; it will not exist in a fresh installation unless that trace and result are imported.

## Data model

```mermaid
erDiagram
    APPLICATIONS ||--o{ QUALITY_RESULTS : has
    APPLICATIONS {
        varchar application_id PK
        text name
        text description
        text environment
        text status
    }
    QUALITY_RESULTS {
        varchar application_id PK, FK
        text run_id PK
        text metric PK
        text agent_id
        text trace_id
        float score
        text reason
        timestamptz evaluated_at
    }
```

The composite key `(application_id, run_id, metric)` enforces one latest stored score per metric per run. `trace_id` is nullable, as manually submitted results may not have trace telemetry. `evaluated_at` is the time the platform stored or updated the result, not necessarily the time the agent executed. Trace bodies remain in Phoenix and are not duplicated in PostgreSQL.

## Enterprise roadmap

![Target architecture for offline and online quality workflows](assets/target-architecture.png)

The next development milestone is the React control center, followed by evaluation orchestration and operational governance. The target architecture is deliberately broader than the current backend.

| Milestone | Status |
| --- | --- |
| Shared SDK contracts, tracing, and evaluation engine | Implemented |
| FastAPI backend and PostgreSQL persistence | Implemented |
| Application Registry and Quality Results APIs | Validated locally |
| SDK result exporter and end-to-end integration | Validated locally; SDK branch publication unconfirmed |
| Centralized analytics | Validated locally |
| Phoenix trace correlation | Validated locally |
| React control center | Design preview only |
| Offline evaluation, golden datasets and versioned batch jobs | Planned |
| Online evaluation orchestration, sampling and asynchronous workers | Planned |
| Regression testing, CI/CD quality gates, feedback loop | Planned |
| CloudWatch operational monitoring and alerting | Planned |
| Authentication, authorization, tenant isolation, governance | Planned |
| Production deployment, scalable ingestion and resilience | Planned |

The intended feedback loop converts reviewed production failures into regression examples, improves evaluation coverage, and prevents repeat failures through quality gates. The offline/online workflows in the target diagram have not yet been implemented.

## Security and limitations

- The backend is for local development and does not currently enforce authentication, authorization, or tenant isolation. Do not expose it to an untrusted network.
- PostgreSQL is bound to loopback in the local Docker command. Store credentials in an untracked `.env` file; use managed secrets and least-privilege database roles for production.
- Trace metadata is selectively returned, but evaluation reasons and any telemetry emitted by client applications still require review and redaction before production use.
- The prototype uses synchronous SDK evaluation and HTTP export. Retries, durable queues, batching, and background evaluation remain planned.
- The database stores latest results rather than immutable evaluation history. Schema migrations, connection pooling, pagination, retention, and date-range filters remain future work.
- The displayed sample scores are from a controlled demo, not a benchmark or evidence of production readiness. Current verification consists of local API and end-to-end smoke tests.

## Related project

- [Agent Quality SDK](https://github.com/konan1805/agent-quality-sdk) — reusable Python instrumentation, evaluation contracts, and trace export.

---

**Project status:** backend integration milestone completed locally. Frontend implementation is the next phase.
