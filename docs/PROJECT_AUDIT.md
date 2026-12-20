# HealthSphere — Repository Audit

**Audit scope:** Source package supplied as `HS-1(2).zip` and edits made in this delivery.  
**Product direction:** Web-first health information organiser.

## Architecture found

The supplied source was a React/TypeScript + Vite frontend with a FastAPI backend, SQLAlchemy models, PostgreSQL/SQLite configuration, Dockerfiles, and a docker-compose stack. The archive also contained an older standalone HTML/CSS/JavaScript prototype, an optional C++ sample, environment/configuration artifacts, local bytecode/cache files, and outdated audit/install notes. Those duplicate or generated items were removed from the final source package to leave one clear application architecture.

## Defects corrected in this pass

- Removed the duplicate React Router mount and corrected the protected route nesting.
- Replaced the broken tab component with a context-backed controlled/uncontrolled tabs implementation.
- Corrected document upload/download frontend/backend route contracts and added authenticated download handling. Added persisted document date/provider/confidentiality metadata, SHA-256 content checksums, writable API aliases, and an OCR error field backed by extraction metadata; corrected the document status SQL filter to use the stored OCR status column.
- Replaced hard-coded dashboard sample health data with account-specific API data.
- Corrected profile read/update mapping between `User` and its related `UserProfile` model.
- Corrected the session listing response type and added a current-session indicator.
- Corrected settings/security API paths and removed UI controls for unsupported 2FA.
- Corrected remember-me storage so non-persistent sessions use session storage, with legacy token storage migration.
- Corrected the data-export UI/API contract and removed the fake asynchronous export-job UI.
- Aligned wellness log, vaccination, preventive screening, and vital-sign API fields with the database models; repaired date filtering, update mapping, status persistence, and response aliases.
- Added a migration for typed/timestamped wellness entries, multiple entries per family member per day, and persisted vaccination/screening statuses.
- Added the missing prescription item read/update/soft-delete endpoints, persisted refill counts, and rebuilt the prescription form around fields actually stored by the API; removed the false pharmacy-refill success action.
- Replaced generated appointment times with slots returned by the saved doctor schedule; added weekly availability management to the doctor list, including visit length and interval settings. The appointment API now independently checks doctor status, telehealth support, saved weekly hours, effective dates, day-wide or schedule-specific exceptions, slot alignment, visit duration, and existing booking overlaps before accepting or rescheduling a booking. Calendar-date fields are aligned with the database, invalid schedule windows are rejected, and offset-aware appointment times are rejected rather than mixed with local wall-clock schedules.
- Corrected the booking date to use the user's local calendar date and aligned doctor/family-profile IDs with the numeric IDs returned by the API.
- Removed unused frontend API calls to single-item endpoints that are not implemented, rather than exposing non-working routes in the client service.
- Replaced unsupported privacy/security/compliance claims in the landing and help pages with explicit implementation limits.
- Removed inert support, article download, feedback, and social-link controls that were not connected to a service.
- Corrected the Nginx `/health/live` and `/health/ready` path forwarding and made the forwarded client IP header non-spoofable by replacing client-supplied XFF chains with the address seen by Nginx.
- Added an Alembic migration step before the backend process starts in Docker; previously a fresh database could be healthy at TCP level while having no schema tables.
- Removed synthetic local email addresses from JWT creation; registration, login, and refresh now require and use the real account email.
- Added production configuration checks for distinct secrets, encryption enabled, email verification, SMTP configuration, explicit HTTPS CORS origins, and HTTPS frontend links.

## Current capabilities (source-level)

The codebase includes account/authentication flows, owner-managed household profiles, medical records, medication records and adherence, doctors and appointments, encrypted file storage and optional OCR, wellness tracking, symptom prompts, emergency information records, notifications, audit records, and structured JSON export.

These are source-level observations, not proof that every workflow has passed runtime, integration, browser, security, or clinical validation.

## Important remaining limits

- No independent security, privacy, penetration, accessibility, or clinical validation has been performed as part of this package edit.
- No healthcare regulatory certification is claimed.
- No clinically validated drug/allergy interaction engine or AI diagnosis is provided.
- SOS records do not equal delivered SMS/push alerts or emergency dispatch.
- No video telehealth, clinic scheduling integration, calendar sync, wearable data integration, paid plans, or 2FA workflow is available.
- Household profiles are managed under one owner account; separate invitations and fully implemented shared-account permission workflows are not delivered in the UI.
- The structured JSON export does not contain original uploaded file bytes. The account deactivation endpoint is a soft-delete action, not guaranteed permanent erasure.
- Application-level file encryption depends on a stable, backed-up `STORAGE_ENCRYPTION_KEY`; database health records are not field-level encrypted.
- Docker production deployment requires valid secrets, a real SMTP sender, a real domain, HTTPS, backups, monitoring, and an operational privacy/security plan.

## Verification performed / not performed

The source was checked with the frontend TypeScript compiler, ESLint (zero reported issues), and Python bytecode compilation in the editing environment. Relevant wellness, appointment-availability, and document metadata migrations and endpoint mappings were reviewed at source level. A clean frontend production build could not be completed: the provided dependency cache is not usable on this Linux host (`vite` is not executable as unpacked, and invoking it directly fails because `@rollup/rollup-linux-x64-gnu` is absent); the environment could not reach the npm registry to restore platform-specific optional dependencies. A clean `npm ci` inside the supplied Docker build is the intended install path, but Docker is unavailable here. Frontend automated tests are not present in the supplied source tree. Backend test execution was attempted with the backend package path configured but blocked at test startup because `passlib` is not installed in the editing environment. Full Docker/PostgreSQL migration execution, API integration tests, email delivery, file encryption/decryption round trips, OCR execution, browser workflows, and external security review remain unverified.

## Release classification

**Improved source package / development candidate. Not a production-certified healthcare application.**
