#!/usr/bin/env bash
# Local, self-contained Git backup. Refuse to replace prior snapshots.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
[[ -z $(git status --porcelain) ]] || { echo "Commit reviewed files before backup." >&2; exit 1; }
umask 077
dir="$(dirname "$PWD")/backups"
mkdir -p "$dir"
target="$dir/cogsci-2027-energy-budget-$(git rev-parse --short HEAD).bundle"
if [[ ! -e "$target" ]]; then
  git bundle create "$target" main --tags
fi
git bundle verify "$target"
[[ $(git bundle list-heads "$target" refs/heads/main | cut -d' ' -f1) == "$(git rev-parse HEAD)" ]]
sha256sum "$target"
