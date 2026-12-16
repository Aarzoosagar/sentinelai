# SentinelAI free-hosting deployment

This deployment is suitable for a public demo or staging environment, not an
enterprise production workload. It uses:

- **Frontend:** Vercel Hobby
- **Backend:** Render Free Web Service
- **Database:** Neon Free PostgreSQL
- **AI:** Existing Groq integration

Neon is used instead of Render Free Postgres because Render documents that its
Free Postgres databases expire after 30 days. Neon Free currently provides
PostgreSQL with 1 GB storage per project, 100 CU-hours per month, 5 GB public
network transfer per project, and scale-to-zero after five minutes of
inactivity. Treat these as development/demo limits and re-check provider terms
before deployment.

## 1. Create the database

1. Create a Neon Free project and database named `sentinelai`.
2. Copy the pooled or direct PostgreSQL connection string.
3. Keep the connection string private. It belongs only in Render's environment
   variables, never in Vercel or the repository.

The backend accepts `postgres://`, `postgresql://`, and
`postgresql+psycopg://` forms and normalizes them to the Psycopg SQLAlchemy
dialect. URL-encoded usernames and passwords are preserved.

## 2. Create the Render backend

1. In Render, choose **New → Web Service** and connect the GitHub repository.
2. Select branch `deployment/free-hosting`.
3. Set:
   - Root directory: `backend`
   - Runtime: Python
   - Plan: Free
   - Build command: `pip install -r requirements.txt`
   - Start command: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/api/health`
4. Add the variables below.

`render.yaml` contains the same service settings and can be used as a
Blueprint, but secrets and the database URL must still be entered privately.

## 3. Render environment variables

Required:

```text
APP_ENV=production
DEBUG=false
DATABASE_URL=postgresql://...
JWT_SECRET_KEY=<random value of at least 32 characters>
CREDENTIALS_ENCRYPTION_KEY=<Fernet.generate_key() value>
CORS_ORIGINS=https://<your-vercel-project>.vercel.app
GROQ_API_KEY=<Groq key>
```

Recommended free-tier tuning:

```text
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=0
DATABASE_POOL_RECYCLE_SECONDS=300
RAG_INDEX_DIR=/tmp/sentinelai/rag
FASTEMBED_CACHE_DIR=/tmp/sentinelai/models
SENTINELAI_REPORTS_DIR=/tmp/sentinelai/reports
RAG_RERANK_ENABLED=true
```

Generate secrets locally without printing them into shell history where
possible. The Fernet key must be a valid 32-byte URL-safe Base64 key.

## 4. Run and verify the backend

The Render start command runs `alembic upgrade head` before Uvicorn. It does
not call `Base.metadata.create_all()` in production.

Expected checks:

```text
GET https://<render-service>.onrender.com/api/health
200 {"status":"ok","service":"SentinelAI"}
```

Interactive API documentation:

```text
https://<render-service>.onrender.com/api/docs
```

If deployment fails, inspect Render logs for:

- invalid `CREDENTIALS_ENCRYPTION_KEY`
- missing `DATABASE_URL`
- rejected production CORS origins
- failed `alembic upgrade head`
- missing `GROQ_API_KEY`

## 5. Create the Vercel frontend

1. Import the same GitHub repository into Vercel.
2. Set the project root directory to `frontend`.
3. Use:
   - Framework preset: Vite
   - Build command: `npm run build`
   - Output directory: `dist`
4. Set this build-time environment variable:

```text
VITE_API_BASE_URL=https://<render-service>.onrender.com
```

`frontend/vercel.json` rewrites browser routes to `index.html` for React
Router. Do not put backend secrets or AWS credentials in Vercel variables.

After the first Vercel deploy, add the final Vercel URL to Render's
`CORS_ORIGINS`, then redeploy the backend.

## 6. Authentication and reports

All API calls use the configured Axios base URL. Refresh requests use the same
Axios instance and therefore the same backend origin.

Report downloads use an authenticated Axios request and create a browser Blob;
they do not put JWTs in query strings or URLs.

Generated report bytes are also persisted in PostgreSQL. The local report file
is retained for local development and backwards compatibility, but production
downloads fall back to database content if Render has restarted and erased the
ephemeral file.

## 7. Free-tier limitations

- Render Free web services spin down after inactivity and may take about a
  minute to wake.
- Render Free filesystems are ephemeral. FAISS indexes and model caches may be
  deleted; the application rebuilds FAISS indexes from canonical SQL findings
  when needed.
- FastEmbed and ONNX models may need to download again after a restart.
- FastAPI `BackgroundTasks` are process-local. A restart interrupts an audit;
  startup marks queued/running audits as failed instead of presenting them as
  successful.
- Neon Free can scale to zero and has fixed monthly compute, storage, and
  transfer limits.
- There is no durable object storage for arbitrary uploads in this free
  architecture. SentinelAI currently has no user-upload endpoint.
- Free-tier providers do not provide enterprise availability, backups, or
  guaranteed uptime. Export or back up important demo data manually.

## 8. Safe smoke test

Use a temporary test account and a non-production AWS account with the
read-only policy from `docs/iam-readonly-policy.json`.

1. Open the Vercel URL.
2. Register and log in.
3. Confirm a protected request succeeds.
4. Confirm an expired access token triggers refresh.
5. Connect an AWS account using read-only credentials or AssumeRole.
6. Run an audit and wait for its status.
7. Open findings and AI chat.
8. Generate PDF, CSV, and JSON reports.
9. Download each report while authenticated.
10. Request `/api/health` directly from the Render URL.

Do not use production AWS credentials or production database data for this
smoke test.
