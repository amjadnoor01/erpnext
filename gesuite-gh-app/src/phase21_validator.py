"""GESuite Phase 21 Validator — enforces gap ledger closure, draft gates (docstatus=0), R31=0, VAT 5.0% / OMR 3dp, and serial gates."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GAP_LEDGER_PATH = REPO_ROOT / "gesuite-meta" / "phase21" / "topology_gap_ledger.json"
EXPANSION_PATH = REPO_ROOT / "gesuite-gh-app" / "erp_workflows" / "phase21_erpnext_expansion.json"

R31_FORBIDDEN_RE = re.compile(
	r"(gilbert\s+gilkes|\bgilkes\b|\bgilmec\b|line-x|\blinex\b|watermota|aes\s*rewinds|ali\s*yaqoob|cygnas)",
	re.IGNORECASE,
)


def validate_phase21_expansion(
	gap_path: Path = GAP_LEDGER_PATH,
	exp_path: Path = EXPANSION_PATH,
) -> dict[str, Any]:
	"""Verify all Phase 21 gaps, hard locks, draft gates, and R31=0 invariants."""
	gap_raw = gap_path.read_text(encoding="utf-8")
	exp_raw = exp_path.read_text(encoding="utf-8")

	for name, text in (("topology_gap_ledger.json", gap_raw), ("phase21_erpnext_expansion.json", exp_raw)):
		hits = R31_FORBIDDEN_RE.findall(text)
		if hits:
			raise ValueError(f"R31 forbidden token in {name}: {hits}")

	gap_data = json.loads(gap_raw)
	exp_data = json.loads(exp_raw)

	if gap_data["hard_locks"]["auto_send_allowed"] is not False:
		raise ValueError("auto_send_allowed must be False")
	if gap_data["hard_locks"]["r31_external_hits"] != 0:
		raise ValueError("r31_external_hits must be 0")

	closed = gap_data.get("gaps_closed", [])
	if len(closed) < 5 or any(g.get("status") != "DEPLOYED_GREEN" for g in closed):
		raise ValueError("All 5 Phase 21 gaps must be DEPLOYED_GREEN")

	# Verify SAL-QTN-2026-00039 and SAL-ORD-2026-00026 stay Draft (docstatus=0)
	gates = {g["name"]: g for g in exp_data["crm_selling_clm"]["draft_gates"]}
	for req_doc in ("SAL-QTN-2026-00039", "SAL-ORD-2026-00026"):
		if req_doc not in gates:
			raise ValueError(f"Missing draft gate for {req_doc}")
		if gates[req_doc]["docstatus"] != 0 or gates[req_doc]["staged_only"] is not True:
			raise ValueError(f"{req_doc} must remain docstatus=0 and staged_only=True")

	# Verify P2P no fabricated prices & R31 guard
	p2p = exp_data["p2p_supplier_intake"]
	if p2p["allow_fabricated_prices"] is not False or p2p["r31_waiver_guard_enabled"] is not True:
		raise ValueError("P2P intake must forbid fabricated prices and enforce R31 guard")

	# Verify bearing_housing_serial_required=1 on PROJ-MOD-01 / FP-SP-250-700-M
	projs = {p["project"]: p for p in exp_data["projects_mfg_quality_assets"]["projects"]}
	if projs["PROJ-MOD-01"]["bearing_housing_serial_required"] != 1:
		raise ValueError("PROJ-MOD-01 must enforce bearing_housing_serial_required=1")

	# Verify Accounting VAT 5.0%, OMR 3dp, Email Queue bad_count=0, BigQuery dataset
	acc = exp_data["accounting_and_bq_sync"]
	if acc["vat_rate_pct"] != 5.0 or acc["omr_decimals"] != 3 or acc["email_queue_bad_count_max"] != 0:
		raise ValueError("Accounting VAT/OMR/Email Queue invariants failed")
	if acc["bigquery_dataset"] != "gesuite-cloud.greensol_erp":
		raise ValueError("BigQuery dataset must be gesuite-cloud.greensol_erp")

	return {
		"status": "PHASE21_VALID",
		"gaps_deployed_green": len(closed),
		"draft_gates_locked": ["SAL-QTN-2026-00039", "SAL-ORD-2026-00026"],
		"r31_hits": 0,
		"vat_rate_pct": acc["vat_rate_pct"],
		"omr_decimals": acc["omr_decimals"],
		"bigquery_dataset": acc["bigquery_dataset"],
	}


if __name__ == "__main__":
	print(json.dumps(validate_phase21_expansion(), indent=2))
