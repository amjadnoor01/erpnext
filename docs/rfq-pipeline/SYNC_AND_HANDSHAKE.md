# ERPNext 1–11 Sync Binding & Co-Piloted Verification Handshake

- **Entity:** Green Energy Solutions LLC (`CR 1488383` · `VATIN OM1100351063` · `JSRS OM114450` · `OCCI 1175205`)
- **Outbound:** `ceo@greensol.me` | **CC:** `clientmanagement@greensol.me` | **Currency:** `OMR` (3 dp) | **VAT:** `5.0%`
- **Brand Palette:** Navy `#0b2545` / `#071324` · Gold `#c59b27` / `#d4af37` · Bilingual EN/AR (`حلول الطاقة الخضراء ش.م.م`)

## 1. Repository & Org-Side Gaps (Exact Boundaries)

- **`amjadnoor01/erpnext`:** PR #1 (`ci/unlock-actions-deployment` → `develop`) **MERGED** at `fc963a7b1` (`2026-12-25T23:30:36Z`, head `536b4ecf1`).
  - `GESuite v4.4 HQ Guardrails & Cross-Repo Verification` (`51864539351`): **PASS**.
  - `Server (Mariadb)` (`51864539289`) & `Build and Release Docker Image` (`51864539333`): **IN_PROGRESS**.
  - `Deploy & Verify (Frontend + Backend)` (`51864539288`): **FAIL** on `Build & Verify Banking SPA (React 19 + Vite 8)` (`Backend Validation & Connector Checks` **PASS**).
- **`amjadnoor01/GESuite-GH-ControlPlane`:** PR #7 & PR #8 merged per operator handoff; outside current VM GitHub App integration scope (`GraphQL: Resource not accessible by integration`). Drop-in mirror of `config/helper-agent.rfq-to-cash.json`, `config/regional-index-bands.json`, `scripts/gen_benchmark_svg.py`, and `.github/workflows/rfq-index-chart.yml` is staged on `feat/rfq-helper-agent-graph`.
- **`Green-Energy-Solutions-LLC/GESuite`:** `HTTP 404` from this VM. Documented Org-side deployment gaps to configure in Org Settings:
  - Present: `FIREBASE_SERVICE_ACCOUNT_GREENSOL_55191`, `GESUITE_MCP_TOKEN`.
  - Missing: `GCP_HOST`, `GCP_USER`, `GCP_SSH_KEY`, and GitHub Pages source = `GitHub Actions` (currently disabled).
- **`GESuite` (`gesuite-cloud` / `445738163686`):** Canonical cloud plane (`billingEnabled=False` locked). Legacy `gesuiteforward` (`436981257125`) is `RETIRED_UNLINKED_SPARK_LOCKED` (zero Blaze upgrade, zero ERPNext DB credentials).

## 2. Co-Piloted Verification Handshake (Readiness Checklist)

### (a) ERPNext 1–11 Module Records, Reports & Print Formats
Verify in authenticated Desk on `https://erp.greensol.me`:
1. Accounting (`Sales Invoice`, `Purchase Invoice`, `Payment Entry`) — VAT 5.0% summary & Statement Summary (EN/AR)
2. Buying (`Request for Quotation`, `Supplier Quotation`, `Purchase Order`) — PO Blinded
3. Selling (`Quotation`, `Sales Order`, `Delivery Note`) — Quote Summary (Navy/Gold, OMR 3dp, `"our Solution"`)
4. Stock (`Item`, `Warehouse`, `Stock Entry`, `Bin`) — Dispatch Note
5. Assets (`Asset`, `Asset Category`, `Asset Movement`) — Asset Tag Sheet
6. Projects (`Project`, `Task`, `Timesheet`) — Milestone Brief
7. CRM (`Lead`, `Opportunity`, `Customer`) — Account Brief (CC `clientmanagement@greensol.me`)
8. Manufacturing (`BOM`, `Work Order`, `Job Card`) — Job Card Summary
9. Quality Management (`Quality Inspection`, `Quality Inspection Template`) — COC Summary / three-block MAS
10. HR & Payroll (`Employee`, `Attendance`, `Salary Slip`) — Roster Brief (aggregate counts only)
11. Subcontracting (`Subcontracting Order`, `Subcontracting Receipt`) — Work Scope Brief

### (b) Workflow & Run Logs
- `amjadnoor01/erpnext` (`develop` @ `fc963a7b1`): `51864539351` (HQ Guardrails PASS), `51864539289` (MariaDB), `51864539333` (Docker), `51864539288` (Deploy & Verify).
- `rfq-index-chart.yml`: executes `scripts/gen_benchmark_svg.py`, R31 check, artifact upload (`oman-gcc-benchmark-svg`), and automated PR creation.

### (c) Live DOM Checklist (Co-Piloted Local Browser Session)
- **Unauthenticated (Verified):** `/` (`HTTP 200`), `/client-rfq-intake/new` (`HTTP 200`), `/project` (`HTTP 403`), `/api/resource/Print%20Format` (`HTTP 403`), `/api/method/frappe.utils.change_log.get_versions` (`HTTP 403`).
- **Authenticated Desk (Co-Piloted Local Session Required):**
  - [ ] `Quotation` — Navy `#0b2545` / Gold `#c59b27`, EN/AR header, CR/VATIN/JSRS block, OMR 3dp, VAT 5.0%, zero clipping
  - [ ] `Request for Quotation` — blinded technical spec table, zero upstream buyer/margin leakage
  - [ ] `Sales Invoice` — Oman VAT invoice (`OM1100351063`), remittance details, exact OMR 3dp totals
  - [ ] `Purchase Order` — controlled internal PO layout, delivery coordinates, approval sign-off
