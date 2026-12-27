"""Unit tests for Phase 20 Supplier Portal Registry, Topology Diagrams & Antigravity Bite-Command Pack."""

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


p20 = _load("test_phase20_validator_mod", APP_ROOT / "src" / "phase20_validator.py")


class TestPhase20Pack(unittest.TestCase):
	def test_phase20_registry_topology_and_bite_commands_valid(self) -> None:
		res = p20.validate_phase20_pack()
		self.assertEqual(res["status"], "PHASE20_VALID")
		self.assertGreaterEqual(res["portals_registered"], 11)
		self.assertGreaterEqual(res["bite_commands"], 14)
		self.assertEqual(res["erpnext_modules_mapped"], 11)
		self.assertEqual(res["plaintext_secrets_found"], 0)
		self.assertGreater(res["svg_bytes"], 1000)


if __name__ == "__main__":
	unittest.main()
