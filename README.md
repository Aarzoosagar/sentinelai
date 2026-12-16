# SentinelAI

### AI-Powered AWS Cloud Security Auditor

SentinelAI connects to an AWS account with read-only credentials, audits core services, scores risk, maps findings to major compliance frameworks, explains them with AI, and generates executive, technical, and compliance reports. It combines a React frontend with a FastAPI backend, hybrid RAG retrieval, and a bounded, audit-scoped AI assistant.

<p align="center">

  **[Live Demo](http://13.63.129.188) · [GitHub Repository](https://github.com/Aarzoosagar/sentinelai) · [Architecture](ARCHITECTURE.md)**

</p>

> **SentinelAI never modifies AWS resources.** Every AWS API call made by the collectors is `Describe`/`Get`/`List`-class, and a runtime guard blocks any mutating call before it reaches the network. See [Read-only Enforcement](#read-only-enforcement).

---

## Table of Contents

- [Overview](#overview)
- [Key Highlights](#key-highlights)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Read-only Enforcement](#read-only-enforcement)
- [AI Capabilities](#ai-capabilities)
- [Live Deployment](#live-deployment)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [API](#api)
- [Running Tests](#running-tests)
- [Project Structure](#project-structure)
- [Deployment](#deployment)
- [AWS IAM Read-only Policy](#aws-iam-read-only-policy)
- [Future Improvements](#future-improvements)
- [Author](#author)

---

## Overview

SentinelAI audits an AWS account across **IAM, S3, EC2, CloudTrail, CloudWatch, Lambda, RDS, KMS, and Secrets Manager**, then turns raw configuration data into scored, explained, and compliance-mapped findings.

The application separates the React presentation layer from a layered backend (API routes, services, repositories), which keeps the codebase easier to maintain, test, and extend.

### Key Highlights

- **AWS security audit:** Nine read-only collectors covering the services listed above.
- **Risk engine:** A 0–100 risk score per finding (likelihood × business impact × exploitability) and a 0–100 overall Security Score per audit.
- **Compliance mapping:** CIS AWS Foundations, NIST CSF, ISO 27001, SOC 2, and AWS Well-Architected, with PASS / WARNING / FAIL per control.
- **AI explanations and remediation:** Per-finding explanations, Terraform / CloudFormation / AWS CLI remediation snippets, and executive, technical, and compliance summaries.
- **Grounded security chat:** Answers come strictly from the selected audit's findings, using hybrid RAG and a small set of read-only tools.
- **Reports:** PDF, CSV, and JSON across Executive, Technical, Compliance, Risk, and Audit History categories.
- **Dashboard:** Security score, findings by severity and service, score trend, and recent audits.
- **Authentication:** JWT access and refresh tokens with bcrypt password hashing.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, boto3 |
| Database | SQLite |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Frontend libraries | TanStack Query, React Router, Recharts |
| AI provider | Groq API (configurable model, streaming, retries, structured JSON output; verified with `openai/gpt-oss-20b`) |
| Retrieval | FastEmbed (`BAAI/bge-small-en-v1.5`), FAISS, BM25, Reciprocal Rank Fusion, ONNX cross-encoder reranking |
| Reports | ReportLab (PDF), CSV, JSON |
| Auth | JWT (access + refresh), bcrypt |
| Deployment | AWS EC2, Nginx, systemd |
| Version control | Git and GitHub |

---

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[React + Vite Frontend]
    B -->|HTTP /api/v1/*| C[FastAPI Backend]
    C --> D[Middleware: JWT auth, rate limiting, error handling]
    D --> E[API Routes]
    E --> F[Service Layer]
    F --> G[services/aws: read-only boto3 collectors]
    F --> H[services/risk: scoring and compliance mapping]
    F --> I[services/ai: Groq client, chat, agent]
    F --> J[services/reports: PDF / CSV / JSON]
    F --> K[Repository Layer]
    K --> L[(SQLite)]
    G -->|Describe / Get / List only| M[AWS Account]
    I --> N[Groq API]
```

### Architecture Overview

1. **Frontend:** React provides the dashboard, findings, compliance, reports, and chat interfaces.
2. **API layer:** The frontend calls FastAPI routes under `/api/v1/*`.
3. **Service layer:** Dedicated services handle AWS collection, risk scoring, AI features, and report generation.
4. **Repository layer:** All database access goes through repositories backed by SQLite.

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full design, including the ER diagram, API flow, and component hierarchy.

---

## Read-only Enforcement

Three independent layers ensure SentinelAI can never change your AWS account:

1. **Code convention:** Every collector in `services/aws/*.py` calls only `Describe*`, `Get*`, `List*`, `Head*`, or `Generate*` operations.
2. **Runtime guard:** `client_factory.py` attaches a botocore event handler to every client that raises `WriteOperationBlocked` before any non-read operation reaches the network.
3. **IAM policy boundary:** The credentials you provide should themselves grant only read permissions (see [AWS IAM Read-only Policy](#aws-iam-read-only-policy)), so a bug in the first two layers still cannot cause damage.

You can verify the guard directly:

```python
from app.services.aws.client_factory import _attach_read_only_guard, WriteOperationBlocked
import boto3

client = _attach_read_only_guard(boto3.client("s3", region_name="us-east-1"))
client.delete_bucket(Bucket="anything")  # raises WriteOperationBlocked before any network call
```

---

## AI Capabilities

### Hybrid RAG Retrieval

Chat retrieval is scoped to one authorized audit. FAISS semantic search and audit-local BM25 keyword search run in parallel, and their ranked results are merged with Reciprocal Rank Fusion (`sum(1 / (60 + rank))`). A bounded set of fused candidates is then reranked by an ONNX cross-encoder (`Xenova/ms-marco-MiniLM-L-6-v2`), and the top results are re-hydrated from canonical SQL before reaching Groq. Reranking can be disabled with `RAG_RERANK_ENABLED=false`.

### RAG Evaluation

A repeatable 20-query security fixture evaluates three stages: semantic FAISS, hybrid FAISS + BM25, and hybrid + reranking. Run it from `backend`:

```bash
python -m app.services.rag.evaluation --output rag_evaluation_report.json
```

Measured on the fixture with local FastEmbed models:

| System | Hit@1 | Hit@3 | Hit@5 | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---|---|---|---|---|---|---|
| FAISS | 0.850 | 1.000 | 1.000 | 0.733 | 0.967 | 1.000 | 0.917 |
| Hybrid | 0.900 | 0.950 | 1.000 | 0.783 | 0.875 | 0.958 | 0.929 |
| Hybrid + Reranking | 0.950 | 1.000 | 1.000 | 0.833 | 0.983 | 1.000 | 0.975 |

> These are fixture-specific retrieval metrics, not a general performance claim. Answer-level quality is intentionally not scored.

### Controlled Chat Tools

Security Chat can call seven read-only application tools: audit summary, filtered findings, one finding by ID, critical findings, findings by service, findings by CIS/NIST mapping, and affected resources. Every call is validated against an allowlist with strict Pydantic arguments, the audit ID comes only from the authenticated request context, and Groq is limited to three tool-call rounds. The model never receives database, filesystem, credential, shell, or arbitrary-query access.

### Agentic Security Investigation

`services/ai/agent` provides a bounded, deterministic investigation workflow (at most five steps): critical findings, finding details, affected resources, audit-scoped hybrid RAG, then grounded Groq synthesis. It is audit-scoped, tool-allowlisted, non-mutating, and evidence-grounded. Remediation is a recommendation only.

### AI Security Controls

SentinelAI applies layered defenses against prompt injection and unauthorized tool use. It does **not** claim prompt injection is solved.

- Retrieved findings are wrapped as untrusted data.
- Tool allowlists, argument validation, audit ownership, and call limits are enforced by application code, not the model.
- Obvious override, secret-exposure, SQL-like, and filesystem-path requests are rejected before model execution.
- Chat output is redacted for secret patterns and stripped of finding references not present in authorized data.
- Prompts and tools never include credentials, authorization headers, or database connection details.

### AI Observability

Local structured telemetry records safe metadata only: model, latency, response size, retries, RAG and reranking timings, and tool latency and result bounds, all tied to request, audit, and operation correlation IDs. Prompts, responses, tool arguments, credentials, and headers are not logged. This is development-friendly application telemetry, not production monitoring infrastructure.

---

## Live Deployment

The previous AWS EC2 deployment is no longer maintained. Use the
[free-hosting deployment guide](docs/DEPLOYMENT_FREE_HOSTING.md) for the
Vercel, Render, and Neon setup. No live URL is claimed until a deployment is
created and its endpoints are verified.

---

## Getting Started

Follow these steps to run the project locally.

### Prerequisites

- Python 3.12+
- Node.js 20+ and npm
- Git
- A Groq API key (for AI features)
- An AWS account with a read-only IAM role (only needed to run real audits; the app itself runs without one)

### 1. Clone the Repository

```bash
git clone https://github.com/Aarzoosagar/sentinelai.git
cd sentinelai
```

### 2. Set Up the Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then edit .env (see Environment Variables)
alembic upgrade head              # creates all tables
uvicorn app.main:app --reload --port 8000
```

The backend should be available at:

- API base: `http://localhost:8000`
- Health check: `http://localhost:8000/api/health`
- Interactive API documentation: `http://localhost:8000/api/docs`

### 3. Set Up the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to `http://localhost:8000`.

### 4. Verify the Backend

```bash
curl http://localhost:8000/api/health
```

Expected response:

```json
{"status": "ok", "service": "SentinelAI"}
```

---

## Environment Variables

All backend configuration lives in `backend/.env` (see `backend/.env.example` for the full template). Never commit real secrets.

| Variable | Purpose |
|---|---|
| `JWT_SECRET_KEY` | Signs access and refresh tokens. Generate with `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `CREDENTIALS_ENCRYPTION_KEY` | Fernet key that encrypts static AWS access keys at rest. Generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `DATABASE_URL` | Defaults to `sqlite:///./sentinelai.db` |
| `CORS_ORIGINS` | Comma-separated allowed origins (default `http://localhost:5173`) |
| `GROQ_API_KEY` | Required for all AI features |
| `GROQ_MODEL` | Default model; per-task overrides live in `app/core/config/groq_config.py` |
| `RATE_LIMIT_PER_MINUTE` | Default `60` |
| `RAG_SEMANTIC_CANDIDATE_K` | FAISS candidates per authorized audit (default `10`) |
| `RAG_KEYWORD_CANDIDATE_K` | BM25 candidates per authorized audit (default `10`) |
| `RAG_RERANK_CANDIDATE_K` | Maximum fused candidates sent to the cross-encoder (default `15`) |
| `RAG_FINAL_TOP_K` | Findings supplied to Groq after reranking (default `5`) |
| `RAG_RERANK_ENABLED` | Set to `false` to use fused ranking directly |
| `AI_OBSERVABILITY_ENABLED` / `AI_METRICS_ENABLED` | Default `true` |
| `AI_LOG_SENSITIVE_DATA` | Default `false` |

> The app refuses to start if `JWT_SECRET_KEY` or `CREDENTIALS_ENCRYPTION_KEY` are left as `change-me...` placeholders, by design.

---

## API

The backend exposes versioned REST endpoints under `/api/v1/*` (auth, aws, audit, findings, compliance, reports, chat, dashboard). Use the interactive docs at `/api/docs` to inspect all routes and schemas.

### Health Check

**Endpoint:** `GET /api/health`

```bash
curl http://localhost:8000/api/health
```

### Security Investigation

**Endpoint:** `POST /api/v1/audit/{audit_session_id}/investigate`

Requires authentication. Ownership of the audit is revalidated, and inaccessible audit IDs return the same not-found response as other audit routes.

```json
{ "question": "Investigate my highest-risk security issue." }
```

---

## Running Tests

Verify the read-only guard as shown in [Read-only Enforcement](#read-only-enforcement), and run the RAG evaluation as shown in [RAG Evaluation](#rag-evaluation).

---

## Project Structure

```text
sentinelai/
├── ARCHITECTURE.md
├── README.md
├── docs/
│   ├── iam-readonly-policy.json
│   ├── iam-trust-policy.json
│   └── screenshots/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # auth, aws, audit, findings, compliance, reports, chat, dashboard
│   │   ├── core/              # config, database, security (JWT/encryption)
│   │   ├── models/            # 9 SQLAlchemy tables
│   │   ├── schemas/           # Pydantic v2 request/response contracts
│   │   ├── repositories/      # DB access layer
│   │   ├── services/
│   │   │   ├── aws/           # 9 read-only collectors + client factory + orchestrator
│   │   │   ├── risk/          # scoring + compliance mapping
│   │   │   ├── ai/            # Groq client, explanations, chat, agent
│   │   │   └── reports/       # PDF / CSV / JSON generation
│   │   ├── middleware/        # JWT auth, rate limiting, exception handling
│   │   ├── prompts/           # AI prompt templates
│   │   └── main.py
│   ├── alembic/               # migrations
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── src/
        ├── components/        # Button, Card, Badge, Modal, Table, RiskIndicator, ...
        ├── layouts/           # AppShell, AuthLayout
        ├── features/          # dashboard, aws, audit, findings, compliance, reports, chat, settings
        ├── pages/             # Login, Register, Profile, 404
        ├── services/          # axios instance + per-domain API modules
        ├── store/             # auth context
        ├── routes/            # React Router config
        └── types/             # shared TS types mirroring backend schemas
```

---

## Deployment

The supported deployment target is documented in
[docs/DEPLOYMENT_FREE_HOSTING.md](docs/DEPLOYMENT_FREE_HOSTING.md):

- **Frontend:** Vercel Hobby
- **Backend:** Render Free
- **Database:** Neon Free PostgreSQL

The following AWS EC2 details are historical:

- **Backend:** FastAPI + Uvicorn managed by systemd
- **Reverse proxy:** Nginx
- **Frontend:** Vite production build served through Nginx
- **Database:** SQLite
- **AI provider:** Groq API (`GROQ_MODEL=openai/gpt-oss-20b`)
- **AWS access:** AssumeRole with a dedicated read-only IAM role
- **Secrets:** Kept in the server-side `.env` file and excluded from Git

Production health checks:

```bash
curl -i http://127.0.0.1/api/health
sudo systemctl status sentinelai --no-pager
```

The repository intentionally ignores `.env` files, virtual environments, frontend dependencies and build output, local SQLite databases, RAG/model caches, and generated reports and logs.

---

## AWS IAM Read-only Policy

SentinelAI supports two ways to connect an AWS account. AssumeRole is recommended because it needs no long-lived secrets.

### Option A: AssumeRole (recommended)

1. Create an IAM role in the target account using `docs/iam-trust-policy.json` (fill in your SentinelAI deployment account ID and choose your own External ID).
2. Attach `docs/iam-readonly-policy.json`, which is scoped to the exact read-only API calls the collectors make (35 actions across 11 services; `Resource: "*"` is required because these are account-wide Describe/List/Get calls).
3. In the "Connect AWS Account" form, provide the role ARN and your External ID.

### Option B: Static access keys (fallback)

Create an IAM user with the same permissions policy and enter the access key in the app. Keys are encrypted (Fernet/AES) before storage and are never returned by any API response.

---

## Future Improvements

These are possible future enhancements, not claims about currently implemented features.

- Additional AWS services: VPC Flow Logs, GuardDuty, Config, WAF, ACM
- Scheduled or recurring audits with diffing between runs
- Slack and email notifications for new critical findings
- Multi-account / AWS Organizations support with an org-wide dashboard
- Role-based access control for team accounts
- Frontend code-splitting (currently a single ~880KB bundle)
- Terraform module for one-click read-only role provisioning

---

## Author

**Aarzoo Sagar**

- GitHub: [@Aarzoosagar](https://github.com/Aarzoosagar)
- Project: [SentinelAI](https://github.com/Aarzoosagar/sentinelai)

---

## License

No license is specified in this README. Check the repository for an existing license before adding one.
