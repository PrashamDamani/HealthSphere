# HealthSphere — Next Work Plan

This plan is intentionally ordered by risk. Do not prioritise visual polish over data isolation, clinical safety, privacy, or operational reliability.

## P0 — Required before real patient information

1. **Security review:** independent penetration test; verify object ownership checks on every resource; test IDOR, broken access control, CSRF assumptions, token refresh/revocation, brute-force defenses, rate limiting, and admin access.
2. **Privacy and governance:** jurisdiction-specific legal review; documented lawful basis/consent, retention schedule, deletion and backup purge, data-subject request, breach response, processor contracts, and user notices.
3. **Encryption and key management:** field-level database encryption where justified; KMS/HSM-backed key storage; encryption key rotation and recovery; tested encrypted backups; never log health content, tokens, or reset links.
4. **Clinical safety:** clinician review of symptom prompts, urgency language, medication terminology, vital ranges, and user-facing safety warnings. No treatment recommendation or drug-interaction feature should be launched without a validated data source and clinical governance.
5. **Reliability:** PostgreSQL production migration strategy; backup/restore drills; monitoring; alerting; rate limits; error budgets; incident response; capacity and failure testing.
6. **Production delivery:** HTTPS, trusted proxy configuration, strict CORS, CSP/security headers, secure cookies if cookie auth is introduced, dependency scanning, container scanning, SBOM, secret scanning, and immutable release artifacts.

## P1 — Workflow completeness

1. Add end-to-end tests for signup, verification, resend, login, refresh, forgot/reset password, session revoke, and account deactivation.
2. Add API integration tests for all CRUD workflows and enforce owner/family access checks consistently.
3. Implement a verified support/feedback channel only after an actual service endpoint and privacy policy exist.
4. Complete user-visible error/loading/empty states and accessible labels, keyboard order, contrast, and screen-reader checks.
5. Ensure document upload limits are enforced at proxy, application, and storage layers; test malformed file, MIME mismatch, path traversal, oversized file, authorization, and key mismatch cases.
6. Implement robust file deletion and original-file export only with an explicit retention/security design.
7. Make notification channels explicit and opt-in; verify scheduling, retries, idempotency, unsubscribe/preferences, and delivery telemetry.

## P2 — Product extensions (only after validating demand)

1. Multi-account family invitations and shared access with granular, auditable permissions.
2. Calendar export or integration.
3. FHIR/CCDA interoperability after defining supported profiles and validating conformance.
4. Wearable integrations where supported APIs and user permissions are available.
5. Telehealth integration through a vetted provider, with appropriate consent and contracts.
6. Billing only after a real service model and support operation exist.

## Explicitly out of scope until clinically validated

AI diagnosis, autonomous triage, prescription recommendations, and unvalidated drug/allergy interaction checking. A generic LLM or scraped drug list is not an adequate safety system.

## Definition of done for a release

- All advertised buttons and routes perform real, tested operations; otherwise they are clearly marked unavailable or removed.
- Type, unit, timezone, ownership, validation, and authorization behaviour are tested end-to-end.
- Migrations run cleanly on an empty database and upgrade a supported prior version without data loss.
- Backup restoration and disaster recovery are demonstrated, not assumed.
- Security, privacy, legal, and clinical claims are backed by current evidence and formal sign-off.
- Release notes list what changed, what was tested, what remains unverified, and any required operator actions.
