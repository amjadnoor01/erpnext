# REV0 vs. REV1 Commercial Governance & Deviation Record

## REV0 — Frozen Baseline (`rev:0-frozen`)
- **Customer:** `AQT` (`CUST-AQT-001`)
- **Quotation:** `GES-QTN-2026-AQT-001`
- **Scope:** 3 towers / 80 sets
- **Locked Value:** `OMR 7,900.000` (inclusive of 5% VAT under RD 121/2020)
- **Rule:** Immutable baseline. No retroactive edits to `REV0` quantities, unit rates, or terms.

## REV1 — Commercial Lock & Routed-PO Deviation (`rev:1-deviation`)
- **Project:** `PROJ-9TOWERS` — Dhofar II Wind IPP, CEEC / SEPEC (9 towers: Wave 1 `T#1–T#3` 64 sets + Wave 2 `T#4–T#8, T#7A` 144 sets = **208 complete sets**, `13,960.64 kg`)
- **Quotation / Offer / MAS / PO:** `SAL-QTN-2026-00037` (`QTN-2026-SEPEC-9T-R0`, `MAS-2026-SEPEC-9T-R0`, `PUR-ORD-2026-00037`, Drawing `DH-CE-TL-DW-001-03 Rev A`)
- **Commercial Lock (Strictly Lump-Sum):** **`OMR 18,900.000`** incl. 5% VAT (`OMR 18,000.000` net + `OMR 900.000` VAT; no individual unit/per-tower rates)
- **Payment Terms & Exclusions:** 90-Day PDC post KYC Onboarding & Credit Approval; zero LDs/penalties/back-charges; excludes `GS-EXCL-STIRRUP` and `GS-EXCL-CIVIL`.
- **Commercial Structure:** Routed-PO deviation under price list `GS-SELLING-OMR-EPC-VOL`
- **Cost Center:** `CC-CORE-ENG` (`cc:core-eng`)
- **Controls:**
  - Default NDA & **R31 source-blinding** (`firewall:r31`) enforced at all times.
  - `sourcing.lead@greensol.me` is strictly blinded from Selling, client names, and selling prices.
  - External emails are **never auto-sent** (`staged-only`); drafts are staged for `ceo@greensol.me` and `clientmanagement@greensol.me`.

## Active QA Holds (`qa-hold` — Milestone `M3-QA-Hold-Clearance`)
| Hold ID | Project | Verification Requirement | Status |
| :--- | :--- | :--- | :--- |
| **`T-03`** | `PROJ-9TOWERS` | Material Test Certificate (MTC) verification | **HOLD** |
| **`T-06`** | `PROJ-9TOWERS` | Weld NDT inspection clearance | **HOLD** |

Both `T-03` and `T-06` must be cleared and signed off before `M5-PROMOTE-TO-LIVE`.
