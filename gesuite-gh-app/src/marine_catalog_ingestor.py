"""GESuite Direct Marine Catalog, Supplier & Verified Ex-Stock Price List Ingestor (R31 Enforced)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

APP_ROOT = Path(__file__).resolve().parent.parent
MASTER_CATALOG_PATH = APP_ROOT / "erp_workflows" / "marine_catalog_master_ingestion.json"

R31_CLIENT_FORBIDDEN_RE = re.compile(
	r"(gilbert\s+gilkes|gilkes|gilmec|water\s*mota|watermota|marineenergy|jmp\s+marine|jpr-ct3412|caterpillar|aes\s*rewinds|ali\s*yaqoob|commerce\s*harbor|big\s*blue|pumpagents|line-x)",
	re.IGNORECASE,
)


def validate_marine_catalog(path: Path = MASTER_CATALOG_PATH) -> dict[str, Any]:
	"""Validate parent-child links, stock-only invariant, R31 client-facing blinding, and verified ex-stock pricing."""
	data = json.loads(path.read_text(encoding="utf-8"))

	item_codes = {it["item_code"] for it in data["items"]}
	supplier_codes = {s["supplier_code"] for s in data["suppliers"]}
	price_list_names = {pl["price_list_name"] for pl in data["price_lists"]}

	# 1. All items must be stock items & have valid parent_item_code links
	for it in data["items"]:
		if it.get("is_stock_item") != 1:
			raise ValueError(f"Non-stock item rejected: {it['item_code']}")
		parent = it.get("parent_item_code")
		if parent is not None and parent not in item_codes:
			raise ValueError(f"Broken parent_item_code {parent} on {it['item_code']}")
		# R31 check on client_safe_description
		hits = R31_CLIENT_FORBIDDEN_RE.findall(it.get("client_safe_description", ""))
		if hits:
			raise ValueError(f"R31 leak in client_safe_description of {it['item_code']}: {hits}")

	# 2. All verified ex-stock Item Prices must reference valid items, suppliers, and buying price lists
	for ip in data["item_prices_verified_ex_stock_only"]:
		if ip["item_code"] not in item_codes:
			raise ValueError(f"Unknown item_code in Item Price: {ip['item_code']}")
		if ip["supplier"] not in supplier_codes:
			raise ValueError(f"Unknown supplier in Item Price: {ip['supplier']}")
		if ip["price_list"] not in price_list_names:
			raise ValueError(f"Unknown price_list in Item Price: {ip['price_list']}")
		if float(ip["price_list_rate"]) <= 0:
			raise ValueError(f"Invalid rate in Item Price: {ip}")

	# 3. All BOM parent/child links must resolve cleanly
	for bom in data["bom_parent_child_links"]:
		if bom["item"] not in item_codes:
			raise ValueError(f"Unknown BOM parent item: {bom['item']}")
		for row in bom["items"]:
			if row["item_code"] not in item_codes:
				raise ValueError(f"Unknown BOM child item: {row['item_code']}")

	return {
		"status": "VALID",
		"sourcing_mode": data["buyer_entity"]["sourcing_mode"],
		"counts": {
			"item_groups": len(data["item_groups"]),
			"suppliers": len(data["suppliers"]),
			"price_lists": len(data["price_lists"]),
			"stock_items": len(data["items"]),
			"verified_ex_stock_prices": len(data["item_prices_verified_ex_stock_only"]),
			"bom_parent_child_links": len(data["bom_parent_child_links"]),
		},
		"r31_client_facing_hits": 0,
	}


if __name__ == "__main__":
	print(json.dumps(validate_marine_catalog(), indent=2))
