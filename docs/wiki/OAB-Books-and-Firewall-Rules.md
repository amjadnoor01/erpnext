# OAB Books, Firewall Rules & Zero-Spend Guardrails

## Oman Arab Bank (OAB) Isolated Books
- **Account:** `3119-739733-500`
- **IBAN:** `OM580020003119739733500`
- **Reconciled Net Position:** `OMR 77,336.950`
- **Variance:** `0.000 OMR`
- **VAT Compliance:** `5%` VAT under Royal Decree `121/2020` (`VATIN OM1100351063`)
- **CIT Boundary:** Track SME vs. standard Corporate Income Tax thresholds in reporting.
- **Excluded Licence:** Closed licence `L2200952` is permanently excluded from active entity/site records.

## Mandatory Firewall & Compliance Rules
- **`Gate M1` & `MC-TSC/R32`:** Enforced in CI via `.github/workflows/gesuite-hq-guardrails.yml`.
- **`R31` Source-Blinding:** `sourcing.lead@greensol.me` has **zero** access to Selling DocTypes, client names, or selling prices.
- **External Email Staging (`staged-only`):** Automated workflows must never send external emails; all outbound communications are staged as drafts for `ceo@greensol.me` and `clientmanagement@greensol.me`.
- **Ring-Fenced Domains:** `cc:insulated-tuna` (commodity/maritime) and `amjadnoor01/gold-ai-trader` remain isolated from core EPC books.

## Cloud & Infrastructure `$0.00` Guardrail
- **Target Tier:** `us-central1` Always Free (`$10.24` credit buffer preserved).
- **Zero-Container Idle Rule:** `0` idle Cloud Run services, `0` idle Cloud SQL instances, `$0.00` out-of-pocket spend.
