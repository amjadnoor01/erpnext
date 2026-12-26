#!/usr/bin/env python3
"""
R31-blinded Oman/GCC benchmark band SVG + Mermaid generator for rfq-index-chart.yml.
Input : config/regional-index-bands.json (optional; falls back to safe sample bands)
Output: docs/rfq-pipeline/benchmark-bands.svg
        docs/rfq-pipeline/INDEX.md
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(".")
IN_FILE = ROOT / "config/regional-index-bands.json"
OUT_DIR = ROOT / "docs/rfq-pipeline"
SVG_PATH = OUT_DIR / "benchmark-bands.svg"
MD_PATH = OUT_DIR / "INDEX.md"

R31_FORBIDDEN = re.compile(
	r"(line-?x|oem_cost|supplier_cost|supplier_name|channel_margin|raw_gl|journal_entry|raw_ledger)",
	re.IGNORECASE,
)

DEFAULT_DATA = {
	"entity": "Green Energy Solutions LLC",
	"currency": "OMR",
	"decimals": 3,
	"vat_rate_pct": 5.0,
	"as_of": "2026-12-26",
	"r31_blinded": True,
	"categories": [
		{
			"name": "Structural Anchor Bolts (MT)",
			"low": 410.000,
			"mid": 465.000,
			"high": 520.000,
			"target": 480.000,
		},
		{
			"name": "Substation Stubs & Templates (MT)",
			"low": 450.000,
			"mid": 510.000,
			"high": 575.000,
			"target": 525.000,
		},
		{
			"name": "SS316L Marine Fabrication (MT)",
			"low": 1650.000,
			"mid": 1820.000,
			"high": 2050.000,
			"target": 1890.000,
		},
		{
			"name": "Industrial Coating System (sqm)",
			"low": 18.500,
			"mid": 22.000,
			"high": 26.500,
			"target": 23.000,
		},
	],
}


def load_data() -> dict:
	data = json.loads(IN_FILE.read_text(encoding="utf-8")) if IN_FILE.exists() else DEFAULT_DATA
	blob = json.dumps(data)
	if data.get("r31_blinded") is not True:
		sys.exit("ERROR: r31_blinded must be true in regional-index-bands.json")
	if m := R31_FORBIDDEN.search(blob):
		sys.exit(f"ERROR: R31 leak detected ({m.group(0)})")
	return data


def render_svg(data: dict) -> str:
	cats = data["categories"]
	dec = int(data.get("decimals", 3))
	cur = data.get("currency", "OMR")

	width, row_h, top_pad, bot_pad = 920, 74, 96, 62
	left_pad, right_pad = 270, 56
	chart_w = width - left_pad - right_pad
	height = top_pad + len(cats) * row_h + bot_pad

	max_val = max(max(c["high"], c["target"]) for c in cats) * 1.12 or 1.0

	def scale(v: float) -> float:
		return left_pad + (v / max_val) * chart_w

	rows = []
	for i, c in enumerate(cats):
		y = top_pad + i * row_h
		cy = y + 32
		x_low, x_mid, x_high, x_tgt = (
			scale(c["low"]),
			scale(c["mid"]),
			scale(c["high"]),
			scale(c["target"]),
		)
		label = html.escape(c["name"])
		band_txt = f"{c['low']:.{dec}f} – {c['high']:.{dec}f} {cur}"
		tgt_txt = f"Ref {c['target']:.{dec}f}"

		rows.append(
			f"""  <g>
    <text x="24" y="{cy - 4}" fill="#e6edf7" font-size="13" font-weight="600">{label}</text>
    <text x="24" y="{cy + 14}" fill="#9fb0c8" font-size="11">GCC Band: {band_txt}</text>
    <line x1="{left_pad}" y1="{cy}" x2="{width - right_pad}" y2="{cy}" stroke="#1f3250" stroke-width="1" stroke-dasharray="3,4"/>
    <rect x="{x_low:.1f}" y="{cy - 10}" width="{max(4.0, x_high - x_low):.1f}" height="20" rx="10" fill="#1e3a5f" stroke="#3b6ea5" stroke-width="1"/>
    <line x1="{x_mid:.1f}" y1="{cy - 12}" x2="{x_mid:.1f}" y2="{cy + 12}" stroke="#9fb0c8" stroke-width="2"/>
    <circle cx="{x_tgt:.1f}" cy="{cy}" r="6" fill="#c59b27" stroke="#0b2545" stroke-width="2"/>
    <text x="{x_tgt:.1f}" y="{cy - 16}" text-anchor="middle" fill="#c59b27" font-size="10" font-weight="700">{tgt_txt}</text>
  </g>"""
		)

	return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Oman and GCC Benchmark Index Bands">
  <rect width="{width}" height="{height}" rx="14" fill="#0b2545"/>
  <rect x="0" y="0" width="{width}" height="4" fill="#c59b27"/>
  <text x="24" y="36" fill="#c59b27" font-size="11" font-weight="700" letter-spacing="1.4">R31 SOURCE-BLINDED · OMAN / GCC REGIONAL INDEX BANDS</text>
  <text x="24" y="60" fill="#f8fafc" font-size="20" font-weight="700">{html.escape(data['entity'])} — Quote Benchmark Envelope</text>
  <text x="{width - right_pad}" y="36" text-anchor="end" fill="#9fb0c8" font-size="11">As of {html.escape(str(data.get('as_of', '')))} · {cur} ({dec} dp) · VAT {data.get('vat_rate_pct', 5.0)}%</text>
{chr(10).join(rows)}
  <g transform="translate(24, {height - 26})">
    <rect x="0" y="-10" width="18" height="10" rx="5" fill="#1e3a5f" stroke="#3b6ea5"/>
    <text x="24" y="-1" fill="#9fb0c8" font-size="11">Regional Band (Low–High)</text>
    <line x1="185" y1="-11" x2="185" y2="1" stroke="#9fb0c8" stroke-width="2"/>
    <text x="194" y="-1" fill="#9fb0c8" font-size="11">Index Midpoint</text>
    <circle cx="305" cy="-5" r="5" fill="#c59b27"/>
    <text x="316" y="-1" fill="#c59b27" font-size="11" font-weight="600">GES Quote Ref (No Supplier Costs)</text>
  </g>
</svg>
"""


def render_md(data: dict) -> str:
	dec = int(data.get("decimals", 3))
	cur = data.get("currency", "OMR")
	lines = [
		"# Oman / GCC Benchmark Envelope (R31-Blinded)",
		"",
		f"- **Entity:** {data['entity']} · **As of:** `{data.get('as_of', '')}` · **Currency:** `{cur}` ({dec} dp) · **VAT:** `{data.get('vat_rate_pct', 5.0)}%`",
		"- **Blinding:** Regional market bands only — zero supplier costs, OEM names, or raw GL rows.",
		"",
		"![Oman / GCC Benchmark Index Bands](./benchmark-bands.svg)",
		"",
		f"| Category | Low ({cur}) | Mid ({cur}) | High ({cur}) | GES Ref ({cur}) |",
		"| :--- | ---: | ---: | ---: | ---: |",
	]
	for c in data["categories"]:
		lines.append(
			f"| {c['name']} | {c['low']:.{dec}f} | {c['mid']:.{dec}f} | {c['high']:.{dec}f} | {c['target']:.{dec}f} |"
		)
	lines += [
		"",
		"```mermaid",
		"flowchart LR",
		"  A[RFQ Intake] --> B[Drawing Read / Save / Create]",
		"  B --> C[SOW, Timelines & T&Cs]",
		"  C --> D[ERPNext Quotation · OMR 3dp · 5% VAT]",
		"  D --> E[Sales Order & QC]",
		"  E --> F[Sales Invoice & Cash Realized]",
		"  G[Oman/GCC Index Bands] -.->|SVG Envelope| D",
		"```",
		"",
	]
	return "\n".join(lines)


def main() -> None:
	OUT_DIR.mkdir(parents=True, exist_ok=True)
	data = load_data()
	SVG_PATH.write_text(render_svg(data), encoding="utf-8")
	MD_PATH.write_text(render_md(data), encoding="utf-8")

	# Final R31 check on generated outputs
	for p in (SVG_PATH, MD_PATH):
		if m := R31_FORBIDDEN.search(p.read_text(encoding="utf-8")):
			sys.exit(f"ERROR: R31 leak in {p} ({m.group(0)})")

	print(f"OK: {SVG_PATH} and {MD_PATH}")


if __name__ == "__main__":
	main()
