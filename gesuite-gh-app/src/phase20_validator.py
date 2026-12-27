"""GESuite Phase 20 Validator — verifies supplier portal registry, Mermaid/SVG topology, and Antigravity bite-command JSON."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PHASE20_DIR = REPO_ROOT / "gesuite-meta" / "phase20"

SECRET_LEAK_RE = re.compile(
	r"(github_pat_|ghp_|AIza[0-9A-Za-z\-_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN\s+PRIVATE\s+KEY-----|password\s*[:=]\s*['\"][^'\"]+['\"])",
	re.IGNORECASE,
)

REQUIRED_COMMAND_KEYS = {
	"action_id",
	"module",
	"plane",
	"r31_scope",
	"requires_go",
	"command_or_endpoint",
	"expected_receipt",
}

REQUIRED_ERPNEXT_MODULES = (
	"Accounting",
	"Buying",
	"Selling",
	"Stock",
	"Assets",
	"Projects",
	"CRM",
	"Manufacturing",
	"Quality",
	"HR",
	"Subcontracting",
)


def validate_phase20_pack(phase20_dir: Path = PHASE20_DIR) -> dict[str, Any]:
	"""Validate all Phase 20 files for schema completeness, zero plaintext credentials, and 11-module coverage."""
	portals_path = phase20_dir / "supplier_portals_registry.json"
	commands_path = phase20_dir / "antigravity_bite_commands.json"
	mmd_path = phase20_dir / "gesuite_erpnext_topology.mmd"
	svg_path = phase20_dir / "gesuite_erpnext_topology.svg"

	for p in (portals_path, commands_path, mmd_path, svg_path):
		if not p.is_file():
			raise FileNotFoundError(f"Missing Phase 20 artifact: {p}")
		raw = p.read_text(encoding="utf-8")
		if SECRET_LEAK_RE.search(raw):
			raise ValueError(f"Secret/credential pattern detected in {p.name}")

	portals_data = json.loads(portals_path.read_text(encoding="utf-8"))
	if portals_data["security_policy"]["plaintext_credentials_stored"] is not False:
		raise ValueError("plaintext_credentials_stored must be False")
	if portals_data["buyer_entity"]["buying_mailbox"] != "suppliermanagement@greensol.me":
		raise ValueError("buying_mailbox must be suppliermanagement@greensol.me")
	portals = portals_data.get("portals", [])
	if len(portals) < 10:
		raise ValueError(f"Expected >=10 verified supplier portals, found {len(portals)}")

	commands_data = json.loads(commands_path.read_text(encoding="utf-8"))
	cmds = commands_data.get("commands", [])
	if len(cmds) < 10:
		raise ValueError(f"Expected >=10 bite-size commands, found {len(cmds)}")
	for cmd in cmds:
		missing = REQUIRED_COMMAND_KEYS - set(cmd.keys())
		if missing:
			raise ValueError(f"Command {cmd.get('action_id')} missing keys: {missing}")

	mmd_text = mmd_path.read_text(encoding="utf-8")
	svg_text = svg_path.read_text(encoding="utf-8")
	if not svg_text.lstrip().startswith("<svg") or "</svg>" not in svg_text:
		raise ValueError("gesuite_erpnext_topology.svg is not a valid SVG document")
	for mod in REQUIRED_ERPNEXT_MODULES:
		if mod not in mmd_text or mod not in svg_text:
			raise ValueError(f"ERPNext module '{mod}' missing from topology diagram")
	if "6398358" not in mmd_text or "6398358" not in svg_text:
		raise ValueError("GitHub App 6398358 missing from topology diagram")

	return {
		"status": "PHASE20_VALID",
		"portals_registered": len(portals),
		"bite_commands": len(cmds),
		"erpnext_modules_mapped": len(REQUIRED_ERPNEXT_MODULES),
		"plaintext_secrets_found": 0,
		"svg_bytes": len(svg_text.encode("utf-8")),
	}


if __name__ == "__main__":
	print(json.dumps(validate_phase20_pack(), indent=2))
