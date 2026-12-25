# ERPNext 11-Modules & Multi-Repo Integration Map

ERPNext (`amjadnoor01/erpnext`) is the canonical source of ERP DocTypes, ledgers, hooks, and UI bundles with minimal custom code and maximum native integrations.

## Core 11 Operational Modules Mapped
| # | Module | GESuite Role | Native Hook / Integration |
| :--- | :--- | :--- | :--- |
| 1 | **Accounts** | OAB isolated books (`OMR`), 5% VAT (RD 121/2020), SME vs. CIT boundaries | `GL Entry`, `Payment Ledger Entry`, `payment_gateway_enabled` |
| 2 | **Selling** | `REV0` (`AQT`) & `REV1` (`GS-SELLING-OMR-EPC-VOL`) quotations & orders | Strictly firewalled from `sourcing.lead@greensol.me` (`R31`) |
| 3 | **Buying** | Blinded supplier RFQs, routed POs (`REV1`), supplier NDA tracking | Source-blinded purchasing views |
| 4 | **Stock** | Tower assemblies, sets inventory, batch/serial traceability | `Stock Ledger Entry`, Repost Item Valuation |
| 5 | **Manufacturing** | 9-tower fabrication routing & BOMs | `Work Order`, `BOM`, Plant Builder |
| 6 | **Projects** | `PROJ-9TOWERS` milestones, cost centers (`CC-CORE-ENG`, `cc:insulated-tuna`) | Cross-linked with GitHub Project #9 |
| 7 | **Quality Management** | `T-03` MTC & `T-06` Weld NDT hold gates | `Quality Inspection`, CI gate validation |
| 8 | **Subcontracting** | External fabrication & NDT partner workflows (`Velosi AIMS`, `Pak Marine`, `Cygnas UK`) | `Subcontracting Order` |
| 9 | **Assets** | Workshop & field inspection equipment depreciation | Native ERPNext Assets |
| 10 | **Regional & EDI** | Oman VAT/statutory localization & B2B document codes | `regional_overrides` in `erpnext/hooks.py`, `amjadnoor01/oman-data` schemas |
| 11 | **Integrations & API** | Plaid banking, `frappe/payments`, Telephony, `n8n` sync, `GatewayX` bridge | Typed REST API (`require_type_annotated_api_methods = True`), `GatewayX` `/api/health` |

## Frontend Surfaces
- **Desk & Portal:** Core ERPNext web assets (`yarn test:js` — 32 unit tests).
- **Banking SPA (`banking/`):** React 19 + Vite 8 + TypeScript + Tailwind 4 (`erpnext/public/banking/` & `erpnext/www/banking.html`).
- **Islands (`islands/`):** Vue 3 + Vite 8 micro-frontends + read-only report bridge up to today's books.
