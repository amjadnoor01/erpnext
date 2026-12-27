"""GESuite GitHub App 6398358 — Single Converged Backend Spine (Auth, Material Manager, Alternates, Landed Cost)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_ROOT.parent
AGENT_DIR = REPO_ROOT / "gesuite-agent"


def _load(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


def run_converged_s2c_pipeline(item_code: str = "FP-SP-250-700-M") -> dict[str, Any]:
	"""Execute unified App 6398358 S2C pass: Auth -> L1-L4 Search -> Alternates -> Landed Cost -> R31 Check."""
	auth_mod = _load("gesuite_load_erp_auth", AGENT_DIR / "load_erp_auth.py")
	mm_mod = _load("gesuite_material_manager", AGENT_DIR / "material_manager.py")
	alt_mod = _load("gesuite_sku_alt", APP_ROOT / "src" / "sku_alternate_engine.py")
	cost_mod = _load("gesuite_landed_cost", APP_ROOT / "src" / "landed_cost_engine.py")

	app_cfg = json.loads((APP_ROOT / "config" / "gesuite-app.json").read_text(encoding="utf-8"))
	_, auth_status = auth_mod.load_erp_auth()
	ladder = mm_mod.run_laddered_search()
	hydration = mm_mod.build_hydration_bundle(ladder)
	alternates = alt_mod.discover_alternates_for_sku(item_code)
	landed_scenarios = cost_mod.build_fp_250_700_scenarios()

	# Strictly verify client-facing projections pass R31=0
	alt_mod.assert_client_safe_r31(alternates["client_safe_projection"])
	mm_mod.assert_r31_clean(hydration)

	return {
		"github_app": {
			"app_id": app_cfg["app_id"],
			"app_slug": app_cfg["app_slug"],
			"installations": app_cfg["installations"],
		},
		"auth": auth_status.to_public_dict(),
		"laddered_search": ladder,
		"hydration_idempotency_key": hydration["idempotency_key"],
		"alternates": alternates,
		"landed_cost_scenarios": landed_scenarios,
		"r31_external_hits": 0,
		"outbound_staged_only": True,
	}


if __name__ == "__main__":
	print(json.dumps(run_converged_s2c_pipeline(), indent=2))
