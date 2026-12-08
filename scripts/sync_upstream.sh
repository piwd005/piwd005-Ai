#!/usr/bin/env bash
# ==============================================================================
# Optional Upstream Synchronization Helper for piwd005-Ai
# Syncs skill playbooks and catalog tooling while preserving piwd005-Ai LICENSE,
# polyglot rules, MCP servers, and clean generic docs.
# ==============================================================================
set -euo pipefail

UPSTREAM_URL="https://github.com/primacyinfotechpvtltd/Primacy-AI-Engineering-Kit.git"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=========================================================="
echo "🔄 Checking for Upstream Updates"
echo "URL: $UPSTREAM_URL"
echo "=========================================================="

cd "$REPO_DIR"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

git clone --depth 1 "$UPSTREAM_URL" "$TMP_DIR/upstream"

echo "Syncing skill playbooks and source catalog (preserving local LICENSE/docs/rules)..."
cp -r "$TMP_DIR/upstream/adapters" "$REPO_DIR/"
cp -r "$TMP_DIR/upstream/registry" "$REPO_DIR/"
cp -r "$TMP_DIR/upstream/skills/primacy-engineering" "$REPO_DIR/skills/"
cp "$TMP_DIR/upstream/scripts/build_catalog.py" "$REPO_DIR/scripts/"
cp "$TMP_DIR/upstream/THIRD_PARTY_NOTICES.md" "$REPO_DIR/"

echo "Running verification suite..."
python3 -m unittest discover -s tests -v
python3 scripts/build_catalog.py --check
python3 scripts/build_mcp_schemas.py --check

echo "✅ Upstream sync complete (remember to scrub any product-specific text before committing)."
