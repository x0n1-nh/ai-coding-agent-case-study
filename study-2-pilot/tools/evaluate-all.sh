#!/bin/bash
# evaluate-all.sh: evaluate the four captured runs in order (protocol section 9).
set -euo pipefail
LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for ws in dhx-ws-1 dhx-ws-2 dhx-ws-3 dhx-ws-4; do
  [ -d "$LAB/results/runs/$ws/workspace" ] || { echo "missing captured run: $LAB/results/runs/$ws" >&2; exit 1; }
done
for ws in dhx-ws-1 dhx-ws-2 dhx-ws-3 dhx-ws-4; do
  "$LAB/tools/evaluate.sh" "$LAB/results/runs/$ws"
done
