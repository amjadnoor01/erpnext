# Runbook: Promote to Live (`PROMOTE_TO_LIVE.md`)

> **STATUS: GATED — DO NOT PROMOTE TO `erp.greensol.me` OR `Green-Energy-Solutions-LLC/GESuite` WITHOUT EXPLICIT CEO SIGN-OFF.**

## Mandatory Pre-Promotion Checklist
- [ ] **M1-Shadow-SSOT:** `amjadnoor01/GESuite-GH-ControlPlane` + GitHub Project #9 synced with `docs/gesuite/dashboard_state.json`.
- [ ] **M2-REV0-REV1-Lock:** `REV0` (`GES-QTN-2026-AQT-001`, `OMR 7,900.000` incl. 5% VAT) verified frozen; `REV1` (`GS-SELLING-OMR-EPC-VOL`, `CC-CORE-ENG`, `R31`) verified active.
- [ ] **M3-QA-Hold-Clearance:**
  - [ ] `T-03` (MTC verification on `PROJ-9TOWERS`) cleared & archived.
  - [ ] `T-06` (Weld NDT inspection clearance on `PROJ-9TOWERS`) cleared & archived.
- [ ] **M4-Books-Reconciled-Up-To-Today:** OAB `3119-739733-500` reconciled at `OMR 77,336.950` net (`0.000` variance); closed licence `L2200952` confirmed absent.
- [ ] **CI & Connector Checks Green:**
  - [ ] `gesuite-hq-guardrails.yml` passing (zero secret leaks, firewall rules intact, `GatewayX` + `oman-data` verified).
  - [ ] `deploy-and-verify.yml` passing (`yarn test:js`, `banking/` build, MariaDB smoke tests, `ghcr.io/amjadnoor01/erpnext:sha-<12char>` published).
- [ ] **Zero-Spend Cloud Guardrail:** Confirmed `$0.00` out-of-pocket (`0` idle Cloud Run / Cloud SQL).
- [ ] **M5-PROMOTE-TO-LIVE:** Written sign-off recorded by `ceo@greensol.me`.

## Rollback Procedure
1. Capture pre-migration backup (`bench --site erp.greensol.me backup --with-files`).
2. Pin previous immutable tag `ghcr.io/amjadnoor01/erpnext:sha-<previous>` and redeploy via `docker compose up -d`.
