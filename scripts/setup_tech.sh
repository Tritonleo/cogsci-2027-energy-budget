#!/usr/bin/env bash
# Optional, Linux x86-64. Only downloads the fixed technical pilot engine and weights.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
work="${1:-$root/../work}"
mkdir -p "$work"
cd "$work"
param(){ python -c 'import json,sys;print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$root/config/technical.json" "$1"; }
checked_download(){
  local url="$1" filename="$2" hash="$3"
  if [[ ! -f "$filename" ]]; then
    curl --fail --silent --show-error --location --retry 2 --output "$filename.tmp" "$url"
    echo "$hash  $filename.tmp" | sha256sum --check -
    mv "$filename.tmp" "$filename"
  fi
  echo "$hash  $filename" | sha256sum --check -
}
checked_download "https://huggingface.co/$(param model_repo)/resolve/$(param revision)/$(param file)" "$(param file)" "$(param sha256)"
checked_download 'https://github.com/ggml-org/llama.cpp/releases/download/b13171/llama-b13171-bin-ubuntu-x64.tar.gz' engine.tar.gz "$(param linux_archive_sha256)"
if [[ ! -x llama/llama-server ]]; then
  mkdir -p llama
  tar --no-same-owner -xzf engine.tar.gz -C llama --strip-components=1
fi
./llama/llama-server --version
