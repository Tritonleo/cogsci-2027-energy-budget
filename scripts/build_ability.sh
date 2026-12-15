#!/usr/bin/env bash
# Use headers matching the engine binary pinned in config/technical.json.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
root=$PWD
work="$(dirname "$PWD")/work"
mkdir -p "$work/ability-headers"
cd "$work/ability-headers"
url=https://raw.githubusercontent.com/ggml-org/llama.cpp/88405c1afe4557e6e90e078650d94d61a3a568aa
for file in include/llama.h ggml/include/{ggml.h,ggml-cpu.h,ggml-backend.h,ggml-opt.h,ggml-alloc.h,gguf.h}; do
  if [[ ! -f ${file##*/} ]]; then
    curl -fsSL --retry 2 "$url/$file" -o "${file##*/}"
  fi
done
sha256sum -c "$root/config/ability_headers.sha256"
g++ -O2 -std=c++17 -Wall -Wextra -Wno-deprecated-declarations -I. "$root/src/ability/batch.cpp" \
  -L"$work/llama" -Wl,-rpath,'$ORIGIN/llama' -lllama -lggml -lggml-base -o "$work/ability-batch"
