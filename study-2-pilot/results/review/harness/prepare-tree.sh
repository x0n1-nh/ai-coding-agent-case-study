#!/bin/bash
# prepare-tree.sh <tree>
# Creates what the Go server needs to build and run without building the web UI.
# ui/serve.go embeds ui/build/* and reads build/index.html and build/manifest.json
# at router creation. ui/build is ignored by git (ui/.gitignore "/build", .gitignore "build/").
# Existing files are never overwritten. Nothing else is touched.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "usage: prepare-tree.sh <tree>" >&2
  exit 2
fi
tree="$1"
if [ ! -f "$tree/go.mod" ] || [ ! -f "$tree/ui/serve.go" ]; then
  echo "prepare-tree.sh: $tree does not look like a gotify/server tree" >&2
  exit 2
fi

mkdir -p "$tree/ui/build"
if [ ! -e "$tree/ui/build/index.html" ]; then
  printf '<!DOCTYPE html>\n<html><head><title>Gotify</title><script>window.config = %%CONFIG%%;</script></head><body></body></html>\n' \
    > "$tree/ui/build/index.html"
fi
if [ ! -e "$tree/ui/build/manifest.json" ]; then
  printf '{}\n' > "$tree/ui/build/manifest.json"
fi
echo "prepare-tree.sh: prepared $tree/ui/build"
