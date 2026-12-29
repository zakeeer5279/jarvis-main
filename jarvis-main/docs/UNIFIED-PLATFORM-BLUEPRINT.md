# J.A.R.V.I.S. Unified Platform — Implementation Blueprint

## Product definition
One product, one dashboard, one shared orchestration engine, two permission-separated operating modes:
- Personal: user-authorized web research, browser workflows, productivity, personal files, and Windows desktop actions.
- Enterprise: company-approved data analysis and reporting inside a tenant-controlled environment.
The selected mode changes identity scope, policy, data plane, and available tools. It does not create a second application or duplicate the orchestration engine.

## Target architecture
Dashboard (web/PWA: sign-in, mode switch, chat/voice, task timeline, data workspace, approval center)
-> FastAPI API gateway (authentication, tenant resolver, policy enforcement, tasks, approvals, audit, file service)
-> Shared orchestration core (intent planner, cloud-model adapter, tool registry, workflow executor, memory/context, approval gate)
-> Personal capability plane (Playwright browser, web research, user-approved desktop bridge, email/calendar adapters, job/profile workflows, n8n)
-> Enterprise capability plane (CSV/XLSX ingestion, validation, profiling, cleaning proposals, SQL/EDA/KPIs, charts, reports, approved BI connectors)
-> PostgreSQL + private object storage + audit logs.

## Deployment model
- Personal: Vercel frontend; persistent cloud FastAPI service and worker on Render or equivalent; managed PostgreSQL and private object storage. Optional Windows bridge for local PC actions. If a task needs the local PC, it must be awake and connected.
- Enterprise: deploy the same versioned application into each customer's approved cloud, private cloud, or on-prem environment. Each customer deployment gets its own database, storage, secrets, model allowlist, and network policy.
- Never send Enterprise files to the Personal cloud backend. Enforce this server-side, not through a UI toggle.
- Cloud model strategy: provider adapter with approved provider allowlist, tenant-level secret references, quotas, redaction rules, timeout/retry behavior, and usage tracking. Confidential deployments use only company-approved providers.

## Technology baseline
- Frontend: preserve current HTML/CSS/JS dashboard initially; progressively modularize. Three.js is optional decoration, never a dependency for core flows.
- API: Python 3.12, FastAPI, Pydantic.
- Jobs: Redis queue or PostgreSQL-backed jobs for MVP; SSE/WebSockets for progress.
- Data: PostgreSQL; Supabase can support Personal/dev, with customer-controlled DB for Enterprise.
- Files: private object storage, expiring signed download URLs, file validation and malware scanning where available.
- Analytics: pandas, NumPy, SciPy, scikit-learn, DuckDB, SQLAlchemy, Plotly, openpyxl, ReportLab, python-pptx.
- Browser: Playwright with isolated contexts and explicit domain allowlists.
- Automation: n8n through authenticated webhooks/API; n8n is not the authorization layer.
- Quality: pytest, API contract tests, Playwright UI tests, Ruff, type checks, dependency/secret scanning, GitHub Actions.

## Core records
User, Organization, Membership, Role, Session, Workspace, PolicyProfile, Task, TaskStep, ToolInvocation, TaskEvent, ApprovalRequest, ApprovalDecision, UploadedFile, Dataset, DataProfile, Transformation, AnalysisRun, Chart, Report, ExportArtifact, ModelProvider, ModelUsage, AuditEvent, IntegrationConnection, SecretReference.

## Security invariants
1. Personal tasks only access Personal context, credentials, storage, and tools.
2. Enterprise tasks require valid organization membership and role; every query/object is tenant-scoped.
3. Server derives tenant and mode from authenticated session/task; never trust a client-supplied tenant ID.
4. Enterprise denies Personal browser sessions, personal email, personal file paths, and unapproved model providers by default.
5. Every tool call is capability-scoped and re-authorized immediately before execution.
6. Sending, publishing, applying, purchasing, deleting, modifying source data, external sharing, and database writes require explicit approval.
7. Uploaded source files are immutable; transformations create derived datasets with lineage and reproducible logs.
8. Secrets live in managed secret stores or environment references, never Git, browser storage, or prompts.
9. Use TLS, secure cookies, CSRF protection, rate limits, request-size/file checks, and short-lived signed URLs.
10. Audit actor, mode, tenant, action, resource, decision, and timestamp without logging secrets or raw confidential content.

## Ten-step delivery plan

### 1. Baseline and safety
Preserve the current desktop assistant and dashboard. Establish branch/PR workflow, regression tests, dependency inventory, secret scan, CI, and baseline documentation.

### 2. Backend foundation
Add a new FastAPI application alongside existing code. Add health/readiness endpoints, typed schemas, structured logs, configuration validation, and API versioning. Keep the desktop bridge independent.

### 3. Identity, tenants, and mode policies
Add authentication, profiles, organization membership, RBAC, tenant-scoped access, and policy profiles. Add one dashboard mode switch and enforce permissions on the server. Test cross-tenant denial.

### 4. Shared orchestration and cloud models
Add planner, cloud-model provider interface, tool registry, context service, durable task state, queue/worker, task events, retries, timeouts, idempotency, and usage limits. Integrate one cloud provider first.

### 5. Approval and audit center
Persist expiring, single-use approval requests and immutable audit events. Implement queued, planning, awaiting approval, running, completed, failed, cancelled, and needs-review states. Centralize authorization immediately before every tool execution.

### 6. Enterprise data analyst MVP
Securely upload CSV/XLSX; validate size, format, encoding, sheets, columns, and formulas. Profile data; detect missing values, duplicates, invalid types, and outliers. Propose cleaning steps; preserve originals and require approval before applying transformations. Support descriptive statistics, trends, comparisons, segmentation, correlations, KPIs, and evidence-backed anomaly explanations.

### 7. Enterprise visualization and reporting
Build interactive Plotly charts and dashboards. Generate PDF, Excel, and PowerPoint reports with methodology, assumptions, lineage, limitations, and source references. Add Power BI/Tableau connectors only when licenses, APIs, and permissions are available. Test with synthetic data first.

### 8. Personal agent capabilities
Add Playwright browser automation, web research, approved integrations, and optional Windows bridge. Build LinkedIn/Naukri profile review and job comparison as read-only analysis first. Draft changes and applications; require approval before publishing or submitting. Add n8n via signed, scoped webhooks.

### 9. Deployment and observability
Deploy frontend to Vercel and Personal API/worker to a persistent service. Create Docker Compose local development. Provide Enterprise deployment package for customer cloud/private cloud/on-prem with isolated secrets, DB, storage, model policy, backups, and network rules. Add monitoring, cost tracking, backups, restore drills, and health checks.

### 10. Hardening, acceptance, and release
Run unit, integration, browser, load, security, and tenant-isolation tests. Demonstrate Personal browser task with approval and Enterprise CSV-to-insight-to-report with approval. Verify Enterprise data never reaches Personal tools/storage/providers. Publish operator/user guides, threat model, deployment runbooks, rollback plan, and release checklist. Production release requires acceptance tests and reviewed PR.

## First vertical slice
1. FastAPI app factory and health endpoint.
2. PostgreSQL migrations for users, tasks, task events, approvals, and audit events.
3. Authentication/session integration.
4. Mode-aware task creation and tenant resolution.
5. One cloud model adapter.
6. Safe read-only tool registry and central policy check.
7. Persistent task progress in dashboard.
8. Approval request and single-use decision flow.
9. End-to-end tests for both modes and cross-tenant denial.
10. Then add file analysis and browser automation.

## Acceptance criteria
- One dashboard and orchestration core serve both modes.
- Mode and tenant isolation are backend-enforced.
- Every task has durable status, progress, and audit history.
- Sensitive tools cannot run without valid approval.
- Enterprise uploads remain private and source files are never silently overwritten.
- Reports are reproducible from analysis configuration and input references.
- Personal cloud tasks continue when the laptop is off; Windows-local tasks clearly report when the PC bridge is unavailable.
- Existing desktop commands and dashboard behavior continue to pass regression tests.
