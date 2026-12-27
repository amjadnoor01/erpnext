"""Unit tests for Phase 19 GitHub App 6398358 converged S2C spine, alternate discovery, and landed cost engine."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = APP_ROOT / "erp_workflows"


def _load(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


alt_mod = _load("test_sku_alt", APP_ROOT / "src" / "sku_alternate_engine.py")
cost_mod = _load("test_landed_cost", APP_ROOT / "src" / "landed_cost_engine.py")
engine_mod = _load("test_gesuite_engine", APP_ROOT / "src" / "gesuite_app_engine.py")


class TestPhase19ConvergedS2C(unittest.TestCase):
	def test_landed_cost_formula_exact_omr_3dp(self) -> None:
		res = cost_mod.calculate_landed_cost(
			cost_mod.LandedCostInput(
				scenario_name="Unit Test 1000 OMR",
				base_item_omr=1000.0,
				dhl_door_to_door_omr=100.0,
				mod_duty_exempt=False,
				ordering_lead_days=14,
				dhl_transit_days=6,
				installation_commissioning_days=5,
				rno_payment_terms_days=60,
			)
		)
		# CIF = 1100, Duty 5% = 55.000, VAT 5% of 1155 = 57.750, Principal = 1212.750
		# Total cycle = 85 days -> Financing = 1212.750 * 0.10 * (85/365) = 28.242
		# Total = 1212.750 + 28.242 = 1240.992
		self.assertEqual(res["cycle_days"]["total_cycle_days"], 85)
		self.assertEqual(res["numeric"]["rop_bayan_duty_omr"], 55.0)
		self.assertEqual(res["numeric"]["vat_5pct_omr"], 57.75)
		self.assertEqual(res["numeric"]["financing_10pct_pa_omr"], 28.242)
		self.assertEqual(res["numeric"]["total_landed_all_in_omr"], 1240.992)

	def test_mod_duty_exemption_sets_duty_zero(self) -> None:
		res = cost_mod.calculate_landed_cost(
			cost_mod.LandedCostInput(
				scenario_name="MOD Exempt",
				base_item_omr=1000.0,
				dhl_door_to_door_omr=100.0,
				mod_duty_exempt=True,
			)
		)
		self.assertEqual(res["numeric"]["rop_bayan_duty_omr"], 0.0)
		self.assertEqual(res["numeric"]["vat_5pct_omr"], 55.0)

	def test_r31_segregation_on_alternate_discovery(self) -> None:
		data = alt_mod.discover_alternates_for_sku("FP-SP-250-700-M")
		self.assertEqual(len(data["internal_matrix_permlevel_1"]), 3)
		self.assertEqual(alt_mod.assert_client_safe_r31(data["client_safe_projection"]), 0)
		with self.assertRaises(ValueError):
			alt_mod.assert_client_safe_r31({"text": "Water Mota UK pump"})

	def test_converged_engine_and_workflow_fixtures(self) -> None:
		os.environ["ERP_EXEC_MODE"] = "shadow"
		out = engine_mod.run_converged_s2c_pipeline("FP-SP-250-700-M")
		self.assertEqual(out["github_app"]["app_id"], 6398358)
		self.assertEqual(out["r31_external_hits"], 0)
		self.assertTrue(out["outbound_staged_only"])

		for fname in (
			"custom_fields_item_spec_cells.json",
			"server_script_landed_dhl_calc.json",
		):
			doc = json.loads((WORKFLOWS_DIR / fname).read_text(encoding="utf-8"))
			self.assertIsInstance(doc, dict)
