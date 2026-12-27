"""Unit tests for Phase 16/17 permanent auth loader, Material Manager L1-L4 search, and ERPNext workflow fixtures."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PKG_DIR.parent
WORKFLOWS_DIR = REPO_ROOT / "docs" / "gesuite" / "erp_workflows"


def _load_mod(name: str, path: Path):
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


load_erp_auth_mod = _load_mod("gesuite_load_erp_auth", PKG_DIR / "load_erp_auth.py")
mm_mod = _load_mod("gesuite_material_manager", PKG_DIR / "material_manager.py")


class TestPhase17MaterialManagerAndAuth(unittest.TestCase):
	def test_auth_loader_shadow_fallback_and_zero_secret_leak(self) -> None:
		old_k = os.environ.pop("ERPNEXT_API_KEY", None)
		old_s = os.environ.pop("ERPNEXT_API_SECRET", None)
		try:
			headers, status = load_erp_auth_mod.load_erp_auth()
			self.assertNotIn("Authorization", headers)
			self.assertEqual(status.source, "shadow_fallback")
			self.assertEqual(status.exec_mode, "shadow")
			self.assertTrue(status.r24_body_peek_only)
			self.assertIn(
				status.mail_channel,
				{"GMAIL_CONNECTED", "R24_IMAP_READONLY", "PENDING_GMAIL_EXTRACT"},
			)
		finally:
			if old_k is not None:
				os.environ["ERPNEXT_API_KEY"] = old_k
			if old_s is not None:
				os.environ["ERPNEXT_API_SECRET"] = old_s

	def test_auth_loader_env_precedence_never_exposes_secret_in_public_dict(self) -> None:
		os.environ["ERPNEXT_API_KEY"] = "test_key_123"
		os.environ["ERPNEXT_API_SECRET"] = "test_secret_xyz"
		try:
			headers, status = load_erp_auth_mod.load_erp_auth()
			self.assertTrue(status.authenticated)
			self.assertEqual(status.source, "env")
			self.assertIn("Authorization", headers)
			pub = json.dumps(status.to_public_dict())
			self.assertNotIn("test_key_123", pub)
			self.assertNotIn("test_secret_xyz", pub)
		finally:
			os.environ.pop("ERPNEXT_API_KEY", None)
			os.environ.pop("ERPNEXT_API_SECRET", None)

	def test_laddered_search_and_r31_hydration(self) -> None:
		ladder = mm_mod.run_laddered_search()
		self.assertEqual(ladder["levels"]["L1_exact_part_ref"]["hit_count"], 0)
		self.assertIn("Marine Pumps & Spares", ladder["levels"]["L4_hierarchy_check"]["missing"])

		bundle = mm_mod.build_hydration_bundle(ladder)
		self.assertEqual(bundle["r31_hits"], 0)
		self.assertEqual(bundle["item"]["item_code"], "FP-SP-250-700-M")
		self.assertTrue(bundle["item"]["custom_attributes"]["bearing_housing_serial_required"])
		self.assertTrue(bundle["staged_client_draft"]["staged_only"])
		self.assertFalse(bundle["staged_client_draft"]["auto_send_allowed"])

		with self.assertRaises(ValueError):
			mm_mod.assert_r31_clean({"note": "Contains Line-X coating"})

	def test_native_erpnext_workflow_fixtures_parse_and_pass_r31(self) -> None:
		expected = (
			"server_script_laddered_catalog_search.json",
			"server_script_item_hydration_r31_guard.json",
			"workflow_rfq_clarification_staging.json",
			"fixture_fp_sp_250_700_m.json",
		)
		for fname in expected:
			data = json.loads((WORKFLOWS_DIR / fname).read_text(encoding="utf-8"))
			self.assertIsInstance(data, dict)
			if fname != "server_script_item_hydration_r31_guard.json":
				self.assertEqual(mm_mod.assert_r31_clean(data), 0)
		wf = json.loads(
			(WORKFLOWS_DIR / "workflow_rfq_clarification_staging.json").read_text(encoding="utf-8")
		)
		self.assertEqual(wf["send_email_alert"], 0)
