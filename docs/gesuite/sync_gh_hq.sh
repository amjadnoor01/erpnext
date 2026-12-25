#!/usr/bin/env bash
# Idempotent GESuite v4.4 GitHub HQ sync script (Milestones + Labels).
# Usage:
#   ./docs/gesuite/sync_gh_hq.sh --repo amjadnoor01/erpnext --dry-run
#   ./docs/gesuite/sync_gh_hq.sh --repo amjadnoor01/erpnext --apply
set -euo pipefail

REPO="${1:-}"
MODE="--dry-run"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo) REPO="$2"; shift 2 ;;
    --apply) MODE="--apply"; shift ;;
    --dry-run) MODE="--dry-run"; shift ;;
    *) shift ;;
  esac
done

if [[ -z "$REPO" ]]; then
  echo "Usage: $0 --repo <owner/repo> [--dry-run|--apply]" >&2
  exit 1
fi

MILESTONES=(
  "M1-Shadow-SSOT|Shadow control plane & dashboard_state.json SSOT baseline"
  "M2-REV0-REV1-Lock|Freeze REV0 (AQT OMR 7,900.000) & lock REV1 routed-PO deviation"
  "M3-QA-Hold-Clearance|Clear PROJ-9TOWERS QA holds: T-03 MTC & T-06 Weld NDT"
  "M4-Books-Reconciled-Up-To-Today|OAB 3119-739733-500 OMR 77,336.950 (0.000 variance) & closed L2200952 excluded"
  "M5-PROMOTE-TO-LIVE|CEO sign-off gate for erp.greensol.me & Green-Energy-Solutions-LLC/GESuite"
)

LABELS=(
  "cc:core-eng|1d76db|Core EPC Engineering cost center (CC-CORE-ENG)"
  "cc:insulated-tuna|006b75|Ring-fenced commodity/maritime cost center"
  "stage:03-quote|fbca04|Commercial quotation stage"
  "stage:04-mfg|d93f0b|Manufacturing & fabrication stage"
  "qa-hold|b60205|Active QA hold blocking promotion (T-03 MTC / T-06 Weld NDT)"
  "rev:0-frozen|5319e7|Frozen REV0 baseline (AQT OMR 7,900.000 incl. 5% VAT)"
  "rev:1-deviation|e99695|REV1 routed-PO deviation (China Energy 9 towers: 3+6)"
  "firewall:r31|0e8a16|R31 NDA & source-blinding firewall enforced"
  "staged-only|c5def5|Drafts staged only; never auto-send external emails"
)

echo "Target repo: $REPO (mode: $MODE)"

for entry in "${LABELS[@]}"; do
  IFS='|' read -r name color desc <<< "$entry"
  if [[ "$MODE" == "--apply" ]]; then
    gh label create "$name" -R "$REPO" --color "$color" --description "$desc" --force
  else
    echo "[dry-run] label: $name (#$color) - $desc"
  fi
done

existing_milestones=$(gh api "repos/${REPO}/milestones?state=all" --jq '.[].title' 2>/dev/null || true)
for entry in "${MILESTONES[@]}"; do
  IFS='|' read -r title desc <<< "$entry"
  if grep -Fxq "$title" <<< "$existing_milestones"; then
    echo "[skip] milestone already exists: $title"
  elif [[ "$MODE" == "--apply" ]]; then
    gh api -X POST "repos/${REPO}/milestones" -f title="$title" -f description="$desc" --jq '.title'
  else
    echo "[dry-run] milestone: $title - $desc"
  fi
done
