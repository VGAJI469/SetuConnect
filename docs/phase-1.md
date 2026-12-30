# Slide 1 — Logical application model

SetuConnect coordinates a fictional food-business application.

1. The citizen enters business details in Next.js.
2. FastAPI validates the form and presents department-specific fields for consent.
3. After approval, shop registration and food licensing become eligible independently.
4. Trade licensing waits for shop approval.
5. Adapters translate approved fields into each mock department's JSON shape.
6. PostgreSQL stores the application, consent snapshot, pending work, receipts, demo invoices and audit events.
7. The tracking page displays progress and activity. Pending work is retried by the application worker.

The mock departments and fees are illustrative. Departments retain their own decision rules. No real government submissions or payments occur.

---

# Slide 2 — Status and API context

Application states are `DRAFT`, `AWAITING_CONSENT`, `SUBMITTED`, `IN_PROGRESS` and `COMPLETED`.

Department states used by the prototype are `WAITING`, `RETRY_PENDING` and `APPROVED`.

| Method | Path | Purpose |
|---|---|---|
| POST | /applications | Create a draft with a unique business reference and form |
| PUT | /applications/{id} | Edit a draft and clear previous consent |
| GET | /applications/{id}/consent-preview | Return fields grouped by recipient |
| POST | /applications/{id}/consent | Record approval of the exact preview |
| POST | /applications/{id}/submit | Begin or return the existing workflow |
| GET | /applications/{id} | Read current status and demo invoices |
| GET | /applications/{id}/audit | Read activity history |
| POST | /mock/{department}/applications | Return a mock receipt for a submitted application |

Missing fields return 422. Duplicate business references return 409. Repeated submission returns the existing application. Unavailable mock departments remain pending.
