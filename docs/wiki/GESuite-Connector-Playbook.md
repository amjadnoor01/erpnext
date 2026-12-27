# GESuite Connector & 8-Plane Operating Playbook (Rev 24.0)

**Entity:** Green Energy Solutions LLC (`CR 1488383`, `VATIN OM1100351063`, `JSRS OM114450`, `OCCI 1175205`, Muscat, Oman)  
**Canonical Hub:** GitHub App `6398358` (`gesuite`, Org `197535380`, User `197535712`) → `https://erp.greensol.me` (`v15.45.0`)  
**GCP Project:** `gesuite-cloud` (`445738163686`) · Legacy `gesuiteforward` Spark locked (`billingEnabled=False`)

## Single-Thread Command Surface

Do **not** scan the full repo tree on every turn. Read `gesuite-meta/phase23/llms-topology.txt` and invoke the unified CLI:

```bash
gesuite-gh-app/bin/gesuite status
gesuite-gh-app/bin/gesuite topology
gesuite-gh-app/bin/gesuite playbook
gesuite-gh-app/bin/gesuite catalog-validate
gesuite-gh-app/bin/gesuite rfq-monitor
gesuite-gh-app/bin/gesuite landed-cost
gesuite-gh-app/bin/gesuite ci-verify
```

## 8 Self-Trained Planes

1. **Buying / P2P** — `Request for Quotation` → `Supplier Quotation` intake → R31 bid-leveling → pre-PO gate/waiver.
2. **Selling / CRM / CLM** — `Lead` → `Opportunity` → `Quotation` (`OMR` 3dp, `5.0%` VAT, `"our Solution"`) → `TC-*` obligation tracker → `Sales Order`.
3. **Stock & Item Master** — L1–L4 laddered search, `Marine Pumps & Spares`, `bearing_housing_serial_required=1`, DHL + `10%` p.a. landed cost.
4. **Manufacturing & Subcontracting** — BOM/Work Orders, Free-Issue rods & plates (`MFG-UNIT-UAE-MMW-01`).
5. **Projects & WBS** — `PROJ-MOD-01`, `PROJ-9TOWERS` (14-task WBS), milestones.
6. **Quality & Assets** — `T-03` MTC & `T-06` Weld NDT holds, KYC/JSRS/VAT expiry flags.
7. **Accounting & Cash** — `Delivery Note` → `Sales Invoice` → `Payment Entry` → OAB recon (`OMR 77,336.950`, `0.000` var; Gate `12C`/`R32` gated).
8. **Control Plane** — GitHub App `6398358`, GitDiagram/GitWiki sync, Cloud Run R31-proxy, `R31_HITS=0` scrub.

## Hard Locks

- `R31_HITS=0` externally (always use `"our Solution"`).
- `R24` `BODY.PEEK[]` only; zero secret echoing.
- `frappe_docker-backend-1` — no blind restart (`bench clear-cache` only).
- **STOP LINE** on any outbound email or submitted commercial quote without explicit `[RECEIPT]` + `GO`.
