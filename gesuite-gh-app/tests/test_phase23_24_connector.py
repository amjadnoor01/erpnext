"""Unit tests for Phase 23/24 Unified GESuite Connector, Harvest, Topology, Cockpit & Playbook."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_ROOT.parent


def _load(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


conn = _load("test_gesuite_connector_mod", APP_ROOT / "src" / "gesuite_connector.py")


class TestPhase23And24Connector(unittest.TestCase):
	def test_connector_status_and_retired_tasks(self) -> None:
		st = conn.get_connector_status()
		self.assertEqual(st["connector"], "gesuite-unified-connector-v1")
		self.assertTrue(st["single_threaded"])
		self.assertEqual(st["github_app"]["app_id"], 6398358)
		self.assertEqual(st["retired_legacy_tasks"], "RETIRED_SUPERSEDED_BY_GESUITE_CONNECTOR")
		self.assertTrue(st["mail"]["r24_body_peek_only"])
		self.assertFalse(st["hard_gates"]["auto_send_allowed"])

	def test_r31_scrub_and_all_validators_pass(self) -> None:
		cleaned, hits = conn.scrub_r31_text("Gilkes Line-X Cygnas pump")
		self.assertEqual(hits, 3)
		self.assertNotIn("Gilkes", cleaned)
		self.assertIn("our Solution", cleaned)

		ci = conn.run_ci_verify()
		self.assertEqual(ci["status"], "ALL_VALIDATORS_PASS")

	def test_phase23_topology_cockpit_and_phase24_playbook(self) -> None:
		topo = json.loads((REPO_ROOT / "gesuite-meta" / "phase23" / "repo_ai_topology.json").read_text())
		self.assertEqual(len(topo["rfq_to_paid_invoice_pipeline"]), 11)
		playbook = json.loads(
			(REPO_ROOT / "gesuite-meta" / "phase24" / "GESUITE_AGENT_PLAYBOOK.json").read_text()
		)
		self.assertEqual(len(playbook["planes"]), 8)
		cockpit = (REPO_ROOT / "gesuite-meta" / "phase23" / "cockpit" / "index.html").read_text()
		self.assertIn("RFQ-TO-PAID-INVOICE", cockpit)
		self.assertEqual(conn.scrub_r31_text(cockpit)[1], 0)
		self.assertTrue((REPO_ROOT / "docs" / "wiki" / "GESuite-Connector-Playbook.md").is_file())


if __name__ == "__main__":
	unittest.main()
