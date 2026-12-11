#!/usr/bin/env bash
# Publish the walkthrough deck and the demo page to Cloudflare Pages.
#
# Why a staging directory instead of publishing the repository root:
# Pages has no ignore file, so publishing "." would also ship src/, tests/ and
# anything else lying around. dist/ is assembled fresh on every deploy from the
# real sources, so there is nothing to keep in sync by hand.
#
# Result:
#   /                      the walkthrough deck
#   /presentation/         the same deck (keeps ../frontend/... links working)
#   /frontend/             the interactive demo page
#   /demo                  redirect to /frontend/
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PROJECT="${PAGES_PROJECT:-auto-052-walkthrough}"
DIST="dist"

rm -rf "$DIST"
mkdir -p "$DIST/presentation" "$DIST/frontend"

# The deck is served at the site root and at its repository path. Copying rather
# than moving keeps the repository layout unchanged and makes the deck's
# relative links (../frontend/index.html, ../presentation/*.pptx) resolve from
# both locations.
cp presentation/index.html "$DIST/index.html"
cp presentation/index.html "$DIST/presentation/index.html"
cp presentation/*.pptx      "$DIST/presentation/"
cp frontend/index.html      "$DIST/frontend/index.html"

cat > "$DIST/_redirects" <<'EOF'
/demo   /frontend/index.html   302
EOF

npx --yes wrangler pages deploy "$DIST" \
  --project-name "$PROJECT" \
  --branch main \
  --commit-dirty=true
