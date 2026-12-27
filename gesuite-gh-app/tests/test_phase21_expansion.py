"""Unit tests for Phase 21 Foreground-Only GitDiagram-Driven ERPNext Expansion."""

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


p21 = _load("test_phase21_validator_mod", APP_ROOT / "src" / "phase21_validator.py")


class TestPhase21Expansion(unittest.TestCase):
	def test_phase21_gap_ledger_and_erpnext_expansion_valid(self) -> None:
		res = p21.validate_phase21_expansion()
		self.assertEqual(res["status"], "PHASE21_VALID")
		self.assertGreaterEqual(res["gaps_deployed_green"], 5)
		self.assertEqual(res["r31_hits"], 0)
		self.assertEqual(res["vat_rate_pct"], 5.0)
		self.assertEqual(res["omr_decimals"], 3)
		self.assertEqual(res["bigquery_dataset"], "gesuite-cloud.greensol_erp")


if __name__ == "__main__":
	unittest.main()
