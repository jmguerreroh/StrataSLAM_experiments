#!/bin/bash
# Downloads every zip of Rui5125/Elevator-VIGS (Hugging Face, CC BY-NC 4.0) into <dir>/{real,sim}/, resuming
# partial files and checking each against the SHA-256 of manifest.csv. Smallest sequences first.
# usage: download_elevator_vigs.sh <dir> [sequence ...]   (default: all of manifest.csv)
set -u
mkdir -p "${1:?usage: download_elevator_vigs.sh <dir> [sequence ...]}"
D=$(cd "$1" && pwd)
shift
URL=https://huggingface.co/datasets/Rui5125/Elevator-VIGS/resolve/main
cd "$D"
for f in manifest.csv README.md; do [ -f "$f" ] || curl -sSfL --retry 5 -o "$f" "$URL/$f"; done
rows=$(tail -n +2 manifest.csv | tr -d '\r' | sort -t, -k7,7n -k10,10n)
[ $# -gt 0 ] && rows=$(echo "$rows" | grep -E "^($(IFS='|'; echo "$*")),")
echo "$rows" | while IFS=, read -r seq arm frames scans dur zip zb zsha lzip lzb lzsha; do
  for f in "$zip:$zsha" "$lzip:$lzsha"; do
    path=${f%%:*} sha=${f##*:}
    mkdir -p "$(dirname "$path")"
    if [ -f "$path.ok" ]; then continue; fi
    for try in 1 2 3 4 5; do
      curl -sSfL -C - --retry 5 --retry-delay 10 -o "$path" "$URL/$path" || true
      if echo "$sha  $path" | sha256sum -c --quiet - 2>/dev/null; then touch "$path.ok"; echo "ok   $path"; break; fi
      echo "bad  $path (try $try)"; [ $try -ge 2 ] && rm -f "$path"
    done
  done
done
echo "download finished"
