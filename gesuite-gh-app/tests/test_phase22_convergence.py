"""Unit tests for Phase 22 Auth Hydration & GitHub App 6398358 3-Repo Convergence."""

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


p22 = _load("test_phase22_validator_mod", APP_ROOT / "src" / "phase22_validator.py")


class TestPhase22Convergence(unittest.TestCase):
	def test_phase22_app_6398358_and_webhook_fixtures_valid(self) -> None:
		res = p22.validate_phase22_convergence()
		self.assertEqual(res["status"], "PHASE22_VALID")
		self.assertEqual(res["app_id"], 6398358)
		self.assertEqual(res["repos_bound"], 3)
		self.assertEqual(res["server_scripts"], ["gesuite.github.callback", "gesuite.github.webhook"])
		self.assertEqual(res["plaintext_secrets_found"], 0)


if __name__ == "__main__":
	unittest.main()
