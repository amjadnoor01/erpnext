"""GESuite v4.4 Specialized Sub-Agent Swarms (Buying, Engineering, Selling/CRM, Accounting/Ops, Platform/CI)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .guardrails import (
	REPO_ROOT,
	FirewallViolationError,
	Rev0FrozenError,
	build_erpnext_command_envelope,
	enforce_closed_licence_exclusion,
	enforce_r31_blinding,
	load_dashboard_state,
	load_workstreams,
	utc_now_iso,
)


class BuyingSwarm:
	"""Handles blinded Material Requests, Supplier RFQs, Purchase Orders, and dual-track WhatsApp BOQs."""

	SWARM_NAME = "buying_swarm"

	def create_material_request(
		self,
		*,
		project: str,
		items: list[dict[str, Any]],
		cost_center: str = "CC-CORE-ENG",
		actor: str = "sourcing.lead@greensol.me",
		schedule_date: str = "2027-01-15",
	) -> dict[str, Any]:
		payload = {
			"material_request_type": "Purchase",
			"project": project,
			"schedule_date": schedule_date,
			"cost_center": cost_center,
			"items": items,
			"firewall_rule": "R31",
		}
		enforce_r31_blinding(payload)
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Material Request",
			action="create_material_request",
			cost_center=cost_center,
			role_firewall_tag="BUYING_ONLY",
			payload=payload,
		)

	def create_supplier_rfq(
		self,
		*,
		rfq_ref: str,
		suppliers: list[str],
		items: list[dict[str, Any]],
		cost_center: str = "CC-CORE-ENG",
		actor: str = "sourcing.lead@greensol.me",
	) -> dict[str, Any]:
		payload = {
			"rfq_ref": rfq_ref,
			"suppliers": suppliers,
			"items": items,
			"nda_required": True,
			"firewall_rule": "R31",
		}
		enforce_r31_blinding(payload)
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Supplier Quotation",
			action="create_supplier_rfq",
			cost_center=cost_center,
			role_firewall_tag="R31_BLINDED",
			payload=payload,
		)

	def create_purchase_order(
		self,
		*,
		supplier: str,
		project: str,
		items: list[dict[str, Any]],
		cost_center: str = "CC-CORE-ENG",
		actor: str = "sourcing.lead@greensol.me",
	) -> dict[str, Any]:
		payload = {
			"supplier": supplier,
			"project": project,
			"items": items,
			"routed_po_deviation": True,
			"nda_required": True,
			"firewall_rule": "R31",
		}
		enforce_r31_blinding(payload)
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Purchase Order",
			action="create_purchase_order",
			cost_center=cost_center,
			role_firewall_tag="R31_BLINDED",
			payload=payload,
		)

	def export_whatsapp_boq_blinded(
		self,
		*,
		track: str,
		rfq_ref: str,
		line_items: list[dict[str, Any]],
		cost_center: str = "CC-CORE-ENG",
		delivery_location: str = "Barka / Muscat, Oman",
	) -> dict[str, Any]:
		if track not in {"TRACK_A_RAW_WORKSHOP", "TRACK_B_UAE_YARDS"}:
			raise ValueError(f"Unsupported BOQ track: {track}")
		enforce_r31_blinding(
			{"rfq_ref": rfq_ref, "line_items": line_items, "delivery_location": delivery_location}
		)
		lines = [
			f"*GES RFQ {rfq_ref}* ({track}) — NDA & R31 Blinded Sourcing",
			f"Delivery: {delivery_location} | Cost Center: {cost_center}",
		]
		for idx, item in enumerate(line_items, 1):
			lines.append(
				f"{idx}. {item['item_code']} — {item['description']} | Qty: {item['qty']} {item['uom']} | Spec: {item['spec_standard']}"
			)
		lines.append("Note: Submit quotation with EN 10204 3.1/3.2 MTC compliance. No end-client disclosure.")
		return {
			"schema_version": "4.4.0",
			"track": track,
			"firewall_rule": "R31",
			"nda_required": True,
			"rfq_ref": rfq_ref,
			"cost_center": cost_center,
			"delivery_location": delivery_location,
			"client_redacted": True,
			"selling_price_redacted": True,
			"line_items": line_items,
			"whatsapp_message": "\n".join(lines),
		}


class EngineeringSwarm:
	"""Handles drawings, BOQ explosion, PROJ-9TOWERS QA holds (T-03, T-06), and standards traceability."""

	SWARM_NAME = "engineering_swarm"
	ALLOWED_STANDARDS = frozenset({"EN 10204 3.1", "EN 10204 3.2", "API", "NACE", "IACS"})

	def register_drawing(
		self,
		*,
		drawing_no: str,
		revision: str,
		project: str,
		title: str,
		standards: list[str],
		actor: str = "ceo@greensol.me",
	) -> dict[str, Any]:
		payload = {
			"drawing_no": drawing_no,
			"revision": revision,
			"project": project,
			"title": title,
			"standards": standards,
		}
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="BOM",
			action="register_drawing",
			cost_center="CC-CORE-ENG",
			role_firewall_tag="ENGINEERING_CORE",
			payload=payload,
		)

	def explode_boq_line_items(
		self,
		*,
		bom_id: str,
		towers: int,
		sets_per_tower: int,
		unit_components: list[dict[str, Any]],
		actor: str = "ceo@greensol.me",
	) -> dict[str, Any]:
		exploded = [
			{
				"item_code": c["item_code"],
				"description": c["description"],
				"qty": c["qty_per_set"] * towers * sets_per_tower,
				"uom": c.get("uom", "Nos"),
				"spec_standard": c.get("spec_standard", "EN 10204 3.1"),
			}
			for c in unit_components
		]
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="BOM",
			action="explode_boq_line_items",
			cost_center="CC-CORE-ENG",
			role_firewall_tag="ENGINEERING_CORE",
			payload={
				"bom_id": bom_id,
				"towers": towers,
				"sets_per_tower": sets_per_tower,
				"exploded_items": exploded,
			},
		)

	def check_qa_holds(self) -> dict[str, Any]:
		state = load_dashboard_state()
		holds = state.get("qa_holds", [])
		blocking_holds = [
			h for h in holds if h.get("blocks_promote_to_live", False) and h.get("status") != "CLEARED"
		]
		post_procurement_holds = [
			h for h in holds if not h.get("blocks_promote_to_live", False) and h.get("status") != "CLEARED"
		]
		return {
			"project": "PROJ-9TOWERS",
			"holds": holds,
			"open_hold_ids": [h["id"] for h in blocking_holds],
			"post_procurement_hold_ids": [h["id"] for h in post_procurement_holds],
			"promote_to_live_blocked": bool(blocking_holds) or state["ssot"]["promote_to_live_gated"],
			"checked_at": utc_now_iso(),
		}

	def verify_traceability(self, *, heat_number: str, certificates: list[str]) -> dict[str, Any]:
		matched = sorted(set(certificates) & self.ALLOWED_STANDARDS)
		missing_core = (
			[] if ("EN 10204 3.1" in matched or "EN 10204 3.2" in matched) else ["EN 10204 3.1/3.2"]
		)
		return {
			"heat_number": heat_number,
			"verified_standards": matched,
			"missing_mandatory": missing_core,
			"traceability_pass": len(missing_core) == 0,
			"partners_authorized": ["Cygnas UK", "Velosi AIMS", "Pak Marine"],
		}


class SellingCRMSwarm:
	"""Handles frozen REV0 quotation reads, REV1 routed-PO deviations, and staged-only email drafts."""

	SWARM_NAME = "selling_crm_swarm"

	def create_quotation_rev0_locked(
		self,
		*,
		actor: str = "ceo@greensol.me",
		mutate_amount_omr: float | None = None,
	) -> dict[str, Any]:
		state = load_dashboard_state()
		rev0 = state["commercial_governance"]["rev0"]
		if mutate_amount_omr is not None and abs(mutate_amount_omr - rev0["grand_total_omr_incl_vat"]) > 1e-6:
			raise Rev0FrozenError(
				f"REV0 ({rev0['quotation_id']}) is FROZEN at OMR {rev0['grand_total_omr_incl_vat']:.3f} incl. 5% VAT; mutation to {mutate_amount_omr:.3f} rejected."
			)
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Quotation",
			action="create_quotation_rev0_locked",
			cost_center="CC-CORE-ENG",
			role_firewall_tag="SELLING_EXECUTIVE_ONLY",
			payload={
				"quotation_id": rev0["quotation_id"],
				"customer": rev0["customer_code"],
				"customer_name": rev0["customer_name"],
				"scope": rev0["scope"],
				"grand_total_omr_incl_vat": rev0["grand_total_omr_incl_vat"],
				"status": "FROZEN",
			},
		)

	def create_rev1_deviation(
		self,
		*,
		actor: str = "ceo@greensol.me",
		towers_phase_a: int = 3,
		towers_phase_b: int = 6,
		notes: str = "Routed-PO deviation under GS-SELLING-OMR-EPC-VOL with R31 NDA & source-blinding",
	) -> dict[str, Any]:
		state = load_dashboard_state()
		rev1 = state["commercial_governance"]["rev1"]
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Quotation",
			action="create_rev1_deviation",
			cost_center=rev1["cost_center"],
			role_firewall_tag="SELLING_EXECUTIVE_ONLY",
			payload={
				"project_code": rev1["project_code"],
				"quotation_id": rev1["quotation_id"],
				"offer_ref": rev1["offer_ref"],
				"purchase_order_ref": rev1["purchase_order_ref"],
				"grand_total_omr_incl_vat": rev1["grand_total_omr_incl_vat"],
				"net_lump_sum_omr_excl_vat": rev1["net_lump_sum_omr_excl_vat"],
				"vat_omr": rev1["vat_omr"],
				"client_reference": rev1["client_reference"],
				"price_list": rev1["price_list"],
				"routing_mode": rev1["routing_mode"],
				"towers_breakdown": {
					"phase_a": towers_phase_a,
					"phase_b": towers_phase_b,
					"total": towers_phase_a + towers_phase_b,
				},
				"default_nda_required": rev1["default_nda_required"],
				"source_blinding_rule": rev1["source_blinding_rule"],
				"notes": notes,
			},
		)

	def stage_email_artifact(
		self,
		*,
		to: list[str],
		subject: str,
		body: str,
		actor: str = "ceo@greensol.me",
		auto_send: bool = False,
	) -> dict[str, Any]:
		if auto_send:
			raise FirewallViolationError(
				"External email auto-send is strictly forbidden (staged_only: true)."
			)
		enforce_closed_licence_exclusion({"to": to, "subject": subject, "body": body})
		return {
			"schema_version": "4.4.0",
			"status": "STAGED_DRAFT_ONLY",
			"auto_send_allowed": False,
			"staged_only": True,
			"reviewers": ["ceo@greensol.me", "clientmanagement@greensol.me"],
			"actor": actor,
			"to": to,
			"subject": subject,
			"body": body,
			"staged_at": utc_now_iso(),
		}


class AccountingOpsSwarm:
	"""Handles read-only ERPNext report queries, OAB reconciliation, VAT/SME CIT checks, and workstreams."""

	SWARM_NAME = "accounting_ops_swarm"

	def run_erpnext_report_query(
		self,
		*,
		report_name: str,
		filters: dict[str, Any] | None = None,
		actor: str = "ceo@greensol.me",
	) -> dict[str, Any]:
		payload = {"report_name": report_name, "filters": filters or {}, "read_only": True}
		return build_erpnext_command_envelope(
			actor=actor,
			swarm=self.SWARM_NAME,
			doctype="Sales Invoice",
			action="run_erpnext_report_query",
			cost_center="CC-CORE-ENG",
			role_firewall_tag="FINANCE_ISOLATED",
			payload=payload,
		)

	def reconcile_oab_books(self, *, observed_balance_omr: float | None = None) -> dict[str, Any]:
		state = load_dashboard_state()
		fb = state["financial_books"]
		expected = float(fb["reconciled_net_omr"])
		observed = expected if observed_balance_omr is None else float(observed_balance_omr)
		variance = round(observed - expected, 3)
		return {
			"bank": fb["bank"],
			"account_number": fb["account_number"],
			"iban": fb["iban"],
			"expected_net_omr": expected,
			"observed_net_omr": observed,
			"variance_omr": variance,
			"reconciled": abs(variance) < 1e-6,
			"books_reconciled_up_to": fb["books_reconciled_up_to"],
			"excluded_closed_licences": state["statutory_profile"]["excluded_closed_licences"],
		}

	def check_vat_sme_threshold(self, *, annual_taxable_turnover_omr: float) -> dict[str, Any]:
		# Oman RD 121/2020 VAT (5% standard rate; OMR 38,500 mandatory registration threshold)
		# Oman SME CIT regime (3% vs standard 15% based on Oman Tax Authority SME thresholds)
		vat_mandatory = annual_taxable_turnover_omr >= 38500.0
		sme_cit_eligible = annual_taxable_turnover_omr <= 100000.0
		return {
			"vatin": "OM1100351063",
			"vat_rate_percent": 5.0,
			"legal_basis": "Royal Decree 121/2020",
			"annual_taxable_turnover_omr": annual_taxable_turnover_omr,
			"vat_registration_mandatory": vat_mandatory,
			"cit_regime_estimate": "SME_3_PERCENT" if sme_cit_eligible else "STANDARD_15_PERCENT",
		}

	def sync_workstreams(self) -> dict[str, Any]:
		ws = load_workstreams()
		return {
			"entity": ws["entity"]["legal_name"],
			"cr_number": ws["entity"]["cr_number"],
			"workstreams": list(ws["workstreams"].keys()),
			"partners": [p["name"] for p in ws["partners"]],
			"doctype_count": len(ws["doctype_command_map"]),
			"synced_at": utc_now_iso(),
		}


class PlatformCISwarm:
	"""Handles GitHub Actions polling, HQ state JSON sync, n8n payloads, GatewayX health, and oman-data schemas."""

	SWARM_NAME = "platform_ci_swarm"

	def sync_hq_state_json(self, *, pr_number: int = 1, head_sha: str = "HEAD") -> dict[str, Any]:
		state = load_dashboard_state()
		holds = state["qa_holds"]
		hard_blockers = [
			f"QA hold {h['id']} ({h['description']}) is {h['status']}"
			for h in holds
			if h.get("blocks_promote_to_live", False) and h["status"] != "CLEARED"
		]
		return {
			"schema_version": "4.4.0",
			"source_repo": "amjadnoor01/erpnext",
			"control_plane_repo": state["ssot"]["control_plane_repo"],
			"project_number": state["ssot"]["github_project_number"],
			"pr_number": pr_number,
			"head_sha": head_sha,
			"milestones": [
				"M1-Shadow-SSOT",
				"M2-REV0-REV1-Lock",
				"M3-QA-Hold-Clearance",
				"M4-Books-Reconciled-Up-To-Today",
				"M5-PROMOTE-TO-LIVE",
			],
			"labels": [
				"cc:core-eng",
				"cc:insulated-tuna",
				"stage:03-quote",
				"stage:04-mfg",
				"qa-hold",
				"rev:0-frozen",
				"rev:1-deviation",
				"firewall:r31",
				"staged-only",
			],
			"wiki_pages": [
				"docs/wiki/Home.md",
				"docs/wiki/REV0-vs-REV1-Governance.md",
				"docs/wiki/ERPNext-11-Modules-Map.md",
				"docs/wiki/OAB-Books-and-Firewall-Rules.md",
				"docs/wiki/Runbook-Promote-to-Live.md",
			],
			"scope_gaps": state.get("scope_gaps", []),
			"hard_blockers": hard_blockers,
			"emitted_at": utc_now_iso(),
		}

	def emit_n8n_payload(
		self, *, event_type: str = "sla_24h_triage", triage_priority: str = "P1"
	) -> dict[str, Any]:
		state = load_dashboard_state()
		return {
			"schema_version": "4.4.0",
			"workflow_id": "n8n/gesuite_master_workflow.json",
			"event_type": event_type,
			"sla_hours": 24,
			"triage_priority": triage_priority,
			"staged_only": True,
			"dashboard_state_snapshot": {
				"oab_net_omr": state["financial_books"]["reconciled_net_omr"],
				"oab_variance_omr": state["financial_books"]["reconciliation_variance_omr"],
				"rev0_status": state["commercial_governance"]["rev0"]["status"],
				"rev1_status": state["commercial_governance"]["rev1"]["status"],
				"qa_holds": {h["id"]: h["status"] for h in state["qa_holds"]},
				"promote_to_live_gated": state["ssot"]["promote_to_live_gated"],
				"scope_gaps": state.get("scope_gaps", []),
			},
			"emitted_at": utc_now_iso(),
		}

	def poll_gh_actions(
		self, *, repo: str = "amjadnoor01/erpnext", branch: str = "ci/unlock-actions-deployment"
	) -> dict[str, Any]:
		try:
			out = subprocess.check_output(
				[
					"gh",
					"run",
					"list",
					"-R",
					repo,
					"--branch",
					branch,
					"--limit",
					"6",
					"--json",
					"databaseId,workflowName,status,conclusion,headSha",
				],
				cwd=str(REPO_ROOT),
				stderr=subprocess.STDOUT,
				text=True,
				timeout=15,
			)
			return {"repo": repo, "branch": branch, "runs": json.loads(out)}
		except Exception as exc:
			return {"repo": repo, "branch": branch, "runs": [], "error": str(exc)}

	def verify_gatewayx_health(self) -> dict[str, Any]:
		try:
			out = subprocess.check_output(
				["gh", "api", "repos/amjadnoor01/GatewayX/contents/render.yaml", "--jq", ".content"],
				stderr=subprocess.STDOUT,
				text=True,
				timeout=15,
			)
			import base64

			decoded = base64.b64decode(out.strip()).decode("utf-8")
			return {"repo": "amjadnoor01/GatewayX", "health_path_present": "/api/health" in decoded}
		except Exception as exc:
			return {"repo": "amjadnoor01/GatewayX", "health_path_present": False, "error": str(exc)}

	def validate_oman_data_schema(self, *, schema_name: str = "datasets.schema.json") -> dict[str, Any]:
		try:
			out = subprocess.check_output(
				[
					"gh",
					"api",
					f"repos/amjadnoor01/oman-data/contents/schemas/{schema_name}",
					"--jq",
					".content",
				],
				stderr=subprocess.STDOUT,
				text=True,
				timeout=15,
			)
			import base64

			parsed = json.loads(base64.b64decode(out.strip()).decode("utf-8"))
			return {
				"repo": "amjadnoor01/oman-data",
				"schema": schema_name,
				"valid_json": isinstance(parsed, dict),
			}
		except Exception as exc:
			return {
				"repo": "amjadnoor01/oman-data",
				"schema": schema_name,
				"valid_json": False,
				"error": str(exc),
			}
