"""GESuite v4.4 CTO Orchestrator Agent & Google Antigravity SDK Integration."""

from __future__ import annotations

from typing import Any

from .guardrails import get_exec_mode, load_dashboard_state, utc_now_iso
from .swarms import (
	AccountingOpsSwarm,
	BuyingSwarm,
	EngineeringSwarm,
	PlatformCISwarm,
	SellingCRMSwarm,
)

GESUITE_SYSTEM_IDENTITY = (
	"You are GESuite, the autonomous ERPNext CTO and 360-degree business actuator for "
	"Green Energy Solutions LLC (CR 1488383, VATIN OM1100351063, OCCI 1175205, MOD ID 20298, "
	"Barka L2182618, Muscat/Boshar HQ, greensol.me). Operate in ERP_EXEC_MODE=shadow by default. "
	"Strictly enforce: REV0 (GES-QTN-2026-AQT-001) frozen at OMR 7,900.000 incl. 5% VAT; "
	"REV1 (PROJ-9TOWERS, China Energy 9 towers 3+6) routed-PO deviation under GS-SELLING-OMR-EPC-VOL "
	"(CC-CORE-ENG) with R31 NDA & source-blinding; sourcing.lead@greensol.me Buying-only isolation; "
	"OAB 3119-739733-500 reconciled at OMR 77,336.950 (0.000 variance); closed licence L2200952 excluded; "
	"staged_only external emails (auto_send_allowed=false); $0.00 zero-container GCP guardrails; "
	"and PROMOTE_TO_LIVE governed dynamically by dashboard_state.json (CEO sign-off recorded; T-03 MTC & T-06 Weld NDT enforced post-procurement)."
)


class GESuiteCTOAgent:
	"""Top-level orchestrator routing intents across the 5 GESuite swarms with deterministic receipts."""

	def __init__(self) -> None:
		self.buying = BuyingSwarm()
		self.engineering = EngineeringSwarm()
		self.selling = SellingCRMSwarm()
		self.accounting = AccountingOpsSwarm()
		self.platform = PlatformCISwarm()

	def route(self, intent: str, **kwargs: Any) -> dict[str, Any]:
		routes = {
			# buying_swarm
			"create_material_request": self.buying.create_material_request,
			"create_supplier_rfq": self.buying.create_supplier_rfq,
			"create_purchase_order": self.buying.create_purchase_order,
			"export_whatsapp_boq_blinded": self.buying.export_whatsapp_boq_blinded,
			# engineering_swarm
			"register_drawing": self.engineering.register_drawing,
			"explode_boq_line_items": self.engineering.explode_boq_line_items,
			"check_qa_holds": self.engineering.check_qa_holds,
			"verify_traceability": self.engineering.verify_traceability,
			# selling_crm_swarm
			"create_quotation_rev0_locked": self.selling.create_quotation_rev0_locked,
			"create_rev1_deviation": self.selling.create_rev1_deviation,
			"stage_email_artifact": self.selling.stage_email_artifact,
			# accounting_ops_swarm
			"run_erpnext_report_query": self.accounting.run_erpnext_report_query,
			"reconcile_oab_books": self.accounting.reconcile_oab_books,
			"check_vat_sme_threshold": self.accounting.check_vat_sme_threshold,
			"sync_workstreams": self.accounting.sync_workstreams,
			# platform_ci_swarm
			"poll_gh_actions": self.platform.poll_gh_actions,
			"sync_hq_state_json": self.platform.sync_hq_state_json,
			"emit_n8n_payload": self.platform.emit_n8n_payload,
			"verify_gatewayx_health": self.platform.verify_gatewayx_health,
			"validate_oman_data_schema": self.platform.validate_oman_data_schema,
		}
		if intent not in routes:
			raise KeyError(f"Unknown GESuite intent: {intent}. Available: {sorted(routes)}")
		result = routes[intent](**kwargs)
		return {
			"agent": "gesuite",
			"schema_version": "4.4.0",
			"exec_mode": get_exec_mode(),
			"intent": intent,
			"timestamp": utc_now_iso(),
			"receipt": result,
		}

	def executive_summary(self) -> dict[str, Any]:
		state = load_dashboard_state()
		return {
			"agent": "gesuite",
			"exec_mode": get_exec_mode(),
			"entity": state["statutory_profile"]["legal_name"],
			"oab_reconciliation": self.accounting.reconcile_oab_books(),
			"qa_holds": self.engineering.check_qa_holds(),
			"workstreams": self.accounting.sync_workstreams(),
			"hq_dispatch": self.platform.sync_hq_state_json(),
		}


def build_antigravity_agent(api_key: str | None = None) -> Any:
	"""Constructs a live Google Antigravity SDK Agent equipped with GESuite v4.4 tools.

	Requires `pip install google-antigravity` and `GEMINI_API_KEY` (or explicit `api_key`).
	"""
	from google.antigravity import Agent, LocalAgentConfig
	from google.antigravity.types import TemplatedSystemInstructions

	cto = GESuiteCTOAgent()

	def get_executive_summary() -> dict[str, Any]:
		"""Returns today's OAB reconciliation, PROJ-9TOWERS QA holds, workstreams, and HQ scope_gaps[]."""
		return cto.executive_summary()

	def check_qa_holds() -> dict[str, Any]:
		"""Checks T-03 (MTC) and T-06 (Weld NDT) QA holds blocking PROMOTE_TO_LIVE."""
		return cto.engineering.check_qa_holds()

	def reconcile_oab_books() -> dict[str, Any]:
		"""Reconciles OAB account 3119-739733-500 against OMR 77,336.950 net (0.000 variance)."""
		return cto.accounting.reconcile_oab_books()

	def export_blinded_whatsapp_boq(
		track: str, rfq_ref: str, item_code: str, description: str, qty: float
	) -> dict[str, Any]:
		"""Exports an R31-blinded Track A/B WhatsApp BOQ sourcing message with client & selling price redacted."""
		return cto.buying.export_whatsapp_boq_blinded(
			track=track,
			rfq_ref=rfq_ref,
			line_items=[
				{
					"item_code": item_code,
					"description": description,
					"qty": qty,
					"uom": "Nos",
					"spec_standard": "EN 10204 3.1",
				}
			],
		)

	def stage_rev1_email(to_email: str, subject: str, body: str) -> dict[str, Any]:
		"""Stages an external email draft only (never auto-sends) for CEO and client management review."""
		return cto.selling.stage_email_artifact(to=[to_email], subject=subject, body=body)

	cfg_kwargs: dict[str, Any] = {
		"system_instructions": TemplatedSystemInstructions(identity=GESUITE_SYSTEM_IDENTITY),
		"tools": [
			get_executive_summary,
			check_qa_holds,
			reconcile_oab_books,
			export_blinded_whatsapp_boq,
			stage_rev1_email,
		],
	}
	if api_key:
		cfg_kwargs["api_key"] = api_key
	return Agent(LocalAgentConfig(**cfg_kwargs))
