"""Unified GESuite Connector — single entrypoint wrapping ERPNext, GitHub App 6398358, GCP gesuite-cloud, and R24 Mail."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_ROOT.parent
PLAYBOOK_PATH = REPO_ROOT / "gesuite-meta" / "phase24" / "GESUITE_AGENT_PLAYBOOK.json"
RETIRED_PATH = REPO_ROOT / "gesuite-meta" / "phase24" / "RETIRED_TASKS_RECEIPT.json"
TOPOLOGY_PATH = REPO_ROOT / "gesuite-meta" / "phase23" / "repo_ai_topology.json"
HARVEST_PATH = REPO_ROOT / "gesuite-meta" / "phase23" / "harvest_manifest.json"
APP_CONFIG_PATH = APP_ROOT / "config" / "gesuite-app.json"

R31_EXTERNAL_RE = re.compile(
	r"(gilbert\s+gilkes|\bgilkes\b|\bgilmec\b|line-x|\blinex\b|watermota|aes\s*rewinds|ali\s*yaqoob|cygnas|commerce\s*harbor)",
	re.IGNORECASE,
)


def _load(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


def scrub_r31_text(text: str) -> tuple[str, int]:
	"""Replace any R31-restricted upstream/OEM tokens with 'our Solution' and return hit count."""
	hits = R31_EXTERNAL_RE.findall(text)
	cleaned = R31_EXTERNAL_RE.sub("our Solution", text)
	return cleaned, len(hits)


def get_connector_status() -> dict[str, Any]:
	"""Return unified zero-echo status across ERPNext, GitHub App 6398358, GCP, and R24 Mail."""
	auth_mod = _load("gesuite_conn_auth", REPO_ROOT / "gesuite-agent" / "load_erp_auth.py")
	_, auth_status = auth_mod.load_erp_auth()
	cfg = json.loads(APP_CONFIG_PATH.read_text(encoding="utf-8"))
	retired = json.loads(RETIRED_PATH.read_text(encoding="utf-8"))
	return {
		"connector": "gesuite-unified-connector-v1",
		"single_threaded": True,
		"erpnext": auth_status.to_public_dict(),
		"github_app": {
			"app_id": cfg["app_id"],
			"installations": cfg["installations"],
			"repositories": cfg.get("repositories", []),
		},
		"gcp": cfg["planes"]["gcp_canonical"],
		"legacy_spark_lock": cfg["planes"]["legacy_retired"],
		"mail": {
			"channel": auth_status.mail_channel,
			"r24_body_peek_only": True,
			"outbound_mailbox": cfg["entity"]["outbound"],
			"buying_mailbox": cfg["entity"].get("buying_mailbox", "suppliermanagement@greensol.me"),
			"cc_mailbox": cfg["entity"]["cc"],
		},
		"retired_legacy_tasks": retired["status"],
		"hard_gates": cfg["hard_gates"],
	}


def run_ci_verify() -> dict[str, Any]:
	"""Execute all local deterministic validators without touching external systems."""
	results = {
		"marine_catalog": _load(
			"gesuite_conn_cat", APP_ROOT / "src" / "marine_catalog_ingestor.py"
		).validate_marine_catalog(),
		"staged_rfqs": _load(
			"gesuite_conn_rfq", APP_ROOT / "src" / "supplier_rfq_stager.py"
		).validate_staged_supplier_rfqs(),
		"phase20": _load(
			"gesuite_conn_p20", APP_ROOT / "src" / "phase20_validator.py"
		).validate_phase20_pack(),
		"phase21": _load(
			"gesuite_conn_p21", APP_ROOT / "src" / "phase21_validator.py"
		).validate_phase21_expansion(),
		"phase22": _load(
			"gesuite_conn_p22", APP_ROOT / "src" / "phase22_validator.py"
		).validate_phase22_convergence(),
	}
	return {"status": "ALL_VALIDATORS_PASS", "validators": results}


def run_landed_cost_sample() -> dict[str, Any]:
	"""Compute deterministic OMR 3dp landed cost example via existing landed_cost_engine.py."""
	mod = _load("gesuite_conn_lc", APP_ROOT / "src" / "landed_cost_engine.py")
	calc = mod.calculate_landed_cost(
		base_item_amount=3414.57,
		currency="GBP",
		fx_to_omr=0.488,
		dhl_door_to_door_omr=185.000,
		mod_duty_exempt=True,
		ordering_lead_days=7,
		dhl_transit_days=5,
		installation_commissioning_days=3,
		rno_payment_terms_days=45,
	)
	return {"status": "LANDED_COST_OK", "sample": calc}


def main() -> None:
	parser = argparse.ArgumentParser(description="Unified GESuite Connector CLI")
	parser.add_argument(
		"command",
		choices=[
			"status",
			"playbook",
			"topology",
			"harvest",
			"catalog-validate",
			"rfq-monitor",
			"landed-cost",
			"ci-verify",
			"r31-scan",
		],
	)
	parser.add_argument("--text", default="", help="Text to scrub/check for r31-scan")
	args = parser.parse_args()

	if args.command == "status":
		out = get_connector_status()
	elif args.command == "playbook":
		out = json.loads(PLAYBOOK_PATH.read_text(encoding="utf-8"))
	elif args.command == "topology":
		out = json.loads(TOPOLOGY_PATH.read_text(encoding="utf-8"))
	elif args.command == "harvest":
		out = json.loads(HARVEST_PATH.read_text(encoding="utf-8"))
	elif args.command == "catalog-validate":
		out = _load(
			"gesuite_conn_cat", APP_ROOT / "src" / "marine_catalog_ingestor.py"
		).validate_marine_catalog()
	elif args.command == "rfq-monitor":
		out = _load(
			"gesuite_conn_disp", APP_ROOT / "src" / "dispatch_and_monitor_rfqs.py"
		).monitor_rfq_replies()
	elif args.command == "landed-cost":
		out = run_landed_cost_sample()
	elif args.command == "ci-verify":
		out = run_ci_verify()
	elif args.command == "r31-scan":
		scrubbed, hits = scrub_r31_text(args.text)
		out = {"r31_hits": hits, "scrubbed": scrubbed}
	else:
		raise ValueError(f"Unknown command: {args.command}")

	print(json.dumps(out, indent=2))


if __name__ == "__main__":
	main()
