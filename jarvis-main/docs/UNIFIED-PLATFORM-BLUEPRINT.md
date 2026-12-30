# Unified J.A.R.V.I.S. Platform — Implementation Blueprint

**Status:** Architecture baseline and repository audit  
**Branch:** `feature/unified-jarvis-platform-v1`  
**Baseline:** `main` at `8554fce369aa728bc8bd8f546fa6d1288fc7ef4e`

## 1. Product definition

J.A.R.V.I.S. is one application, one dashboard, one identity/session model, and one shared orchestration engine. It exposes two selectable operating modes:

- **Personal Agent:** broad, user-authorized web research and browser/computer workflows, personal productivity, profile/job-search assistance, and approved automations.
- **Enterprise Analyst:** governed data ingestion, data quality, analysis, visualization, reporting, and approved enterprise integrations.

The mode selector changes policy, available tools, data access, model routing, retention, and audit requirements. It does not launch a second product or a separate agent.

## 2. Deployment and model decisions

- Support both cloud and company-controlled/on-prem deployments from the same codebase and container images.
- Use cloud model providers through a provider adapter, with configurable model/provider selection and timeouts.
- Enterprise cloud inference is allowed only through a company-approved provider, tenant, contract, and data-processing policy. Sensitive datasets must not be sent to a general consumer endpoint. If policy prohibits external inference, the enterprise deployment must use a company-approved private inference gateway or a local model adapter as a deployment exception.
- Personal mode may use configured cloud models and approved browser/search integrations.
- Keep model credentials server-side; never expose keys in browser JavaScript or commit secrets.

## 3. Target architecture

```text
Web dashboard / Desktop shell / Mobile browser
                  |
             API Gateway
                  |
    Authentication + Tenant Context
                  |
       Shared Jarvis Orchestrator
     /          |           |       \
Intent       Planner     Policy   Approval
Router       + Context   Engine   Center
                  |
              Tool Registry
       /          |            \
Personal tools  Enterprise    Shared safe
(browser,       data tools     utilities
search, apps)   (files, SQL,
                analytics)
       \          |            /
          Provider Adapter
          (approved cloud LLM)
                  |
     Audit, telemetry, task history
                  |
  PostgreSQL + object storage + queues
```

Deployment profiles:
1. **Personal cloud:** Vercel-hosted dashboard plus secured API/worker on a VPS; browser automation runs in an isolated worker with an authenticated user profile and explicit permissions.
2. **Personal desktop companion:** existing Windows Python assistant remains available for local OS actions. It connects to the same API contract; it is not the cloud backend.
3. **Enterprise cloud:** tenant-isolated deployment in a company-approved cloud account/network with approved identity, storage, model gateway and audit controls.
4. **Enterprise on-prem:** same containers deployed inside company infrastructure; outbound network and model access are controlled by company policy.

Vercel is appropriate for the web frontend and lightweight serverless endpoints, not for the persistent Windows desktop bridge or long-running Python worker. A VPS can run persistent services, but it is not automatically suitable for confidential enterprise data.

## 4. Shared platform services

- **Identity:** user sessions, organization/tenant membership, roles and scoped permissions.
- **Mode and policy manager:** explicit mode selection; server-side policy enforcement on every request and tool call.
- **Orchestrator:** classify intent, create a plan, select permitted tools, execute steps, capture outputs and report status.
- **Task lifecycle:** queued, planning, awaiting approval, running, completed, failed, cancelled, needs review.
- **Approval service:** one-time, expiring approval records bound to user, tenant, task, action and exact parameters.
- **Tool registry:** typed schemas, allowlists, risk levels, required scopes and execution adapters.
- **Model gateway:** cloud provider abstraction, token/time budgets, retry rules, redaction policy and provider observability.
- **Audit trail:** actor, tenant, selected mode, prompt/task metadata, tool calls, approvals, data lineage and result references. Avoid logging secrets or raw sensitive rows.
- **Storage:** PostgreSQL for application metadata; private object storage for uploads and exports; per-tenant access boundaries and retention policies.
- **Observability:** structured logs, metrics, traces, health checks and error reporting.

## 5. Personal Agent scope

1. Web search and source-grounded research.
2. Browser navigation through Playwright in a controlled worker; user-authenticated sessions or OAuth, never password collection.
3. Read and summarize permitted webpages, documents and user-provided files.
4. LinkedIn profile review: headline, About, experience, skills, education and certifications; compare with a target role and suggest edits in a review screen. Publishing changes requires fresh approval.
5. Naukri/job search: discover and compare roles, explain match evidence and gaps; submitting applications or sending messages requires explicit approval.
6. Productivity: drafts, reminders, calendar/email integrations where connected, and task summaries.
7. n8n integration through authenticated webhooks/API when the user supplies and configures an n8n instance. n8n is an integration, not a mandatory ChatGPT plugin.
8. Local Windows actions remain in the desktop companion and are allowlisted; no arbitrary shell execution.

## 6. Enterprise Analyst scope

- Upload CSV/XLSX and connect only approved data sources.
- Ingest with file limits, malware/type checks, tenant ownership, schema profiling and immutable source snapshots.
- Validate row counts, column types, missingness, duplicates, invalid values, outliers, key uniqueness and referential integrity.
- Propose cleaning and transformation steps with before/after previews; never silently overwrite source files.
- Run reproducible SQL/Python analyses: descriptive statistics, trends, period comparisons, cohorts, segmentation, correlations, KPI calculations and anomaly detection.
- Generate charts, dashboard views, findings, caveats, methodology and recommendations tied to evidence.
- Export approved reports to PDF, XLSX and PPTX.
- Support Power BI/Tableau only through licensed, authorized APIs and user/company credentials.
- Maintain data lineage, query/code versions, source references, assumptions, row counts and reproducible run metadata.
- Human review is required before publishing reports, sharing externally, writing back to source systems, or changing governed data.

## 7. Security requirements

- Enforce tenant isolation at API, database, storage and background-worker layers.
- RBAC/ABAC permissions and least-privilege service credentials.
- Enterprise data cannot flow into Personal mode, personal memory, or unapproved model/tool providers.
- Encrypt transport and stored data; use managed secrets; rotate tokens.
- Apply request size limits, file scanning, rate limits, CSRF/CORS protections and secure session cookies.
- Browser workers use isolated profiles, domain allowlists and per-task permissions.
- Require approval for sending messages, publishing, job applications, purchases, deletion, database writes, external sharing and privileged system actions.
- Approvals must be specific, single-use, expiring and recorded.
- Provide tenant-level retention, export and deletion controls.

## 8. Repository audit — current state

The repository was read through the connected GitHub account. The existing code is a useful prototype, not yet the complete unified platform.

### Existing assets to preserve

- `jarvis-main/jarvis.py`: Windows voice assistant and local command handling.
- `jarvis-main/agent/engine.py`: Ollama-based planner with a small allowlisted tool set.
- `jarvis-main/dashboard/server.py`: Python standard-library HTTP bridge, local status endpoint, chat/approval/action endpoints, remote bearer-token/CORS configuration.
- `jarvis-main/dashboard/`: local dashboard UI.
- `jarvis-main/web/`: static holographic web dashboard, chat, voice capture and remote-agent connection UI.
- `jarvis-main/REMOTE-ACCESS.md`: private Tailscale Serve setup instructions.
- `jarvis-main/tests/test_smoke.py`: offline smoke tests.
- Root README explains that the project source is nested under `jarvis-main/`.

### Gaps confirmed from source review

- No unified Personal/Enterprise mode manager or tenant-aware identity layer.
- No cloud model provider adapter; current agent planner calls local Ollama directly.
- No FastAPI/API service, database schema, queue/worker, object storage, or tenant-aware persistence.
- No CSV/XLSX ingestion, data profiling, cleaning proposal, analysis pipeline, charting or report export.
- No enterprise RBAC, audit/lineage model or governed data-source connectors.
- Browser actions currently open allowlisted websites; the agent README explicitly says it does not inspect webpages, fill forms, send messages or submit job applications.
- Current approval is an in-memory pending-action dictionary and is not durable across process restarts.
- Dashboard's remote connection depends on a running Windows PC and Tailscale; this is not an always-on cloud agent.
- Current static dashboard has no package manifest/build system. Vercel should serve the frontend separately from persistent Python workers.
- Existing docs describe local-first Ollama; they must be updated carefully as the target moves to cloud-model routing.

### Audit cautions

- Repository metadata reports public visibility. Do not place credentials, customer/company datasets or private operational records in this repository.
- A source-code review is not a runtime test. Existing smoke tests and remote connection have not been executed in this audit.
- The README's stated local-only description and the server's remote bearer-token/CORS implementation should be reconciled and security-tested before broad use.
- No production-readiness or security certification is implied by this blueprint.

## 9. Ten implementation stages

### Stage 1 — Baseline, safety and CI
- Keep the existing Windows assistant and dashboard operational.
- Add branch-based development, automated Python tests, lint/type checks, dependency scanning and secret scanning.
- Add API contract tests for the existing remote bridge; document local versus remote trust boundaries.
- Establish environment-specific configuration and a safe secrets template.

**Exit criteria:** current smoke tests pass; CI runs on pull requests; no secrets committed; baseline behavior documented.

### Stage 2 — Unified application shell and mode selector
- Refine the existing holographic dashboard without replacing its visual identity.
- Add Personal Agent / Enterprise Analyst selector, task center, approvals center, activity history and settings.
- Add accessible responsive layout, keyboard navigation and clear disconnected/error states.

**Exit criteria:** one dashboard can switch modes; server confirms selected mode and never trusts a client-only mode flag.

### Stage 3 — API, identity and tenancy
- Introduce a versioned Python API service (FastAPI) while retaining the current bridge behind a compatibility adapter.
- Add authentication, organizations, memberships, roles, tenant-scoped data models and session lifecycle.
- Define migrations and API schemas.

**Exit criteria:** authenticated users can only access their own tenant's records; automated isolation tests pass.

### Stage 4 — Shared orchestrator and cloud model gateway
- Implement intent classification, task planning, tool registry, provider adapter, context handling and structured task states.
- Add configured cloud model providers, quotas, timeout/retry behavior and provider failover.
- Keep enterprise provider selection and data egress under organization policy.

**Exit criteria:** both modes use the same orchestrator while receiving different server-enforced tools and policies.

### Stage 5 — Approval, audit and policy engine
- Replace in-memory approvals with durable, expiring, one-use approval records.
- Add risk classifications, exact-parameter confirmation, audit events, cancellation and replay protection.
- Enforce data boundaries before any model or tool call.

**Exit criteria:** sensitive actions cannot execute without a matching approved request; audit events are queryable.

### Stage 6 — Personal Agent tools
- Add web search, controlled Playwright browser sessions, file/document reading and profile/job-search assistance.
- Implement LinkedIn/Naukri read-only review first; add edits and submissions only behind explicit approval and supported site/API rules.
- Add optional email/calendar and n8n adapters.

**Exit criteria:** source-grounded browser results, safe session handling, approvals for external side effects, and integration tests.

### Stage 7 — Enterprise data ingestion and quality
- Add CSV/XLSX upload, private object storage, file validation, schema profiling, data quality checks and immutable source versions.
- Add cleaning proposals, preview/diff and user-approved derived datasets.
- Add SQL query execution with read-only defaults and resource limits.

**Exit criteria:** reproducible ingestion and profiling; source data remains unchanged; tenant isolation tests pass.

### Stage 8 — Analytics, visualization and reports
- Add Pandas/NumPy/SciPy/scikit-learn analytics, KPI definitions, anomaly detection and evidence-backed insights.
- Add interactive charts and dashboard cards.
- Export PDF/XLSX/PPTX with methodology, assumptions, caveats and lineage.
- Add Power BI/Tableau adapters only where licensed and authorized.

**Exit criteria:** sample datasets produce reproducible analyses and exportable reports with traceable sources.

### Stage 9 — Integrations, deployment profiles and operations
- Package services with Docker Compose and production container images.
- Deploy frontend to Vercel; deploy persistent personal API/workers to a secured VPS or managed container platform.
- Provide enterprise cloud and on-prem deployment profiles, private networking, backup/restore, monitoring and incident procedures.
- Add approved connectors for identity, storage, email, calendar, collaboration and BI.

**Exit criteria:** staging deployments pass health, security, backup and end-to-end smoke checks in each supported profile.

### Stage 10 — End-to-end acceptance and release
- Run end-to-end tests for Personal and Enterprise workflows, multi-user isolation, permissions, approvals, model/provider failures and recovery.
- Conduct security review and load testing; document known limitations.
- Produce installation guides, admin guide, user guide, API docs, runbooks and release notes.
- Release only after acceptance criteria and rollback plan are signed off.

**Exit criteria:** repeatable release process, tested rollback, and verified workflows for both modes.

## 10. Initial delivery order

Build the smallest vertical slice first:
1. Keep the current dashboard and local assistant working.
2. Add the mode-aware task envelope and server-side policy checks.
3. Add the API and durable task/approval records.
4. Deliver an Enterprise Analyst CSV/XLSX upload → profiling → chart → PDF report workflow.
5. Deliver a Personal Agent browser research workflow.
6. Add integrations and deployment profiles incrementally.

Every implementation change must be isolated, tested, reviewed, and merged through a pull request. Do not rewrite `jarvis.py`, `dashboard/server.py`, or the existing frontend wholesale.
