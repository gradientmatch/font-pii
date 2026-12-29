#!/bin/sh
# Score this project's font in the outside benchmark and write docs/PRIVAITE-BENCH.md.
# Needs the benchmark unpacked in data/external/privaite-bench/, uv, hb-shape, the project's
# .venv and a built build/PIIMono.ttf. The network is used only for what is missing.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
project=$(cd "$here/../.." && pwd)
bench=$project/data/external/privaite-bench
corpora="tab mapa openpii nemotron gretel_en gretel_fin privy"
cache=$HOME/.cache/privaite-bench

"$here/install.sh"
cd "$bench"
[ -x .venvs/harness/bin/python ] || envs/build.sh harness

missing=
for corpus in $corpora; do
  [ -f "$cache/corpora/$corpus.jsonl" ] || missing="$missing $corpus"
done
if [ -n "$missing" ]; then
  # shellcheck disable=SC2086
  .venvs/harness/bin/python -m pbench.sources $missing
fi

# The runner keeps the outcome of a document whose text is unchanged, whatever the font.
rm -rf results/runs/pii_font results/runs/pii_font_reference
mkdir -p "$cache/logs"
shasum -a 256 "$project/build/PIIMono.ttf"
.venvs/harness/bin/python -m pbench.run --systems pii_font,pii_font_reference \
  --corpora "$(echo "$corpora" | tr ' ' ',')" --suite text
.venvs/harness/bin/python "$here/compare.py"
