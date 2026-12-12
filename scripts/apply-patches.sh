#!/bin/bash
# Apply the warsaw patch tree (cp-overwrite layout) onto a mu-silicium checkout.
# patches/ mirrors mu-silicium repo-relative paths; patches-manifest.txt pins
# sha256+size of every applied file.
# usage: apply-patches.sh <mu-silicium-dir>   (default: ms)
set -euo pipefail

MS="${1:-ms}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

test -d "$MS/Platforms/Xiaomi/annibalePkg" || {
  echo "apply-patches.sh: not a mu-silicium checkout: $MS" >&2
  exit 1
}

cp -r "$ROOT/patches/." "$MS/"

# manifest paths are relative to the mu-silicium root; comment lines are ignored
(cd "$MS" && sha256sum -c --quiet "$ROOT/patches-manifest.txt")

echo "warsaw patches applied to $MS:"
find "$MS/Platforms/Xiaomi/warsawPkg" "$MS/Resources/Configs/warsaw.toml" -type f -o -type l | sort
