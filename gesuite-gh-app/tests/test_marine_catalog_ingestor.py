"""Unit tests for GESuite Direct Marine Catalog, Suppliers, Parent-Child BOMs & Ex-Stock Price Lists."""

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


ingestor = _load("test_marine_ingestor", APP_ROOT / "src" / "marine_catalog_ingestor.py")


class TestMarineCatalogIngestion(unittest.TestCase):
	def test_master_catalog_invariants_and_r31_clean(self) -> None:
		summary = ingestor.validate_marine_catalog()
		self.assertEqual(summary["status"], "VALID")
		self.assertEqual(summary["sourcing_mode"], "DIRECT_FROM_GES_OMAN")
		self.assertEqual(summary["r31_client_facing_hits"], 0)
		self.assertGreaterEqual(summary["counts"]["suppliers"], 7)
		self.assertGreaterEqual(summary["counts"]["stock_items"], 9)
		self.assertGreaterEqual(summary["counts"]["verified_ex_stock_prices"], 8)
		self.assertEqual(summary["counts"]["bom_parent_child_links"], 2)
