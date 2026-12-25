"""Contract, Firewall, Swarm, and CLI verification suite for gesuite-agent v4.4."""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PKG_DIR.parent


def _load_gesuite_pkg():
	if "gesuite_agent" not in sys.modules:
		spec = importlib.util.spec_from_file_location(
			"gesuite_agent",
			PKG_DIR / "__init__.py",
			submodule_search_locations=[str(PKG_DIR)],
		)
		mod = importlib.util.module_from_spec(spec)
		sys.modules["gesuite_agent"] = mod
		spec.loader.exec_module(mod)
	return sys.modules["gesuite_agent"]


_load_gesuite_pkg()
from gesuite_agent.agent import GESuiteCTOAgent
from gesuite_agent.cli import main as cli_main
from gesuite_agent.guardrails import (
	CONTRACTS_DIR,
	WORKSTREAMS_PATH,
	FirewallViolationError,
	PromoteToLiveBlockedError,
	Rev0FrozenError,
)


class TestGESuiteSwarmContracts(unittest.TestCase):
	def setUp(self) -> None:
		os.environ["ERP_EXEC_MODE"] = "shadow"
		self.cto = GESuiteCTOAgent()

	def test_all_json_contracts_parse_and_cover_10_doctypes(self) -> None:
		workstreams = json.loads(WORKSTREAMS_PATH.read_text(encoding="utf-8"))
		expected_doctypes = {
			"Material Request",
			"Supplier Quotation",
			"Purchase Order",
			"Quotation",
			"BOM",
			"Quality Inspection",
			"Delivery Note",
			"Sales Invoice",
			"Payment Entry",
			"Project",
		}
		self.assertEqual(set(workstreams["doctype_command_map"].keys()), expected_doctypes)
		self.assertIn("L2200952", workstreams["entity"]["excluded_closed_licences"])

		for contract in (
			"erpnext_cmd.schema.json",
			"n8n_webhook.schema.json",
			"github_hq_dispatch.schema.json",
			"whatsapp_boq_blinded.schema.json",
		):
			schema = json.loads((CONTRACTS_DIR / contract).read_text(encoding="utf-8"))
			self.assertIn("required", schema, f"Missing required keys in {contract}")

	def test_buying_swarm_and_r31_source_blinding(self) -> None:
		mr = self.cto.route(
			"create_material_request",
			project="PROJ-9TOWERS",
			items=[{"item_code": "STL-PL-20MM", "qty": 120, "uom": "Kg"}],
		)["receipt"]
		self.assertEqual(mr["exec_mode"], "shadow")
		self.assertEqual(mr["doctype"], "Material Request")
		self.assertEqual(mr["role_firewall_tag"], "BUYING_ONLY")
		self.assertTrue(mr["idempotency_key"].startswith("ges44-"))

		# Dual-track blinded WhatsApp BOQ (Track A & Track B)
		for track in ("TRACK_A_RAW_WORKSHOP", "TRACK_B_UAE_YARDS"):
			boq = self.cto.route(
				"export_whatsapp_boq_blinded",
				track=track,
				rfq_ref="GES-RFQ-9T-001",
				line_items=[
					{
						"item_code": "TWR-FLG-300",
						"description": "Tower Flange S355JR",
						"qty": 80,
						"uom": "Nos",
						"spec_standard": "EN 10204 3.1",
					}
				],
			)["receipt"]
			self.assertTrue(boq["client_redacted"])
			self.assertTrue(boq["selling_price_redacted"])
			self.assertEqual(boq["firewall_rule"], "R31")

		# Negative test: leaking client name in buying payload MUST raise FirewallViolationError
		with self.assertRaises(FirewallViolationError):
			self.cto.route(
				"create_supplier_rfq",
				rfq_ref="GES-RFQ-LEAK",
				suppliers=["Vendor-X"],
				items=[{"item_code": "X", "description": "For China Energy / AQT", "qty": 1}],
			)

	def test_sourcing_lead_blocked_from_selling(self) -> None:
		with self.assertRaises(FirewallViolationError):
			self.cto.route("create_rev1_deviation", actor="sourcing.lead@greensol.me")
		with self.assertRaises(FirewallViolationError):
			self.cto.route("create_quotation_rev0_locked", actor="sourcing.lead@greensol.me")

	def test_rev0_frozen_and_staged_email_only(self) -> None:
		rev0 = self.cto.route("create_quotation_rev0_locked")["receipt"]
		self.assertEqual(rev0["payload"]["quotation_id"], "GES-QTN-2026-AQT-001")
		self.assertAlmostEqual(rev0["payload"]["grand_total_omr_incl_vat"], 7900.000)

		with self.assertRaises(Rev0FrozenError):
			self.cto.route("create_quotation_rev0_locked", mutate_amount_omr=8500.000)

		draft = self.cto.route(
			"stage_email_artifact",
			to=["clientmanagement@greensol.me"],
			subject="REV1 Draft",
			body="Staged for review",
		)["receipt"]
		self.assertTrue(draft["staged_only"])
		self.assertFalse(draft["auto_send_allowed"])

		with self.assertRaises(FirewallViolationError):
			self.cto.route(
				"stage_email_artifact",
				to=["external@example.com"],
				subject="Forbidden",
				body="Auto-send test",
				auto_send=True,
			)

	def test_engineering_qa_holds_and_promote_to_live_gate(self) -> None:
		from gesuite_agent.guardrails import enforce_promote_to_live_gate

		qa = self.cto.route("check_qa_holds")["receipt"]
		self.assertEqual(qa["open_hold_ids"], [])
		self.assertEqual(set(qa["post_procurement_hold_ids"]), {"T-03", "T-06"})
		self.assertFalse(qa["promote_to_live_blocked"])

		trace = self.cto.route(
			"verify_traceability",
			heat_number="HT-2026-09",
			certificates=["EN 10204 3.1", "API", "NACE"],
		)["receipt"]
		self.assertTrue(trace["traceability_pass"])

		# live_gated mode succeeds once PROMOTE_TO_LIVE is unlocked and T-03/T-06 are post-procurement
		os.environ["ERP_EXEC_MODE"] = "live_gated"
		try:
			live_res = self.cto.route("create_rev1_deviation")
			self.assertEqual(live_res["exec_mode"], "live_gated")
		finally:
			os.environ["ERP_EXEC_MODE"] = "shadow"

		# Active blocking hold MUST still raise PromoteToLiveBlockedError
		with self.assertRaises(PromoteToLiveBlockedError):
			enforce_promote_to_live_gate(
				{
					"ssot": {"promote_to_live_gated": False},
					"qa_holds": [{"id": "T-03", "status": "HOLD", "blocks_promote_to_live": True}],
				}
			)

	def test_closed_licence_l2200952_rejected(self) -> None:
		with self.assertRaises(FirewallViolationError):
			self.cto.route(
				"stage_email_artifact",
				to=["ceo@greensol.me"],
				subject="Bad licence",
				body="Ref L2200952",
			)

	def test_accounting_oab_reconciliation_and_platform_contracts(self) -> None:
		oab = self.cto.route("reconcile_oab_books")["receipt"]
		self.assertAlmostEqual(oab["expected_net_omr"], 77336.950)
		self.assertAlmostEqual(oab["variance_omr"], 0.000)
		self.assertTrue(oab["reconciled"])

		vat = self.cto.route("check_vat_sme_threshold", annual_taxable_turnover_omr=85000.0)["receipt"]
		self.assertEqual(vat["vat_rate_percent"], 5.0)
		self.assertTrue(vat["vat_registration_mandatory"])

		n8n = self.cto.route("emit_n8n_payload")["receipt"]
		n8n_schema = json.loads((CONTRACTS_DIR / "n8n_webhook.schema.json").read_text(encoding="utf-8"))
		self.assertTrue(set(n8n_schema["required"]).issubset(n8n.keys()))
		self.assertEqual(n8n["sla_hours"], 24)
		self.assertTrue(n8n["staged_only"])

		hq = self.cto.route("sync_hq_state_json")["receipt"]
		hq_schema = json.loads((CONTRACTS_DIR / "github_hq_dispatch.schema.json").read_text(encoding="utf-8"))
		self.assertTrue(set(hq_schema["required"]).issubset(hq.keys()))
		self.assertGreaterEqual(len(hq["scope_gaps"]), 1)
		self.assertTrue(all(g["blocking"] is False for g in hq["scope_gaps"]))

	def test_cli_commands_smoke(self) -> None:
		commands = [
			["create-req", "--item-code", "STL-20MM", "--qty", "50"],
			["create-drawing", "--drawing-no", "GES-9T-DWG-01", "--title", "Tower Base Ring"],
			[
				"create-supplier-rfq",
				"--rfq-ref",
				"RFQ-9T-01",
				"--suppliers",
				"Oman Steel,UAE Yard A",
				"--item-code",
				"FLG-300",
				"--description",
				"S355JR Flange",
				"--qty",
				"80",
			],
			["report-query", "--report", "General Ledger"],
			["stage-rev1-mail"],
		]
		for argv in commands:
			buf = io.StringIO()
			with redirect_stdout(buf):
				rc = cli_main(argv)
			self.assertEqual(rc, 0)
			parsed = json.loads(buf.getvalue())
			self.assertIsInstance(parsed, dict)


if __name__ == "__main__":
	unittest.main()
