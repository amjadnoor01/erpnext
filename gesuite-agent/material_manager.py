"""GESuite Phase 16 — Material Manager Sub-Agent (Laddered Catalog Search L1->L4, Item/Group Hydration & R31 RFQ Binding)."""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

R31_FORBIDDEN_RE = re.compile(
	r"(gilbert\s+gilkes|gilkes\s*&\s*gordon|gilmec|line-x|linex|china\s*energy|\bsepec\b|\bceec\b)",
	re.IGNORECASE,
)

L1_TOKENS = ("44953-809", "M-7-1", "GGG126", "GGG90", "L9610", "FP-SP-250-700-M")
L2_TOKENS = ("250/700", "Series M", "63mm", "BC")
L3_TOKENS = (
	"Pumps",
	"Fire Pump",
	"Bilge",
	"Ballast",
	"Marine Spares",
	"Mechanical Seals",
	"Impellers",
	"Clutches",
)
L4_GROUPS = ("All Item Groups", "Marine & Defence", "Industrial Equipment", "Spares", "Marine Pumps & Spares")

# Baseline ERPNext v15 standard Item Group tree (used in shadow mode when live API is auth-gated)
DEFAULT_SHADOW_ITEM_GROUPS = [
	{"name": "All Item Groups", "parent_item_group": "", "is_group": 1},
	{"name": "Products", "parent_item_group": "All Item Groups", "is_group": 0},
	{"name": "Raw Material", "parent_item_group": "All Item Groups", "is_group": 0},
	{"name": "Services", "parent_item_group": "All Item Groups", "is_group": 0},
	{"name": "Sub Assemblies", "parent_item_group": "All Item Groups", "is_group": 0},
	{"name": "Consumable", "parent_item_group": "All Item Groups", "is_group": 0},
]

DEFAULT_SHADOW_ITEMS = [
	{"name": "AB-M48-2006-G56", "item_group": "Products", "description": "M48 x 2,006 mm Anchor Bolt"},
	{"name": "AB-M56-2349-G56", "item_group": "Products", "description": "M56 x 2,349 mm Anchor Bolt"},
	{"name": "AB-M64-2677-G56", "item_group": "Products", "description": "M64 x 2,677 mm Anchor Bolt"},
]


def _utc_now() -> str:
	return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _idempotency_key(payload: dict[str, Any]) -> str:
	digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:24]
	return f"ges16-{digest}"


def assert_r31_clean(payload: Any) -> int:
	"""Scan serialized payload for R31 forbidden OEM/client/brand strings. Raises ValueError if >0 hits."""
	text = json.dumps(payload, sort_keys=True)
	matches = R31_FORBIDDEN_RE.findall(text)
	if matches:
		raise ValueError(f"R31 Violation detected: {sorted(set(matches))}")
	return 0


def probe_live_erpnext(base_url: str = "https://erp.greensol.me") -> dict[str, Any]:
	"""Read-only probe of live ERPNext ping & Item/Item Group API auth boundary via unified load_erp_auth."""
	try:
		from .load_erp_auth import load_erp_auth
	except ImportError:
		from load_erp_auth import load_erp_auth

	headers, auth_status = load_erp_auth()
	target_url = base_url or auth_status.base_url

	result: dict[str, Any] = {
		**auth_status.to_public_dict(),
		"base_url": target_url,
		"ping_http": None,
		"item_api_http": None,
		"item_group_api_http": None,
	}
	for key, endpoint in (
		("ping_http", "/api/method/ping"),
		("item_api_http", "/api/resource/Item?limit_page_length=5"),
		("item_group_api_http", "/api/resource/Item%20Group?limit_page_length=5"),
	):
		try:
			req = Request(f"{target_url}{endpoint}", headers=headers)
			with urlopen(req, timeout=8) as resp:
				result[key] = resp.status
		except HTTPError as exc:
			result[key] = exc.code
		except URLError as exc:
			result[key] = f"ERR:{exc.reason}"
	return result


def run_laddered_search(
	items: list[dict[str, Any]] | None = None,
	item_groups: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
	"""Execute L1 -> L4 laddered catalog search across Item and Item Group catalogs."""
	cat_items = items if items is not None else DEFAULT_SHADOW_ITEMS
	cat_groups = item_groups if item_groups is not None else DEFAULT_SHADOW_ITEM_GROUPS

	def _match_tokens(tokens: tuple[str, ...]) -> list[dict[str, str]]:
		hits: list[dict[str, str]] = []
		for rec in cat_items:
			hay = f"{rec.get('name', '')} {rec.get('item_group', '')} {rec.get('description', '')}".lower()
			matched = [t for t in tokens if t.lower() in hay]
			if matched:
				hits.append({"doctype": "Item", "name": rec["name"], "matched": ", ".join(matched)})
		for grp in cat_groups:
			hay = f"{grp.get('name', '')} {grp.get('parent_item_group', '')}".lower()
			matched = [t for t in tokens if t.lower() in hay]
			if matched:
				hits.append({"doctype": "Item Group", "name": grp["name"], "matched": ", ".join(matched)})
		return hits

	l1_hits = _match_tokens(L1_TOKENS)
	l2_hits = _match_tokens(L2_TOKENS)
	l3_hits = _match_tokens(L3_TOKENS)
	existing_groups = {g["name"] for g in cat_groups}
	l4_present = [g for g in L4_GROUPS if g in existing_groups]
	l4_missing = [g for g in L4_GROUPS if g not in existing_groups]

	return {
		"timestamp": _utc_now(),
		"catalog_counts": {"items_scanned": len(cat_items), "item_groups_scanned": len(cat_groups)},
		"levels": {
			"L1_exact_part_ref": {"tokens": list(L1_TOKENS), "hits": l1_hits, "hit_count": len(l1_hits)},
			"L2_model_family": {"tokens": list(L2_TOKENS), "hits": l2_hits, "hit_count": len(l2_hits)},
			"L3_functional_category": {"tokens": list(L3_TOKENS), "hits": l3_hits, "hit_count": len(l3_hits)},
			"L4_hierarchy_check": {
				"expected_groups": list(L4_GROUPS),
				"present": l4_present,
				"missing": l4_missing,
				"duplicates_flagged": 0,
			},
		},
	}


def build_hydration_bundle(ladder_report: dict[str, Any]) -> dict[str, Any]:
	"""Build R31-blinded Item Group, Item, MR, RFQ, and Staged Client Draft hydration bundle."""
	item_group_doc = {
		"doctype": "Item Group",
		"item_group_name": "Marine Pumps & Spares",
		"parent_item_group": "All Item Groups",
		"is_group": 0,
	}

	item_doc = {
		"doctype": "Item",
		"item_code": "FP-SP-250-700-M",
		"item_name": "Fire, Bilge & Ballast Pump (63mm, 250/700 BC Series M)",
		"item_group": "Marine Pumps & Spares",
		"stock_uom": "Nos",
		"is_stock_item": 1,
		"include_item_in_manufacturing": 0,
		"description": (
			"63mm Self-Priming Fire, Bilge & Ballast Pump "
			"(Electrically Driven, 250/700 BC Series M, P/N 44953-809, Ref GGG126/GGG90, BSL M-7-1)"
		),
		"custom_attributes": {
			"bearing_housing_serial_required": True,
			"project": "PROJ-MOD-01",
			"mod_id": "20298",
			"bsl_no": "M-7-1",
			"part_ref": "44953-809",
			"leaflet_refs": ["GGG126", "GGG90"],
			"vessel_ref": "L9610",
			"firewall_rule": "R31_BLINDED",
		},
	}

	mr_doc = {
		"doctype": "Material Request",
		"naming_series": "MAT-MR-2026-",
		"material_request_type": "Purchase",
		"project": "PROJ-MOD-01",
		"cost_center": "CC-CORE-ENG",
		"items": [
			{
				"item_code": "FP-SP-250-700-M",
				"qty": 1,
				"uom": "Nos",
				"description": item_doc["description"],
			}
		],
	}

	rfq_doc = {
		"doctype": "Request for Quotation",
		"rfq_ref": "GES-RFQ-2026-FP-44953-809",
		"project": "PROJ-MOD-01",
		"role_firewall_tag": "R31_BLINDED",
		"client_redacted": True,
		"selling_price_redacted": True,
		"suppliers": ["Cygnas UK (Marine Engineering Desk)", "UK Marine Pump Spares Specialist"],
		"items": [
			{
				"item_code": "FP-SP-250-700-M",
				"qty": 1,
				"uom": "Nos",
				"description": (
					f"{item_doc['description']} — Request: (1) Supportability & Obsolescence Status, "
					"(2) 5-10yr Spares Forecast (seals/impeller/clutch/bearings), (3) Drop-In Modern Equivalent if obsolete."
				),
			}
		],
		"material_manager_audit_note": (
			f"Laddered Catalog Search (L1={ladder_report['levels']['L1_exact_part_ref']['hit_count']}, "
			f"L2={ladder_report['levels']['L2_model_family']['hit_count']}, "
			f"L3={ladder_report['levels']['L3_functional_category']['hit_count']}, "
			f"L4_missing={len(ladder_report['levels']['L4_hierarchy_check']['missing'])}); "
			"bearing_housing_serial_required=True per Leaflet GGG126; R31_HITS=0."
		),
	}

	staged_draft = {
		"doctype": "Communication",
		"staged_only": True,
		"auto_send_allowed": False,
		"from": "ceo@greensol.me",
		"to": "PENDING_GMAIL_EXTRACT",
		"cc": "clientmanagement@greensol.me",
		"subject": "[STAGED] Re: Supportability & Obsolescence Forecast — Fire, Bilge & Ballast Pump (P/N 44953-809 / BSL M-7-1)",
		"body": (
			"Dear Obsolescence Management Cell Officer,\n\n"
			"We have logged your inquiry for our Solution (63mm Self-Priming Fire, Bilge & Ballast Pump, "
			"250/700 BC Series M, P/N 44953-809, BSL M-7-1, Ref GGG126/GGG90) under MOD ID 20298 / JSRS OM114450. "
			"To confirm exact spares interchangeability and obsolescence forecast per Leaflet GGG126, kindly confirm "
			"the Serial Number stamped on the bearing housing frame and required duty point (flow, head, electrical supply).\n\n"
			"Kind regards,\nAmjad Noor — CEO & Managing Partner, Green Energy Solutions LLC (CR 1488383 | VATIN OM1100351063)"
		),
	}

	bundle = {
		"phase": "PHASE-16-MATERIAL-MANAGER",
		"exec_mode": os.environ.get("ERP_EXEC_MODE", "shadow"),
		"generated_at": _utc_now(),
		"item_group": item_group_doc,
		"item": item_doc,
		"material_request": mr_doc,
		"request_for_quotation": rfq_doc,
		"staged_client_draft": staged_draft,
		"r31_hits": 0,
	}
	assert_r31_clean(bundle)
	bundle["idempotency_key"] = _idempotency_key(bundle)
	return bundle


def main() -> None:
	probe = probe_live_erpnext()
	ladder = run_laddered_search()
	bundle = build_hydration_bundle(ladder)
	out = {"live_probe": probe, "laddered_search": ladder, "hydration_bundle": bundle}
	out_file = os.environ.get("MATERIAL_MANAGER_OUT", "")
	if out_file:
		Path(out_file).parent.mkdir(parents=True, exist_ok=True)
		Path(out_file).write_text(json.dumps(out, indent=2), encoding="utf-8")
	print(json.dumps(out, indent=2))


if __name__ == "__main__":
	main()
