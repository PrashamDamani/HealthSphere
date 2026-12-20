# HealthSphere

HealthSphere is a **web-first health information organiser** built with React, TypeScript, FastAPI, SQLAlchemy, and PostgreSQL. It keeps household health profiles, medical information, medication records, appointments, documents, wellness logs, and selected emergency information in one place.

> **Important:** This is a software project, not a certified healthcare service or a medical device. It has not completed independent security, privacy, clinical, accessibility, or regulatory validation. Do not use it with real patient information or for diagnosis, medication decisions, emergency dispatch, or treatment until the required professional reviews and production controls are completed.

## What is in this repository

- `frontend/` — React 18 + TypeScript + Vite single-page website.
- `backend/` — FastAPI API, SQLAlchemy models, authentication, authorisation, document storage, and background notifications.
- `backend/alembic/` — database schema migrations.
- `docker-compose.yml` — PostgreSQL, API, and Nginx-served frontend.
- `.env.example` — configuration template containing placeholders only.

## Implemented areas

- Account registration, sign-in, email verification, password reset, profile management, and session revocation.
- Household profiles managed by one account owner.
- Medical history, conditions, allergies, immunisations, and procedures.
- Medication records, schedules, and adherence entries.
- Doctor directory and appointment records.
- Document upload/download with file-type validation and application-level encryption at rest when enabled; optional OCR requires server-side tools.
- Timestamped wellness logs (with multiple entries per day), vital signs, vaccination records with manually maintained dates/statuses, and preventive screening history.
- Prescription records with owner-scoped read/update/delete operations and stored refill counts; no pharmacy refill integration is implied.
- Rule-based symptom prompts, notifications, emergency contacts/Medical ID/SOS event records, audit activity, and structured JSON export.

The implementation has important limitations. Email-dependent account flows need a working SMTP configuration. OCR needs Tesseract and Poppler. Web-push is disabled unless configured. Emergency records do not deliver verified emergency alerts. Feature availability must be checked against the actual deployed configuration.

## Not implemented or not validated

This source version does **not** provide verified drug-interaction or allergy-interaction checking, AI diagnosis, telehealth video, clinic booking integration, calendar/wearable integrations, paid subscriptions, separate family-member invitations, 2FA, verified SMS/push SOS delivery, emergency dispatch, FHIR/CCDA exchange, or complete permanent data erasure. The data export is a structured JSON export and does not include the original uploaded file bytes. Database fields are not encrypted individually. There is no claim of HIPAA, GDPR, DPDP, SOC 2, or ISO 27001 certification.

## Quick start with Docker Compose

### 1. Prerequisites

- Docker Engine / Docker Desktop with the Compose plugin.
- A working SMTP account for production email verification and password recovery.
- A domain with HTTPS termination before exposing this application publicly.

### 2. Configure environment

Copy `.env.example` to `.env` in the repository root. Replace every `REPLACE_*` value with a unique secret. The supplied template defaults to local development (`ENVIRONMENT=development`) and disables email verification so the stack can be tried without an SMTP account. Do not expose this configuration to the public internet. Generate values with:

```bash
openssl rand -hex 32
```

Use a hex value for `POSTGRES_PASSWORD` because the compose file embeds it in a PostgreSQL connection URL. Use **different** random values for `SECRET_KEY` and `STORAGE_ENCRYPTION_KEY`. Never commit `.env` or send it in a ZIP.

With email verification disabled, SMTP can remain blank for local testing, but password-reset and notification emails will not be delivered. This configuration is for local development only.

For production, explicitly change `ENVIRONMENT=production` and keep `DEBUG=false`; use explicit HTTPS values for `CORS_ORIGINS` and `FRONTEND_URL`, configure a verified SMTP sender and credentials, and use separate strong random secrets. The backend intentionally fails fast when required production settings are missing or insecure.

### 3. Start the stack

```bash
docker compose up --build -d
```

The backend container applies the Alembic migrations before starting FastAPI. The frontend is served by Nginx and proxies `/api` requests to the backend.

Open:

- Website: `http://localhost:8080` (or your configured `APP_PORT`).
- API health: `http://localhost:8080/health`.
- API health/readiness endpoints: `/health/live` and `/health/ready`.

API documentation is enabled only when `DEBUG=true`, at `/docs` on the backend. It is not exposed by the frontend proxy as a public production documentation site.

### 4. Stop the stack

```bash
docker compose down
```

To remove the database and uploaded files as well, you would need to remove the Docker volumes. **That permanently deletes data**:

```bash
docker compose down -v
```

Do not run the second command against a deployment containing data you need.

## Local development without Docker

1. Install Python 3.12+, Node.js 20+, and PostgreSQL (or use SQLite for local experimentation).
2. Create and activate a Python virtual environment in `backend/`.
3. Install `requirements-dev.txt`.
4. Configure `backend/.env` with a local `DATABASE_URL`, unique `SECRET_KEY`, a separate `STORAGE_ENCRYPTION_KEY`, `ENVIRONMENT=development`, `DEBUG=true`, and `FRONTEND_URL=http://localhost:5173`.
5. Apply migrations from `backend/`:

   ```bash
   alembic upgrade head
   ```

6. Start the API from `backend/`:

   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

7. In `frontend/`, install dependencies using `npm ci`, then run `npm run dev`. Set `VITE_API_URL=http://127.0.0.1:8000/api` in the frontend environment if using the Vite development server, and add `http://localhost:5173` to backend `CORS_ORIGINS`.

## Checks

Frontend type check:

```bash
cd frontend
npx tsc --noEmit
```

Frontend production build:

```bash
cd frontend
npm ci
npm run build
```

Backend syntax check:

```bash
cd backend
python -m compileall -q app tests
```

Backend tests (install development dependencies first):

```bash
cd backend
pytest -q
```

The wellness, doctor-availability, and document-metadata schema migrations are applied by `alembic upgrade head` or automatically by the backend Docker startup command. Existing deployments must run the migrations before using the updated wellness, appointment, and document APIs. Static checks do not replace running the application against PostgreSQL, testing the UI in supported browsers, or conducting security/clinical review.

## Security and operational checklist before any real deployment

- Complete an independent application and infrastructure security assessment, including authorisation and IDOR testing for every family-owned resource.
- Complete privacy/legal review for the jurisdictions and users involved; define consent, retention, deletion, backup, incident response, and data-subject request procedures.
- Review clinical content and any symptom/urgency language with qualified clinicians. Keep diagnosis and treatment decisions outside the application.
- Configure and test HTTPS, secure headers, trusted proxy handling, database backups, restore drills, log retention, monitoring, and alerting.
- Configure SMTP with SPF/DKIM/DMARC and verify every account recovery/email flow end-to-end.
- Test uploads, encryption key lifecycle/rotation, download authorisation, OCR isolation, file deletion, and storage backup/restore.
- Add end-to-end tests for registration, verification, login, token refresh, session revocation, profile updates, family isolation, uploads/downloads, exports, and deactivation.
- Confirm all displayed features work in the final deployed environment. Do not imply security certification or clinical validation without independent evidence.

## License

No license is included in this source package. Add a license file before redistributing the project publicly.
