#!/bin/bash
# Download the approved raw files at a pinned commit and verify each against its git checksum.
# Usage: bash src/download.sh   (run from the project root; reads data/sources.tsv)
SHA=$(cat data/SOURCE_COMMIT.txt)
export SHA
get() {
  IFS=$'\t' read -r size want src <<< "$1"
  case "$src" in rega/*) d=rega;; moj/*) d=moj;; *) d=docs;; esac
  out="data/raw/$d/$(basename "$src")"
  if [ ! -f "$out" ]; then
    curl -sSfL --retry 3 -m 90 "https://raw.githubusercontent.com/civillizard/Saudi-Real-Estate-Data/$SHA/$src" -o "$out.part" && mv "$out.part" "$out" || { echo "FAILED $src"; exit 0; }
  fi
  have=$(git hash-object --no-filters "$out")
  [ "$have" = "$want" ] && { chmod a-w "$out"; echo "OK $size $out"; } || echo "MISMATCH $out: delete this file and run again"
}
export -f get
mkdir -p data/raw/rega data/raw/moj data/raw/docs
tr '\n' '\0' < data/sources.tsv | xargs -0 -n1 -P6 bash -c 'get "$0"'
