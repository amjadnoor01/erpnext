# Oman / GCC Benchmark Envelope (R31-Blinded)

- **Entity:** Green Energy Solutions LLC · **As of:** `2026-12-26` · **Currency:** `OMR` (3 dp) · **VAT:** `5.0%`
- **Blinding:** Regional market bands only — zero supplier costs, OEM names, or raw GL rows.

![Oman / GCC Benchmark Index Bands](./benchmark-bands.svg)

| Category | Low (OMR) | Mid (OMR) | High (OMR) | GES Ref (OMR) |
| :--- | ---: | ---: | ---: | ---: |
| Structural Anchor Bolts (MT) | 410.000 | 465.000 | 520.000 | 480.000 |
| Substation Stubs & Templates (MT) | 450.000 | 510.000 | 575.000 | 525.000 |
| SS316L Marine Fabrication (MT) | 1650.000 | 1820.000 | 2050.000 | 1890.000 |
| Industrial Coating System (sqm) | 18.500 | 22.000 | 26.500 | 23.000 |

```mermaid
flowchart LR
  A[RFQ Intake] --> B[Drawing Read / Save / Create]
  B --> C[SOW, Timelines & T&Cs]
  C --> D[ERPNext Quotation · OMR 3dp · 5% VAT]
  D --> E[Sales Order & QC]
  E --> F[Sales Invoice & Cash Realized]
  G[Oman/GCC Index Bands] -.->|SVG Envelope| D
```
