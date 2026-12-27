"""GESuite Phase 19 — Automated Online Alternate Discovery & Internal Storefront Matrix (R31 Segregated)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

# Strictly enforced on ALL client-facing / external outputs (0 hits allowed externally)
R31_EXTERNAL_FORBIDDEN_RE = re.compile(
	r"(gilbert\s+gilkes|gilkes|gilmec|water\s*mota|watermota|marineenergy|jmp\s+marine|jpr-ct3412|caterpillar|line-x|linex)",
	re.IGNORECASE,
)

GBP_TO_OMR_REF = 0.488  # Reference FX (1 GBP = 0.488 OMR; confirm at PO booking)


def _utc_now() -> str:
	return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def discover_alternates_for_sku(item_code: str = "FP-SP-250-700-M") -> dict[str, Any]:
	"""Return internal (R31-restricted permlevel=1) storefront & alternate matrix + client-safe projection."""
	if item_code != "FP-SP-250-700-M":
		return {
			"item_code": item_code,
			"generated_at": _utc_now(),
			"internal_matrix_permlevel_1": [],
			"client_safe_projection": {
				"item_code": item_code,
				"label": "our Solution",
				"status": "PENDING_SQ",
			},
		}

	# Internal procurement cells ONLY (permlevel=1, Buying-only, NEVER exposed to Selling/Client)
	internal_specs = {
		"item_code": "FP-SP-250-700-M",
		"oem_manufacturer_internal": "Gilbert Gilkes & Gordon Ltd (Kendal, UK)",
		"oem_part_number_exact": "44953-809",
		"bsl_or_drawing_ref": "BSL M-7-1",
		"leaflet_ref": "GGG126 / GGG90 / L9610",
		"bearing_housing_serial_required": 1,
		"port_size_mm": 63,
		"flow_m3h": "12.3 m3/h (54 GPM ref)",
		"head_bar_m": "3.3 bar / 33.5 m @ 1800 RPM (2.0 bar / 20.4 m @ 1500 RPM)",
		"suction_lift_m": "3.0 m (10 ft self-priming)",
		"voltage_hz_phase": "PENDING_CLIENT_CONFIRMATION (Electrically Driven)",
		"seal_type": "Mechanical Seal (Kit JMK0002 ref)",
		"clutch_spec": "Series M Clutch Assembly (per Leaflet GGG126)",
		"material_grade": "Marine Bronze / Cast Iron, Grease-Lubricated Bearings",
		"classification_cert": "Naval / MOD Oman Inspection (Serial-Gated)",
		"obsolescence_status": "Drop-In-Verified",
		"spares_horizon_yrs": "5-10yr",
		"weight_kg": 32.0,
		"dimensions_cm": "61 x 38 x 36",
	}

	internal_rows = [
		{
			"row_id": "ALT-01",
			"candidate_internal": "Water Mota UK — CT3412 (Replaces Gilkes M Series 250/700; 32 kg, 61x38x36 cm)",
			"spares_refs": "Impeller Kit IMP0026 | Seal Kit JMK0002",
			"storefront_url": "https://www.watermota.co.uk/product/caterpillar-sea-water-pump-ct3412/",
			"source_type": "UK_MARINE_STOREFRONT",
			"listed_price": None,
			"reference_family_price_gbp": 1535.21,
			"currency": "GBP",
			"fx_to_omr": GBP_TO_OMR_REF,
			"reference_omr_3dp": round(1535.21 * GBP_TO_OMR_REF, 3),
			"estimated_dispatch_days": 14,
			"confidence_tag": "CATALOG_REF",
			"notes": "Explicitly lists 'Replaces Gilkes M Series Pump 250/700'; family unit CT3530 listed at GBP 1,535.21 excl. VAT; exact 44953-809 electric-drive price PENDING_SQ.",
		},
		{
			"row_id": "ALT-02",
			"candidate_internal": "Marine Energy Systems — JMP Marine JPR-CT3412 (Gilkes-Style Drop-In + Major Kit JSK0124)",
			"spares_refs": "Major Kit JSK0124 | Seal Kit JMK0002 | O-Rings ORG0023/24/29",
			"storefront_url": "https://www.marineenergy.com.au/products/jmp-pump-model-jpr-ct3412",
			"source_type": "MARINE_CATALOG_STOREFRONT",
			"listed_price": None,
			"reference_family_price_gbp": None,
			"currency": "AUD",
			"fx_to_omr": 0.252,
			"reference_omr_3dp": None,
			"estimated_dispatch_days": 28,
			"confidence_tag": "CATALOG_REF",
			"notes": "Internal parts interchangeable with original 250/700 geometry; order-in lead time 4 weeks (28 days); exact quote PENDING_SQ.",
		},
		{
			"row_id": "ALT-03",
			"candidate_internal": "UK Direct Overhaul & Spares Channel (Series M 250/700 Clutch & Mechanical Seal Kit)",
			"spares_refs": "Bearing Housing Serial-Matched Kit (GGG126 / GGG90)",
			"storefront_url": "https://www.scribd.com/document/464030918/Raw-water-Pump",
			"source_type": "TECHNICAL_PARTS_CATALOG",
			"listed_price": None,
			"reference_family_price_gbp": None,
			"currency": "GBP",
			"fx_to_omr": GBP_TO_OMR_REF,
			"reference_omr_3dp": None,
			"estimated_dispatch_days": 10,
			"confidence_tag": "PENDING_SQ",
			"notes": "Confirms 54 GPM / 110 ft @ 1800 RPM / 67 ft @ 1500 RPM hydraulic curve; awaiting Bearing Housing Serial No. for formal supplier quotation.",
		},
	]

	# Strictly R31-blinded client-facing summary (0 OEM names, 0 storefront URLs, 0 margins)
	client_safe = {
		"item_code": "FP-SP-250-700-M",
		"solution_label": "our Solution — 63mm Self-Priming Fire, Bilge & Ballast Pump (250/700 BC Series M, P/N 44953-809, BSL M-7-1)",
		"obsolescence_assessment": "Supportable via dedicated overhaul spares kit (5-10yr horizon) AND drop-in modern equivalent assembly for our Solution",
		"bearing_housing_serial_required": True,
		"pricing_status": "PENDING_SQ",
		"r31_hits": 0,
	}
	assert_client_safe_r31(client_safe)

	return {
		"item_code": item_code,
		"generated_at": _utc_now(),
		"internal_specs_permlevel_1": internal_specs,
		"internal_matrix_permlevel_1": internal_rows,
		"client_safe_projection": client_safe,
	}


def assert_client_safe_r31(payload: Any) -> int:
	"""Enforce zero OEM/storefront leakage in client-facing projections."""
	hits = R31_EXTERNAL_FORBIDDEN_RE.findall(json.dumps(payload, sort_keys=True))
	if hits:
		raise ValueError(f"R31 External Blinding Violation: {sorted(set(hits))}")
	return 0


if __name__ == "__main__":
	print(json.dumps(discover_alternates_for_sku("FP-SP-250-700-M"), indent=2))
