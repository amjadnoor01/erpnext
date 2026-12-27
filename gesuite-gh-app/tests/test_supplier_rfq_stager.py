"""Unit tests for staged supplier RFQs (63mm top-ported marine pump + separate repair kit)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


stager = _load("test_supplier_rfq_stager_mod", APP_ROOT / "src" / "supplier_rfq_stager.py")
dispatcher = _load("test_dispatch_monitor_mod", APP_ROOT / "src" / "dispatch_and_monitor_rfqs.py")


class TestSupplierRFQStager(unittest.TestCase):
	def test_all_7_staged_rfqs_pass_word_level_audit(self) -> None:
		res = stager.validate_staged_supplier_rfqs()
		self.assertEqual(res["status"], "STAGED_VALID")
		self.assertEqual(res["sender"], "suppliermanagement@greensol.me")
		self.assertIn("ceo@greensol.me", res["cc"])
		self.assertTrue(res["staged_only"])
		self.assertFalse(res["auto_send_allowed"])
		self.assertEqual(res["supplier_dispatches_validated"], 7)
		self.assertEqual(res["client_leaks"], 0)
		self.assertEqual(res["urgency_hits"], 0)
		self.assertEqual(res["oem_brand_hype_hits"], 0)

	def test_dispatcher_and_monitor_honest_boundary(self) -> None:
		dry = dispatcher.dispatch_and_log_rfqs(execute=False)
		self.assertEqual(dry["mode"], "SHADOW_DRY_RUN")
		self.assertEqual(dry["emails_sent"], 0)
		self.assertEqual(len(dry["email_dispatches_ready"]), 6)
		self.assertEqual(len(dry["portal_inquiries_manual"]), 1)

		mon = dispatcher.monitor_rfq_replies()
		self.assertIn(mon["mode"], {"BLOCKED_NO_LIVE_ERP_AUTH", "LIVE_MONITORED"})


if __name__ == "__main__":
	unittest.main()
