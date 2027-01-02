#!/bin/bash
# Download every raw file from the government's National Open Data Platform (open.data.gov.sa) and check its SHA-256 fingerprint.
# Usage: bash src/download.sh   (run from the project root; reads data/sources.tsv)
hash() { if command -v sha256sum > /dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
get() {
  IFS=$'\t' read -r file bytes want publisher dataset resource <<< "$1"
  out="data/raw/$file"; mkdir -p "$(dirname "$out")"
  if [ ! -f "$out" ]; then
    curl -sSfL --retry 3 -m 300 "https://open.data.gov.sa/data/api/v1/datasets/$dataset/resources/$resource/download" -o "$out.part" && mv "$out.part" "$out" \
      || { echo "FAILED $file: download it from https://open.data.gov.sa/en/datasets/view/$dataset and save it as $out"; exit 0; }
  fi
  [ "$(hash "$out")" = "$want" ] && { chmod a-w "$out"; echo "OK $bytes $out"; } \
    || echo "MISMATCH $out: delete this file and run again. If it still fails, the publisher has changed the file"
}
export -f get hash
tail -n +2 data/sources.tsv | tr '\n' '\0' | xargs -0 -n1 -P3 bash -c 'get "$0"'
