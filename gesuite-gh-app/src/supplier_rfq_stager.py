"""GESuite Staged Supplier RFQ Validator — enforces zero client leaks, zero urgency/brand hype, and complete technical/commercial asks."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
STAGED_RFQ_PATH = APP_ROOT / "erp_workflows" / "staged_supplier_rfqs_63mm_pump.json"

# Must NEVER leak end-client, vessel, middleman, or military/MOD references to suppliers
CLIENT_LEAK_RE = re.compile(
	r"(royal\s+navy|\brno\b|said\s+bin\s+sultan|naval\s+base|ship\s+l10|l9610|mod\s+id|20298|cygnas|line-x)",
	re.IGNORECASE,
)

# Must NEVER use urgency language that inflates supplier quotes
URGENCY_RE = re.compile(
	r"\b(urgent|urgently|asap|emergency|immediately|critical\s+breakdown|aog|rush)\b",
	re.IGNORECASE,
)

# Must NEVER drop the original OEM brand name in a way that signals sole-source urgency
OEM_BRAND_HYPE_RE = re.compile(
	r"(gilbert\s+gilkes|\bgilkes\b|\bgilmec\b)",
	re.IGNORECASE,
)

REQUIRED_BODY_PHRASES = (
	"63 mm",
	"top-side",
	"pump performance curves",
	"dimensional drawings",
	"separately",
	"individual part numbers",
	"spare ordering details",
	"suppliermanagement@greensol.me",
)


def validate_staged_supplier_rfqs(path: Path = STAGED_RFQ_PATH) -> dict[str, Any]:
	"""Read every word of every staged supplier RFQ and verify commercial, technical, and R31/sender invariants."""
	data = json.loads(path.read_text(encoding="utf-8"))

	if data.get("staged_only") is not True or data.get("auto_send_allowed") is not False:
		raise ValueError("Hard Gate violated: staged_only must be True and auto_send_allowed must be False")

	rfq = data["erpnext_rfq"]
	if rfq.get("docstatus") != 0:
		raise ValueError("ERPNext RFQ must remain Draft (docstatus=0) until explicit GO")
	if rfq.get("sender_email") != "suppliermanagement@greensol.me":
		raise ValueError("ERPNext RFQ sender_email must be suppliermanagement@greensol.me")
	if "ceo@greensol.me" not in rfq.get("cc_emails", []):
		raise ValueError("ERPNext RFQ must CC ceo@greensol.me")
	if len(rfq.get("items", [])) < 2:
		raise ValueError("ERPNext RFQ must list complete pump and repair kit as separate line items")

	dispatches = data.get("staged_dispatches", [])
	if len(dispatches) != 7:
		raise ValueError(f"Expected 7 supplier dispatches, found {len(dispatches)}")

	for d in dispatches:
		did = d["dispatch_id"]
		if d.get("from") != "suppliermanagement@greensol.me":
			raise ValueError(f"{did}: invalid from address {d.get('from')}")
		if "ceo@greensol.me" not in d.get("cc", []):
			raise ValueError(f"{did}: missing ceo@greensol.me in cc")

		full_text = f"{d.get('subject', '')}\n{d.get('body', '')}"
		for label, pattern in (
			("client_leak", CLIENT_LEAK_RE),
			("urgency_word", URGENCY_RE),
			("oem_brand_hype", OEM_BRAND_HYPE_RE),
		):
			hits = pattern.findall(full_text)
			if hits:
				raise ValueError(f"{did}: forbidden {label} detected -> {hits}")

		lower_body = full_text.lower()
		for phrase in REQUIRED_BODY_PHRASES:
			if phrase not in lower_body:
				raise ValueError(f"{did}: missing mandatory RFQ requirement '{phrase}'")

	return {
		"status": "STAGED_VALID",
		"rfq_name": rfq["name"],
		"sender": rfq["sender_email"],
		"cc": rfq["cc_emails"],
		"staged_only": True,
		"auto_send_allowed": False,
		"supplier_dispatches_validated": len(dispatches),
		"client_leaks": 0,
		"urgency_hits": 0,
		"oem_brand_hype_hits": 0,
	}


if __name__ == "__main__":
	print(json.dumps(validate_staged_supplier_rfqs(), indent=2))
