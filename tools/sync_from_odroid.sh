#!/usr/bin/env bash
# Pull the live Odroid files into this repo (the Odroid can change: UI edits, files added on the box).
# Secrets and runtime state are excluded at the source, so they never reach this machine.
# Patterns are relative to the rsync source root (config/), not to the repo: keep them in step with .gitignore.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=odroid:/srv/nvme/docker-apps/homeassistant
EXCLUDES=(
  --exclude=/secrets.yaml --exclude=/.storage/ --exclude=/.cloud/ --exclude=/.cache/ --exclude=/tts/
  --exclude='/*.db' --exclude='/*.db-*' --exclude='/*.log' --exclude='/*.log.*' --exclude=/.ha_run.lock
  --exclude=/.HA_VERSION --exclude=/blueprints/ --exclude=/custom_components/xtend_tuya/ --exclude=/custom_components/gree_custom/
  --exclude='*.bak-*' --exclude=__pycache__/ --exclude='._*' --exclude=.DS_Store
  # documents live in docs/ in the repo only (2026-12-09); nothing of them should sit in the Odroid config dir
  --exclude='/heatpump_*.md' --exclude='/heatpump_*.pdf' --exclude='/heatpump_*.jpg' --exclude='/heatpump_*.png' --exclude='/heatpump_*.heic' --exclude='/heatpump_*.json' --exclude='/heatpump_*.csv' --exclude='/heatpump_*.txt' --exclude='/powerworld_*'
)
rsync -a "$SRC/compose.yml" ./
rsync -a --delete "${EXCLUDES[@]}" "$SRC/config/" ./config/
git status --short
