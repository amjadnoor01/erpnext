"""GESuite Phase 22 Validator — verifies GitHub App 6398358 3-repo convergence, webhook/callback fixtures, and zero secret leaks."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
APP_CONFIG_PATH = REPO_ROOT / "gesuite-gh-app" / "config" / "gesuite-app.json"
INTEGRATION_PATH = (
	REPO_ROOT / "gesuite-gh-app" / "erp_workflows" / "phase22_github_app_6398358_integration.json"
)
READINESS_PATH = REPO_ROOT / "gesuite-meta" / "phase22" / "auth_and_app_readiness.json"

SECRET_LEAK_RE = re.compile(
	r"(github_pat_|ghp_|AIza[0-9A-Za-z\-_]{20,}|-----BEGIN\s+RSA\s+PRIVATE\s+KEY-----|-----BEGIN\s+PRIVATE\s+KEY-----)",
	re.IGNORECASE,
)

EXPECTED_REPOS = {
	"Green-Energy-Solutions-LLC/GESuite",
	"amjadnoor01/GESuite-GH-ControlPlane",
	"amjadnoor01/erpnext",
}


def validate_phase22_convergence() -> dict[str, Any]:
	"""Validate GitHub App 6398358 3-repo convergence, webhook/callback alignment, and zero secret leaks."""
	for path in (APP_CONFIG_PATH, INTEGRATION_PATH, READINESS_PATH):
		raw = path.read_text(encoding="utf-8")
		if SECRET_LEAK_RE.search(raw):
			raise ValueError(f"Secret pattern detected in {path.name}")

	cfg = json.loads(APP_CONFIG_PATH.read_text(encoding="utf-8"))
	integ = json.loads(INTEGRATION_PATH.read_text(encoding="utf-8"))
	readiness = json.loads(READINESS_PATH.read_text(encoding="utf-8"))

	if cfg["app_id"] != 6398358 or integ["github_app"]["app_id"] != 6398358:
		raise ValueError("GitHub App ID must be 6398358")
	if set(cfg.get("repositories", [])) != EXPECTED_REPOS:
		raise ValueError("gesuite-app.json must bind all 3 canonical repos")
	if cfg.get("webhook_url") != "https://erp.greensol.me/api/method/gesuite.github.webhook":
		raise ValueError("webhook_url mismatch")
	if cfg.get("callback_url") != "https://erp.greensol.me/api/method/gesuite.github.callback":
		raise ValueError("callback_url mismatch")
	if cfg.get("converged_workflow") != ".github/workflows/gesuite-app-s2c.yml":
		raise ValueError("converged_workflow must be .github/workflows/gesuite-app-s2c.yml")

	api_methods = {s["api_method"] for s in integ["erpnext_server_scripts"]}
	if api_methods != {"gesuite.github.webhook", "gesuite.github.callback"}:
		raise ValueError(f"Unexpected Server Script API methods: {api_methods}")

	if readiness.get("plaintext_secrets_echoed") is not False:
		raise ValueError("plaintext_secrets_echoed must be False")

	return {
		"status": "PHASE22_VALID",
		"app_id": 6398358,
		"repos_bound": len(EXPECTED_REPOS),
		"server_scripts": sorted(api_methods),
		"probes_recorded": len(readiness["probes"]),
		"plaintext_secrets_found": 0,
	}


if __name__ == "__main__":
	print(json.dumps(validate_phase22_convergence(), indent=2))
