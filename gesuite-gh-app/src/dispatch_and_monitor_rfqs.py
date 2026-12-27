"""GESuite ERPNext Supplier RFQ Dispatcher & Reply Monitor (Zero-Echo Auth via load_erp_auth.py)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_ROOT.parent
STAGED_RFQ_PATH = APP_ROOT / "erp_workflows" / "staged_supplier_rfqs_63mm_pump.json"


def _load_module(name: str, path: Path):
	if name in sys.modules:
		return sys.modules[name]
	spec = importlib.util.spec_from_file_location(name, path)
	mod = importlib.util.module_from_spec(spec)
	sys.modules[name] = mod
	spec.loader.exec_module(mod)
	return mod


def _erp_request(
	base_url: str,
	headers: dict[str, str],
	method: str,
	endpoint: str,
	payload: dict[str, Any] | None = None,
	timeout: int = 20,
) -> dict[str, Any]:
	url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"
	body = json.dumps(payload).encode("utf-8") if payload is not None else None
	req_headers = {"Accept": "application/json", **headers}
	if body is not None:
		req_headers["Content-Type"] = "application/json"
	req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
	try:
		with urllib.request.urlopen(req, timeout=timeout) as resp:
			return json.loads(resp.read().decode("utf-8"))
	except urllib.error.HTTPError as exc:
		detail = exc.read().decode("utf-8", errors="replace")[:300]
		raise RuntimeError(f"ERPNext HTTP {exc.code} on {endpoint}: {detail}") from exc


def dispatch_and_log_rfqs(execute: bool = False, path: Path = STAGED_RFQ_PATH) -> dict[str, Any]:
	"""Validate, log Request for Quotation in ERPNext, and dispatch supplier emails from suppliermanagement@greensol.me."""
	stager = _load_module("gesuite_rfq_stager", APP_ROOT / "src" / "supplier_rfq_stager.py")
	auth_mod = _load_module("gesuite_load_erp_auth", REPO_ROOT / "gesuite-agent" / "load_erp_auth.py")

	audit = stager.validate_staged_supplier_rfqs(path)
	data = json.loads(path.read_text(encoding="utf-8"))
	auth_headers, auth_status = auth_mod.load_erp_auth()

	email_dispatches = [d for d in data["staged_dispatches"] if d.get("channel") == "EMAIL_FROM_ERPNEXT"]
	portal_dispatches = [d for d in data["staged_dispatches"] if d.get("channel") != "EMAIL_FROM_ERPNEXT"]

	if not execute or not auth_status.authenticated:
		return {
			"mode": "SHADOW_DRY_RUN" if not execute else "BLOCKED_NO_LIVE_ERP_AUTH",
			"auth": auth_status.to_public_dict(),
			"audit": audit,
			"rfq_name": data["erpnext_rfq"]["name"],
			"emails_sent": 0,
			"email_dispatches_ready": [
				{"dispatch_id": d["dispatch_id"], "to": d["to"], "from": d["from"], "cc": d["cc"]}
				for d in email_dispatches
			],
			"portal_inquiries_manual": [
				{"dispatch_id": d["dispatch_id"], "portal_url": d.get("portal_url", d["to"])}
				for d in portal_dispatches
			],
		}

	base_url = auth_status.base_url
	rfq_doc = dict(data["erpnext_rfq"])
	rfq_name = rfq_doc["name"]

	# 1. Create or reuse Request for Quotation in ERPNext
	try:
		existing = _erp_request(
			base_url,
			auth_headers,
			"GET",
			f"/api/resource/Request%20for%20Quotation/{urllib.parse.quote(rfq_name)}",
		)
		created_name = existing["data"]["name"]
	except RuntimeError:
		created = _erp_request(
			base_url,
			auth_headers,
			"POST",
			"/api/resource/Request%20for%20Quotation",
			payload={
				"company": rfq_doc["company"],
				"transaction_date": rfq_doc["transaction_date"],
				"schedule_date": rfq_doc["schedule_date"],
				"message_for_supplier": rfq_doc["message_for_supplier"],
				"items": rfq_doc["items"],
				"suppliers": rfq_doc["suppliers"],
			},
		)
		created_name = created["data"]["name"]

	# 2. Dispatch each email via ERPNext Communication / Email Queue (logged directly on the RFQ)
	sent_results: list[dict[str, Any]] = []
	for d in email_dispatches:
		resp = _erp_request(
			base_url,
			auth_headers,
			"POST",
			"/api/method/frappe.core.doctype.communication.email.make",
			payload={
				"recipients": d["to"],
				"cc": ",".join(d["cc"]),
				"sender": d["from"],
				"subject": d["subject"],
				"content": d["body"].replace("\n", "<br>"),
				"doctype": "Request for Quotation",
				"name": created_name,
				"send_email": 1,
			},
		)
		sent_results.append(
			{
				"dispatch_id": d["dispatch_id"],
				"to": d["to"],
				"status": "QUEUED_IN_ERPNEXT",
				"communication": resp.get("message", {}).get("name"),
			}
		)

	return {
		"mode": "LIVE_DISPATCHED_AND_LOGGED",
		"auth": auth_status.to_public_dict(),
		"rfq_name": created_name,
		"emails_sent": len(sent_results),
		"dispatches": sent_results,
		"portal_inquiries_manual": [
			{"dispatch_id": d["dispatch_id"], "portal_url": d.get("portal_url", d["to"])}
			for d in portal_dispatches
		],
	}


def monitor_rfq_replies(rfq_name: str = "GES-RFQ-2026-FP-44953-809-SUP") -> dict[str, Any]:
	"""Poll ERPNext Email Queue, incoming Communications, and Supplier Quotations for this RFQ."""
	auth_mod = _load_module("gesuite_load_erp_auth", REPO_ROOT / "gesuite-agent" / "load_erp_auth.py")
	auth_headers, auth_status = auth_mod.load_erp_auth()

	if not auth_status.authenticated:
		return {
			"mode": "BLOCKED_NO_LIVE_ERP_AUTH",
			"auth": auth_status.to_public_dict(),
			"rfq_name": rfq_name,
			"email_queue": [],
			"incoming_replies": [],
			"supplier_quotations": [],
		}

	base_url = auth_status.base_url
	q_filters = urllib.parse.quote(json.dumps([["reference_name", "=", rfq_name]]))
	eq = _erp_request(
		base_url,
		auth_headers,
		"GET",
		f"/api/resource/Email%20Queue?fields=%5B%22name%22,%22status%22,%22sender%22,%22creation%22%5D&filters={q_filters}",
	)
	comms = _erp_request(
		base_url,
		auth_headers,
		"GET",
		f"/api/resource/Communication?fields=%5B%22name%22,%22sender%22,%22subject%22,%22sent_or_received%22,%22creation%22%5D&filters={q_filters}",
	)
	sq_filters = urllib.parse.quote(
		json.dumps([["Supplier Quotation Item", "request_for_quotation", "=", rfq_name]])
	)
	sqs = _erp_request(
		base_url,
		auth_headers,
		"GET",
		f"/api/resource/Supplier%20Quotation?fields=%5B%22name%22,%22supplier%22,%22currency%22,%22grand_total%22,%22status%22%5D&filters={sq_filters}",
	)

	return {
		"mode": "LIVE_MONITORED",
		"auth": auth_status.to_public_dict(),
		"rfq_name": rfq_name,
		"email_queue": eq.get("data", []),
		"incoming_replies": [c for c in comms.get("data", []) if c.get("sent_or_received") == "Received"],
		"supplier_quotations": sqs.get("data", []),
	}


def main() -> None:
	parser = argparse.ArgumentParser(description="GESuite ERPNext Supplier RFQ Dispatcher & Monitor")
	parser.add_argument("--execute", action="store_true", help="Log RFQ in ERPNext and queue supplier emails")
	parser.add_argument(
		"--monitor", action="store_true", help="Poll ERPNext Email Queue, replies, and Supplier Quotations"
	)
	parser.add_argument("--rfq", default="GES-RFQ-2026-FP-44953-809-SUP", help="ERPNext RFQ name to monitor")
	args = parser.parse_args()

	if args.monitor:
		print(json.dumps(monitor_rfq_replies(args.rfq), indent=2))
	else:
		print(json.dumps(dispatch_and_log_rfqs(execute=args.execute), indent=2))


if __name__ == "__main__":
	main()
