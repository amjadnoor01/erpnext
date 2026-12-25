"""GESuite v4.4 Guardrails, SSOT Loader, Firewalls (R31 / Gate M1 / MC-TSC/R32), and Action Receipts."""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = REPO_ROOT / "docs" / "gesuite" / "dashboard_state.json"
WORKSTREAMS_PATH = Path(__file__).resolve().parent / "schemas" / "workstreams.json"
CONTRACTS_DIR = Path(__file__).resolve().parent / "contracts"

BLINDED_CLIENT_PATTERNS = (
	re.compile(r"\bAQT\b", re.IGNORECASE),
	re.compile(r"Al\s+Qasaem", re.IGNORECASE),
	re.compile(r"CUST-AQT-001", re.IGNORECASE),
	re.compile(r"China\s+Energy", re.IGNORECASE),
	re.compile(r"GES-QTN-2026-AQT-001", re.IGNORECASE),
)

FORBIDDEN_BUYING_KEYS = {
	"customer",
	"customer_name",
	"client_name",
	"selling_price",
	"selling_rate",
	"grand_total_omr",
	"selling_price_list",
}


class FirewallViolationError(PermissionError):
	"""Raised when an action violates R31 source-blinding, role isolation, or closed-licence rules."""


class Rev0FrozenError(ValueError):
	"""Raised when an action attempts to mutate the frozen REV0 quotation."""


class PromoteToLiveBlockedError(RuntimeError):
	"""Raised when PROMOTE_TO_LIVE is attempted while QA holds or CEO sign-off are unresolved."""


def load_dashboard_state(path: Path = STATE_PATH) -> dict[str, Any]:
	return json.loads(path.read_text(encoding="utf-8"))


def load_workstreams(path: Path = WORKSTREAMS_PATH) -> dict[str, Any]:
	return json.loads(path.read_text(encoding="utf-8"))


def get_exec_mode() -> str:
	mode = os.environ.get("ERP_EXEC_MODE", "shadow").strip().lower()
	if mode not in {"shadow", "dry_run", "live_gated"}:
		raise ValueError(f"Unsupported ERP_EXEC_MODE: {mode}")
	return mode


def utc_now_iso() -> str:
	return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_idempotency_key(swarm: str, action: str, payload: dict[str, Any]) -> str:
	canonical = json.dumps(
		{"swarm": swarm, "action": action, "payload": payload},
		sort_keys=True,
		separators=(",", ":"),
	)
	digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
	return f"ges44-{digest}"


def enforce_closed_licence_exclusion(data: Any) -> None:
	serialized = json.dumps(data, sort_keys=True)
	if "L2200952" in serialized:
		raise FirewallViolationError(
			"Closed licence L2200952 is permanently excluded under Gate M1 / statutory guardrails."
		)


def enforce_actor_role_firewall(actor: str, doctype: str, swarm: str) -> None:
	normalized = actor.strip().lower()
	if normalized == "sourcing.lead@greensol.me":
		if swarm == "selling_crm_swarm" or doctype in {"Quotation", "Sales Invoice", "Delivery Note"}:
			raise FirewallViolationError(
				f"R31 Violation: {actor} is strictly blinded from Selling, client names, and selling prices."
			)


def enforce_r31_blinding(payload: dict[str, Any]) -> None:
	for key in payload:
		if key.lower() in FORBIDDEN_BUYING_KEYS:
			raise FirewallViolationError(
				f"R31 Blinding Violation: forbidden selling/client field '{key}' in sourcing payload."
			)
	text = json.dumps(payload, sort_keys=True)
	for pattern in BLINDED_CLIENT_PATTERNS:
		if pattern.search(text):
			raise FirewallViolationError(
				f"R31 Blinding Violation: client/quotation identifier matched '{pattern.pattern}' in blinded sourcing payload."
			)


def enforce_promote_to_live_gate(state: dict[str, Any]) -> None:
	blocking_holds = [
		h["id"]
		for h in state.get("qa_holds", [])
		if h.get("blocks_promote_to_live", False) and h.get("status") != "CLEARED"
	]
	if blocking_holds or state.get("ssot", {}).get("promote_to_live_gated", True):
		raise PromoteToLiveBlockedError(
			f"PROMOTE_TO_LIVE is strictly gated. Blocking QA holds: {blocking_holds}; CEO sign-off required."
		)


def build_erpnext_command_envelope(
	*,
	actor: str,
	swarm: str,
	doctype: str,
	action: str,
	cost_center: str,
	role_firewall_tag: str,
	payload: dict[str, Any],
	exec_mode: str | None = None,
) -> dict[str, Any]:
	mode = exec_mode or get_exec_mode()
	enforce_closed_licence_exclusion(payload)
	enforce_actor_role_firewall(actor, doctype, swarm)
	if mode == "live_gated":
		enforce_promote_to_live_gate(load_dashboard_state())

	return {
		"schema_version": "4.4.0",
		"idempotency_key": make_idempotency_key(swarm, action, payload),
		"exec_mode": mode,
		"actor": actor,
		"swarm": swarm,
		"doctype": doctype,
		"action": action,
		"cost_center": cost_center,
		"role_firewall_tag": role_firewall_tag,
		"payload": payload,
		"created_at": utc_now_iso(),
	}
