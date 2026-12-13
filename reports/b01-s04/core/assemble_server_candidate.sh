#!/usr/bin/env bash
# Build an isolated Server candidate from full Git pins. Run on a development host.
set -euo pipefail

if [[ $# != 3 ]]; then
  echo "Usage: $0 <sibling-repository-dir> <new-output-dir> <component-pins.json>" >&2
  exit 2
fi
workspace="$(cd "$1" && pwd)"
output="$2"
pins="$3"
mkdir "$output"
output="$(cd "$output" && pwd)"

export_component() {
  local repo="$1" key="$2" destination="$3" sha
  sha="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["components"][sys.argv[2]]["candidate"])' "$pins" "$key")"
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]]
  mkdir -p "$destination"
  git -C "$workspace/$repo" archive "$sha" | tar -xf - -C "$destination"
}

stage="$(mktemp -d "${TMPDIR:-/tmp}/hdai-s04-server-build.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
export_component AGPilot0005 agcore "$output/components/agcore"
export_component AGPilot0006 agtools "$output/components/agtools"
export_component AGPilot0010 gateway "$output/components/gateway"
frontend_sha="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["components"]["frontend"]["candidate"])' "$pins")"
[[ "$frontend_sha" =~ ^[0-9a-f]{40}$ ]]
mkdir "$stage/frontend"
git -C "$workspace/AGPilot0011" archive "$frontend_sha" hd2ai-beta hd2ai-shared | tar -xf - -C "$stage/frontend"
(
  cd "$stage/frontend/hd2ai-beta"
  npm ci --prefer-offline --no-audit --no-fund
  npx --no-install tsc -b
  VITE_BASE_PATH=/admin/hd2ai-beta/ VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true \
    VITE_ENABLE_SESSION_ATTACHMENTS=true npx --no-install vite build --outDir "$output/frontend"
)
python3 - "$output/frontend/index.html" <<'PY'
from html.parser import HTMLParser
from pathlib import Path
import sys

class Assets(HTMLParser):
    actual = []
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value and (value.startswith("/assets/") or "/assets/" in value):
                self.actual.append(value)

doc = Path(sys.argv[1])
parser = Assets()
parser.feed(doc.read_text())
assert parser.actual
base = "/admin/hd2ai-beta/"
for value in parser.actual:
    assert value.startswith(base) and (doc.parent / value.removeprefix(base)).is_file(), value
print(f"Verified {len(parser.actual)} local asset paths under {base}")
PY
cp "$pins" "$output/component-pins.json"
