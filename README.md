# SentinelAI — AI-Powered AWS Cloud Security Auditor

<p align="center">
  <strong>Audit. Detect. Understand. Secure.</strong>
</p>

<p align="center">
  An AI-powered AWS security auditing platform that discovers cloud misconfigurations, evaluates risk, maps findings to compliance frameworks, and generates evidence-grounded security insights.
</p>

<p align="center">
  <a href="https://sentinelai-phi.vercel.app">Live Demo</a> ·
  <a href="https://github.com/Aarzoosagar/sentinelai">GitHub Repository</a> ·
  <a href="https://sentinelai-0zex.onrender.com/api/docs">API Documentation</a> ·
  <a href="ARCHITECTURE.md">Architecture</a>
</p>

---

## Overview

SentinelAI is an AI-powered AWS Cloud Security Auditor designed to help developers and security teams identify cloud security risks, understand their impact, and prioritize remediation.

It connects to AWS using read-only credentials, collects security configuration data across core AWS services, evaluates findings using a risk-scoring engine, and maps them to established compliance frameworks.

Its AI layer combines hybrid Retrieval-Augmented Generation (RAG), cross-encoder reranking, controlled application tools, and Groq-powered reasoning to provide contextual explanations and security investigations grounded in actual audit evidence.

**Security principle: SentinelAI is read-only by design.** It does not modify AWS resources or execute remediation actions.

## Live Application

| Component | URL |
|---|---|
| Frontend | https://sentinelai-phi.vercel.app |
| Backend API | https://sentinelai-0zex.onrender.com |
| API Health | https://sentinelai-0zex.onrender.com/api/health |
| Interactive API Docs | https://sentinelai-0zex.onrender.com/api/docs |
| Source Code | https://github.com/Aarzoosagar/sentinelai |

The application uses Vercel for frontend hosting, Render for the FastAPI backend, and Neon PostgreSQL for hosted database persistence.

> **Free-tier hosting note:** The backend may experience cold starts after periods of inactivity. Availability and response times depend on the hosting provider's free-tier limits.

## Key Features

### 1. AWS Security Auditing

Collects security configuration data from nine AWS service areas:

- IAM
- S3
- EC2
- CloudTrail
- CloudWatch
- Lambda
- RDS
- KMS
- Secrets Manager

The collectors inspect AWS configuration and identify potential security weaknesses.

### 2. Risk Scoring Engine

Each finding receives a risk score based on:

- Likelihood
- Business impact
- Exploitability

The platform provides:

- Individual finding risk scores (0–100)
- Overall security score per audit
- Severity classification
- Findings grouped by AWS service
- Prioritized security recommendations

### 3. Compliance Mapping

Maps security findings to established security and compliance frameworks:

- CIS AWS Foundations Benchmark
- NIST Cybersecurity Framework
- ISO 27001
- SOC 2
- AWS Well-Architected Framework

Compliance controls are represented using PASS, WARNING, and FAIL statuses.

### 4. AI-Powered Security Explanations

Uses Groq-powered language models to generate:

- Finding explanations
- Security impact analysis
- Recommended remediation steps
- Terraform examples
- CloudFormation examples
- AWS CLI remediation snippets
- Executive and technical summaries

Remediation is advisory only. SentinelAI does not execute these actions against AWS.

### 5. Hybrid RAG Security Assistant

SentinelAI implements a multi-stage retrieval pipeline:

1. Semantic retrieval using FAISS and FastEmbed.
2. Keyword retrieval using BM25.
3. Reciprocal Rank Fusion (RRF).
4. ONNX cross-encoder reranking.
5. Canonical SQL re-validation and hydration.
6. Grounded response generation using Groq.

The assistant is scoped to the authenticated user's selected audit, helping ensure that responses are based on authorized security findings.

### 6. Controlled Agentic Security Investigation

The investigation workflow combines deterministic application logic, read-only tools, hybrid retrieval, and AI synthesis.

It follows a bounded investigation process:

1. Identify critical findings.
2. Retrieve relevant finding details.
3. Identify affected resources.
4. Retrieve supporting audit evidence.
5. Generate a grounded investigation summary.

The workflow is limited to five steps and does not provide arbitrary database, filesystem, shell, or AWS mutation access to the model.

### 7. Security Dashboard

Provides an overview of:

- Overall security score
- Findings by severity
- Findings by AWS service
- Historical score trends
- Recent audit activity

### 8. Reports and Exports

Generates reports in:

- PDF
- CSV
- JSON

Supported report categories include Executive, Technical, Compliance, Risk, and Audit History.

### 9. Authentication and Account Security

- JWT access and refresh tokens
- Password hashing using bcrypt
- Authenticated API access
- Encrypted storage of static AWS credentials
- Audit ownership validation

---

## System Architecture

```text
                 USER
                  |
                  v
        React + TypeScript Frontend
             (Vercel)
                  |
                  v
          FastAPI REST API
              (Render)
                  |
          +-------+--------+
          |                |
          v                v
     Authentication    Application Services
          |                |
          |         +------+-------+
          |         |              |
          |         v              v
          |     AWS Auditing    AI Services
          |         |              |
          |         v              v
          |    AWS Collectors   Hybrid RAG
          |         |              |
          |         v              v
          |     Risk Engine    Groq LLM
          |         |
          +---------+
                  |
                  v
           Repository Layer
                  |
                  v
          Neon PostgreSQL
```

### Architecture Principles

- Separation of API, service, and repository layers.
- Audit-scoped data retrieval.
- Validated Pydantic request and response schemas.
- Centralized authentication and authorization.
- Controlled AI tool execution.
- Database-backed persistence.
- Read-only AWS collection.

See [ARCHITECTURE.md](ARCHITECTURE.md) for more implementation details.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI |
| ORM and Migrations | SQLAlchemy 2.0, Alembic |
| Frontend | React 18, TypeScript, Vite |
| Styling | Tailwind CSS |
| Frontend State | TanStack Query, React Context |
| Routing | React Router |
| Database | SQLite (local), PostgreSQL (hosted) |
| AWS Integration | boto3 |
| AI Provider | Groq API |
| Embeddings | FastEmbed, BAAI/bge-small-en-v1.5 |
| Vector Search | FAISS |
| Keyword Search | BM25 |
| Reranking | ONNX cross-encoder |
| Authentication | JWT, bcrypt |
| Encryption | Fernet |
| Reporting | ReportLab, CSV, JSON |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| Hosted Database | Neon PostgreSQL |
| Version Control | Git, GitHub |

---

## Read-Only AWS Security Design

SentinelAI uses multiple layers of protection to prevent unintended changes to an AWS account.

**1. Read-only collector operations**

AWS collectors use read-oriented API operations such as Describe, Get, List, Head, and Generate.

**2. Runtime write-operation guard**

A botocore event handler blocks disallowed mutating API operations before they reach the AWS network.

**3. IAM permission boundary**

Users should provide credentials or an IAM role that grants only the permissions required for read-only auditing.

**4. Credential protection**

Static AWS credentials are encrypted before being stored and are not returned in API responses.

**Recommended connection method:** AWS IAM AssumeRole with a dedicated read-only IAM role.

See:

- [IAM Read-only Policy](docs/iam-readonly-policy.json)
- [IAM Trust Policy](docs/iam-trust-policy.json)

---

## AI Retrieval Evaluation

The hybrid RAG pipeline was evaluated using a repeatable 20-query security fixture.

| Retrieval System | Hit@1 | Hit@3 | Hit@5 | MRR |
|---|---:|---:|---:|---:|
| FAISS | 0.850 | 1.000 | 1.000 | 0.917 |
| Hybrid (FAISS + BM25) | 0.900 | 0.950 | 1.000 | 0.929 |
| Hybrid + Reranking | **0.950** | **1.000** | **1.000** | **0.975** |

The evaluation demonstrates improved ranking quality on this specific fixture after hybrid retrieval and reranking.

These are fixture-specific retrieval metrics, not general production performance guarantees or answer-level quality measurements.

Run the evaluation from the backend directory:

```bash
python -m app.services.rag.evaluation --output rag_evaluation_report.json
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20+
- npm
- Git
- Groq API key for AI functionality
- AWS account and read-only IAM permissions for real audits

### 1. Clone the Repository

```bash
git clone https://github.com/Aarzoosagar/sentinelai.git

cd sentinelai
```

### 2. Set Up the Backend

```bash
cd backend

python -m venv venv
```

Activate the environment:

**Windows PowerShell**

```powershell
venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

```bash
cp .env.example .env
```

On Windows, you can also copy the file manually.

Configure the required environment variables before starting the application.

Run database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/api/docs
```

### 3. Set Up the Frontend

Open another terminal:

```bash
cd frontend

npm install
```

Create a local environment file if needed:

```bash
cp .env.example .env.local
```

For local development, the Vite configuration proxies API requests to the local backend. Leave the production API URL unset unless you intentionally want to override that behavior.

Start the frontend:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

### 4. Verify the Backend

```bash
curl http://localhost:8000/api/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "SentinelAI"
}
```

---

## Environment Variables

### Backend

Configure these values in `backend/.env`.

| Variable | Purpose |
|---|---|
| `APP_ENV` | Application environment |
| `DEBUG` | Debug mode |
| `DATABASE_URL` | Database connection URL |
| `JWT_SECRET_KEY` | JWT signing secret |
| `CREDENTIALS_ENCRYPTION_KEY` | Fernet encryption key |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `GROQ_API_KEY` | Groq API authentication |
| `GROQ_MODEL` | Language model selection |
| `RATE_LIMIT_PER_MINUTE` | API rate limiting |
| `RAG_SEMANTIC_CANDIDATE_K` | Semantic retrieval candidate count |
| `RAG_KEYWORD_CANDIDATE_K` | Keyword retrieval candidate count |
| `RAG_RERANK_CANDIDATE_K` | Reranking candidate limit |
| `RAG_FINAL_TOP_K` | Final retrieved findings |
| `RAG_RERANK_ENABLED` | Enable or disable reranking |

Generate secure keys:

JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Fernet encryption key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Never commit real API keys, database credentials, JWT secrets, or encryption keys.

### Frontend

Configure the following variable in the Vercel Production environment:

```env
VITE_API_BASE_URL=https://sentinelai-0zex.onrender.com
```

For local development, the Vite proxy can be used instead.

---

## API Overview

The backend exposes versioned REST APIs under:

```text
/api/v1/
```

Main API areas:

| API Area | Purpose |
|---|---|
| Authentication | Registration, login, token refresh, user profile |
| AWS | AWS account connection and resource information |
| Audit | Start and retrieve security audits |
| Findings | Security findings and details |
| Compliance | Frameworks and compliance controls |
| Reports | Report generation and downloads |
| Chat | Audit-scoped security assistant |
| Dashboard | Security score and audit statistics |
| Investigation | Bounded AI-assisted security investigation |

Explore the complete API schemas and available endpoints:

[Open Interactive API Documentation](https://sentinelai-0zex.onrender.com/api/docs)

---

## Running Tests

Run backend tests from the backend directory:

```bash
pytest
```

Run frontend lint:

```bash
cd frontend
npm run lint
```

Build the frontend:

```bash
npm run build
```

Run the RAG evaluation:

```bash
cd backend
python -m app.services.rag.evaluation --output rag_evaluation_report.json
```

---

## Project Structure

```text
sentinelai/
│
├── ARCHITECTURE.md
├── README.md
│
├── docs/
│   ├── iam-readonly-policy.json
│   ├── iam-trust-policy.json
│   └── screenshots/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── aws/
│   │   │   ├── risk/
│   │   │   ├── ai/
│   │   │   └── reports/
│   │   ├── middleware/
│   │   ├── prompts/
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── components/
    │   ├── layouts/
    │   ├── features/
    │   ├── pages/
    │   ├── services/
    │   ├── store/
    │   ├── routes/
    │   └── types/
    │
    ├── vercel.json
    ├── package.json
    └── .env.example
```

---

## Deployment Architecture

The current hosted setup uses:

| Component | Platform | Responsibility |
|---|---|---|
| Frontend | Vercel | React application and SPA routing |
| Backend | Render | FastAPI application and API endpoints |
| Database | Neon | Hosted PostgreSQL persistence |
| AI | Groq | Language model inference |
| AWS | User's AWS account | Read-only security data collection |

### Deployment Notes

- The frontend communicates with the backend using `VITE_API_BASE_URL`.
- The backend must allow the frontend's production origin through `CORS_ORIGINS`.
- Database migrations run before the backend starts.
- Production secrets must be configured in the hosting provider's environment settings.
- Free-tier hosting can have cold starts, resource limitations, and ephemeral local storage.

This deployment is intended as a hosted demonstration and portfolio project, not as a claim of production-grade availability or enterprise SLA.

---

## Security Considerations

- Never use AWS AdministratorAccess for SentinelAI.
- Prefer dedicated read-only IAM roles.
- Never commit `.env` files or credentials.
- Keep encryption and JWT keys private.
- Use HTTPS for deployed services.
- Review AWS permissions before connecting an account.
- AI-generated remediation must be reviewed before being applied manually.

SentinelAI is designed to support security analysis. It does not replace a professional cloud security assessment or AWS's own security controls.

---

## Roadmap

Potential future enhancements:

- Scheduled and recurring audits.
- Audit-to-audit configuration drift detection.
- AWS Organizations and multi-account support.
- GuardDuty, WAF, ACM, and additional AWS integrations.
- Security notifications through Slack and email.
- Team-based access control.
- More comprehensive RAG answer evaluation.
- Frontend code splitting and performance optimization.
- Terraform-based IAM role provisioning.

These are planned improvements, not currently implemented capabilities.

---

## Author

**Aarzoo Sagar**

AI / ML Engineer · Backend & AI Systems

- GitHub: [@Aarzoosagar](https://github.com/Aarzoosagar)
- Project: [SentinelAI](https://github.com/Aarzoosagar/sentinelai)

---

## License

No license is currently specified. All rights remain with the repository owner unless a license is added to the repository.

---

<p align="center">
  <strong>Built with a security-first mindset.</strong>
</p>

<p align="center">
  SentinelAI — Making AWS security insights more accessible through AI.
</p>
