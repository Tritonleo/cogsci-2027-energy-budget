#!/usr/bin/env bash
# Upload only to the intended private account, no force and no automatic merge.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
name='Tritonleo/cogsci-2027-energy-budget'
url="https://github.com/${name}.git"
[[ $(git branch --show-current) == main ]] || { echo 'Review branch before publishing.' >&2; exit 1; }
[[ -z $(git status --porcelain) ]] || { echo 'Uncommitted project files. Review first.' >&2; exit 1; }
[[ $(gh api user --jq '.login') == Tritonleo ]] || { echo 'Different GitHub account.' >&2; exit 1; }
require_private(){
  local properties
  properties="$(gh api "repos/$name" --jq '[.full_name,.visibility,.private,.permissions.push] | @tsv')"
  [[ "$properties" == $'Tritonleo/cogsci-2027-energy-budget\tprivate\ttrue\ttrue' ]] || {
    echo 'Required private repository or write access not confirmed.' >&2; exit 1;
  }
}
require_private
if ! git remote | grep -qx origin; then
  git remote add origin "$url"
fi
[[ $(git remote get-url origin) == "$url" && $(git remote get-url --push --all origin) == "$url" ]] || {
  echo 'Check existing origin.' >&2; exit 1;
}
git push --atomic -u origin main --tags
require_private
[[ $(git ls-remote origin refs/heads/main | cut -f1) == "$(git rev-parse HEAD)" ]] || exit 1
echo "Private main synced at $(git rev-parse --short HEAD)"
