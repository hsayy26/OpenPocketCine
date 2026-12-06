#!/bin/sh
# Self-use localization build: check out the sibling OpenCine from this account's fork.
# The upstream script pins an exact commit and verifies the SHA; for our translated
# OpenCine fork that strict check is relaxed and main is checked out instead.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
base=${1:-https://github.com/hsayy26}
grep -v '^#' "$root/opencine-pins.txt" | while read -r name sha; do
  [ -n "$name" ] || continue
  dest="$root/../$name"
  if [ -e "$dest/.git" ] && [ -z "${CI:-}" ]; then
    actual=$(git -C "$dest" rev-parse HEAD)
    echo "warning: ../$name already at $actual; leaving it in place" >&2
    continue
  fi
  if [ ! -d "$dest/.git" ]; then
    git init -q "$dest"
    git -C "$dest" remote add origin "$base/$name.git"
  fi
  git -C "$dest" fetch -q --depth 1 origin main
  git -C "$dest" -c advice.detachedHead=false checkout -q FETCH_HEAD
  echo "$name $(git -C "$dest" rev-parse --short HEAD)"
done
