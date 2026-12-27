"""Deterministic, zero-echo ERPNext & Mail auth resolver for GESuite (Mac Keychain -> Env/GH Secrets -> GCP Secret Manager -> Shadow)."""

from __future__ import annotations

import json
import os
import platform
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KEYCHAIN_SERVICE = "gesuite-erpnext-live-api"
KEYCHAIN_ACCOUNT = "amjadnoor01@gmail.com"
GCP_CANONICAL_PROJECT = "gesuite-cloud"
GCP_SECRET_NAME = "gesuite-erpnext-live-api"
DEFAULT_ERPNEXT_URL = "https://erp.greensol.me"


@dataclass(frozen=True)
class ERPAuthStatus:
	source: str  # "env" | "macos_keychain" | "gcp_secret_manager" | "shadow_fallback"
	authenticated: bool
	base_url: str
	exec_mode: str  # "live" | "shadow"
	mail_channel: str  # "GMAIL_CONNECTED" | "R24_IMAP_READONLY" | "PENDING_GMAIL_EXTRACT"
	r24_body_peek_only: bool = True

	def to_public_dict(self) -> dict[str, Any]:
		"""Safe metadata representation — NEVER contains keys, secrets, or tokens."""
		return {
			"source": self.source,
			"authenticated": self.authenticated,
			"base_url": self.base_url,
			"exec_mode": self.exec_mode,
			"mail_channel": self.mail_channel,
			"r24_body_peek_only": self.r24_body_peek_only,
		}


def resolve_mail_channel() -> str:
	"""Standardize Gmail/IMAP mail status without blocking ERPNext workflows."""
	if Path("/opt/antigravity/tokens/gmail/access_token").is_file() and (
		Path("/opt/antigravity/tokens/gmail/access_token").stat().st_size > 0
	):
		return "GMAIL_CONNECTED"
	if os.environ.get("GESUITE_IMAP_HOST") and os.environ.get("GESUITE_IMAP_USER"):
		return "R24_IMAP_READONLY"
	return "PENDING_GMAIL_EXTRACT"


def _parse_key_secret_blob(raw: str) -> tuple[str, str]:
	raw = raw.strip()
	if not raw:
		return "", ""
	if raw.startswith("{"):
		try:
			obj = json.loads(raw)
			return str(obj.get("api_key", "")).strip(), str(obj.get("api_secret", "")).strip()
		except json.JSONDecodeError:
			return "", ""
	if ":" in raw:
		k, s = raw.split(":", 1)
		return k.strip(), s.strip()
	return "", ""


def _try_macos_keychain() -> tuple[str, str]:
	if platform.system() != "Darwin":
		return "", ""
	try:
		raw = subprocess.check_output(
			[
				"security",
				"find-generic-password",
				"-s",
				KEYCHAIN_SERVICE,
				"-a",
				KEYCHAIN_ACCOUNT,
				"-w",
			],
			stderr=subprocess.DEVNULL,
			text=True,
			timeout=5,
		)
		return _parse_key_secret_blob(raw)
	except Exception:
		return "", ""


def _try_gcp_secret_manager() -> tuple[str, str]:
	if os.environ.get("GESUITE_ENABLE_GCP_SM", "0") != "1":
		return "", ""
	try:
		raw = subprocess.check_output(
			[
				"gcloud",
				"secrets",
				"versions",
				"access",
				"latest",
				f"--secret={GCP_SECRET_NAME}",
				f"--project={GCP_CANONICAL_PROJECT}",
				"--quiet",
			],
			stderr=subprocess.DEVNULL,
			text=True,
			timeout=8,
		)
		return _parse_key_secret_blob(raw)
	except Exception:
		return "", ""


def load_erp_auth() -> tuple[dict[str, str], ERPAuthStatus]:
	"""Resolve ERPNext Authorization headers without ever printing or logging secret values."""
	base_url = os.environ.get("ERPNEXT_URL", DEFAULT_ERPNEXT_URL).rstrip("/")
	mail_channel = resolve_mail_channel()
	headers: dict[str, str] = {
		"Accept": "application/json",
		"User-Agent": "GESuite-ControlPlane/17.0",
	}

	# 1. Runtime / GitHub Actions Secrets env
	k = os.environ.get("ERPNEXT_API_KEY", "").strip()
	s = os.environ.get("ERPNEXT_API_SECRET", "").strip()
	if k and s:
		headers["Authorization"] = f"token {k}:{s}"
		return headers, ERPAuthStatus(
			source="env",
			authenticated=True,
			base_url=base_url,
			exec_mode=os.environ.get("ERP_EXEC_MODE", "live"),
			mail_channel=mail_channel,
		)

	# 2. Local macOS Keychain (gesuite-erpnext-live-api)
	k, s = _try_macos_keychain()
	if k and s:
		headers["Authorization"] = f"token {k}:{s}"
		return headers, ERPAuthStatus(
			source="macos_keychain",
			authenticated=True,
			base_url=base_url,
			exec_mode=os.environ.get("ERP_EXEC_MODE", "live"),
			mail_channel=mail_channel,
		)

	# 3. Optional GCP Secret Manager (gesuite-cloud, when enabled)
	k, s = _try_gcp_secret_manager()
	if k and s:
		headers["Authorization"] = f"token {k}:{s}"
		return headers, ERPAuthStatus(
			source="gcp_secret_manager",
			authenticated=True,
			base_url=base_url,
			exec_mode=os.environ.get("ERP_EXEC_MODE", "live"),
			mail_channel=mail_channel,
		)

	# 4. Deterministic shadow fallback (never blocks workflow authoring/validation)
	return headers, ERPAuthStatus(
		source="shadow_fallback",
		authenticated=False,
		base_url=base_url,
		exec_mode="shadow",
		mail_channel=mail_channel,
	)


if __name__ == "__main__":
	_, status = load_erp_auth()
	print(json.dumps(status.to_public_dict(), indent=2))
