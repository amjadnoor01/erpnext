#!/usr/bin/env python3
"""GESuite v4.4 CLI Entrypoint (shadow execution mode by default: ERP_EXEC_MODE=shadow)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Support direct execution (`python3 gesuite-agent/cli.py ...`) by registering package root
_PKG_DIR = Path(__file__).resolve().parent
if str(_PKG_DIR.parent) not in sys.path:
	sys.path.insert(0, str(_PKG_DIR.parent))

import importlib.util


def _load_agent_cls():
	# Package directory has a hyphen (`gesuite-agent`), so load cleanly via importlib
	spec = importlib.util.spec_from_file_location(
		"gesuite_agent", _PKG_DIR / "__init__.py", submodule_search_locations=[str(_PKG_DIR)]
	)
	mod = importlib.util.module_from_spec(spec)
	sys.modules["gesuite_agent"] = mod
	spec.loader.exec_module(mod)
	from gesuite_agent.agent import GESuiteCTOAgent

	return GESuiteCTOAgent


def build_parser() -> argparse.ArgumentParser:
	p = argparse.ArgumentParser(
		prog="gesuite-cli", description="GESuite v4.4 Autonomous CTO & ERPNext Actuator CLI"
	)
	sub = p.add_subparsers(dest="command", required=True)

	c_req = sub.add_parser("create-req", help="Create R31-blinded Material Request (buying_swarm)")
	c_req.add_argument("--project", default="PROJ-9TOWERS")
	c_req.add_argument("--item-code", required=True)
	c_req.add_argument("--qty", type=float, required=True)
	c_req.add_argument("--uom", default="Nos")
	c_req.add_argument("--cost-center", default="CC-CORE-ENG")

	c_drw = sub.add_parser("create-drawing", help="Register engineering drawing / BOM (engineering_swarm)")
	c_drw.add_argument("--drawing-no", required=True)
	c_drw.add_argument("--revision", default="REV1")
	c_drw.add_argument("--project", default="PROJ-9TOWERS")
	c_drw.add_argument("--title", required=True)
	c_drw.add_argument("--standards", default="EN 10204 3.1,API")

	c_rfq = sub.add_parser(
		"create-supplier-rfq", help="Create blinded Supplier RFQ + WhatsApp BOQ (buying_swarm)"
	)
	c_rfq.add_argument("--rfq-ref", required=True)
	c_rfq.add_argument("--suppliers", required=True, help="Comma-separated supplier names")
	c_rfq.add_argument("--item-code", required=True)
	c_rfq.add_argument("--description", required=True)
	c_rfq.add_argument("--qty", type=float, required=True)
	c_rfq.add_argument(
		"--track", choices=["TRACK_A_RAW_WORKSHOP", "TRACK_B_UAE_YARDS"], default="TRACK_A_RAW_WORKSHOP"
	)

	c_rep = sub.add_parser(
		"report-query", help="Run read-only ERPNext report query + OAB reconciliation (accounting_ops_swarm)"
	)
	c_rep.add_argument("--report", default="General Ledger")
	c_rep.add_argument("--cost-center", default="CC-CORE-ENG")

	c_mail = sub.add_parser(
		"stage-rev1-mail", help="Stage REV1 email draft only — never auto-sends (selling_crm_swarm)"
	)
	c_mail.add_argument("--to", default="clientmanagement@greensol.me")
	c_mail.add_argument("--subject", default="PROJ-9TOWERS REV1 Routed-PO Deviation — Staged Draft")
	c_mail.add_argument(
		"--body",
		default="Staged draft for CEO & Client Management review under GS-SELLING-OMR-EPC-VOL (R31).",
	)

	sub.add_parser("qa-holds", help="Inspect PROJ-9TOWERS T-03 & T-06 QA holds")
	sub.add_parser("hq-status", help="Emit executive summary + HQ dispatch envelope with scope_gaps[]")
	sub.add_parser("sync-n8n", help="Emit n8n 24h SLA triage & dashboard_state snapshot payload")

	return p


def main(argv: list[str] | None = None) -> int:
	args = build_parser().parse_args(argv)
	GESuiteCTOAgent = _load_agent_cls()
	cto = GESuiteCTOAgent()

	if args.command == "create-req":
		out = cto.route(
			"create_material_request",
			project=args.project,
			cost_center=args.cost_center,
			items=[{"item_code": args.item_code, "qty": args.qty, "uom": args.uom}],
		)
	elif args.command == "create-drawing":
		out = cto.route(
			"register_drawing",
			drawing_no=args.drawing_no,
			revision=args.revision,
			project=args.project,
			title=args.title,
			standards=[s.strip() for s in args.standards.split(",") if s.strip()],
		)
	elif args.command == "create-supplier-rfq":
		items = [
			{
				"item_code": args.item_code,
				"description": args.description,
				"qty": args.qty,
				"uom": "Nos",
				"spec_standard": "EN 10204 3.1",
			}
		]
		rfq = cto.route(
			"create_supplier_rfq",
			rfq_ref=args.rfq_ref,
			suppliers=[s.strip() for s in args.suppliers.split(",") if s.strip()],
			items=items,
		)
		wa = cto.route(
			"export_whatsapp_boq_blinded",
			track=args.track,
			rfq_ref=args.rfq_ref,
			line_items=items,
		)
		out = {"rfq": rfq, "whatsapp_boq": wa}
	elif args.command == "report-query":
		out = {
			"report": cto.route(
				"run_erpnext_report_query", report_name=args.report, filters={"cost_center": args.cost_center}
			),
			"oab_reconciliation": cto.route("reconcile_oab_books"),
		}
	elif args.command == "stage-rev1-mail":
		out = {
			"rev1_deviation": cto.route("create_rev1_deviation"),
			"staged_email": cto.route(
				"stage_email_artifact", to=[args.to], subject=args.subject, body=args.body
			),
		}
	elif args.command == "qa-holds":
		out = cto.route("check_qa_holds")
	elif args.command == "hq-status":
		out = cto.executive_summary()
	elif args.command == "sync-n8n":
		out = cto.route("emit_n8n_payload")
	else:
		raise SystemExit(2)

	print(json.dumps(out, indent=2))
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
