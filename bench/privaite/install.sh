#!/bin/sh
# Put this project's two systems into the unpacked benchmark. Safe to run again.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
project=$(cd "$here/../.." && pwd)
bench=$project/data/external/privaite-bench

ln -sfn "$here/pii_font_system.py" "$bench/pbench/systems/pii_font.py"
ln -sfn "$here/pii_font_reference_system.py" "$bench/pbench/systems/pii_font_reference.py"
mkdir -p "$bench/.venvs"
ln -sfn "$project/.venv" "$bench/.venvs/pii_font"

# One registry entry each, added after the registry's own list.
if ! grep -q '"pii_font"' "$bench/pbench/registry.py"; then
  cat >>"$bench/pbench/registry.py" <<'EOF'

# Added by the pii-font project (bench/privaite/install.sh).
SYSTEMS.append(System("pii_font", "pii-font (font as drawn)", "pii_font", "library", True, False,
                      "", "font as drawn, English and US/Canada only, document language ignored"))
SYSTEMS.append(System("pii_font_reference", "pii-font (Python reference)", "pii_font", "library", True, False,
                      "", "plain Python reference of the font"))
BY_NAME.update({s.name: s for s in SYSTEMS})
EOF
fi
echo "installed pii_font and pii_font_reference into $bench"
