#!/usr/bin/env bash
# fetch_gguf.sh — parallel ranged download of a public HuggingFace GGUF file.
# Usage: fetch_gguf.sh <dest_dir> <repo> <filename> [parallel=4] [chunk_mb=100]
set -u
dest="$1"; repo="$2"; fn="$3"; par="${4:-4}"; chunkmb="${5:-100}"
mkdir -p "$dest"
out="$dest/$fn"
url="https://huggingface.co/$repo/resolve/main/$fn"
size=$(curl -sIL "$url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{v=$2} END{print v}')
if [ -z "$size" ]; then echo "[FAIL] $fn: no content-length"; exit 1; fi
if [ -f "$out" ] && [ "$(stat -c %s "$out")" = "$size" ]; then
  echo "[skip] $fn $((size/1000000)) MB present"; exit 0
fi
echo "[get ] $repo/$fn  $size bytes  ($(awk "BEGIN{printf \"%.2f\", $size/1e9}") GB)"
chunk=$((chunkmb * 1024 * 1024))
tmp="$dest/.parts_${fn//\//_}"
mkdir -p "$tmp"
i=0; start=0
: > "$tmp/list"
while [ "$start" -lt "$size" ]; do
  end=$((start + chunk - 1)); [ "$end" -ge "$size" ] && end=$((size - 1))
  echo "$i $start $end" >> "$tmp/list"
  i=$((i + 1)); start=$((end + 1))
done
t0=$(date +%s)
fetch_one() {
  local idx="$1" s="$2" e="$3" p="$tmp/part.$1"
  local want=$((e - s + 1))
  if [ -f "$p" ] && [ "$(stat -c %s "$p")" = "$want" ]; then return 0; fi
  curl -sS -L --retry 8 --retry-delay 3 -r "$s-$e" -o "$p" "$url" || return 1
  [ "$(stat -c %s "$p")" = "$want" ]
}
export -f fetch_one; export url tmp
cat "$tmp/list" | xargs -P "$par" -n 3 bash -c 'fetch_one "$@"' _ || { echo "[FAIL] $fn: chunk failed"; exit 1; }
# Assemble destructively: append each part, then delete it. This keeps peak
# disk use near the file size instead of double it.
: > "$out.part"
awk '{print $1}' "$tmp/list" | while read -r idx; do
  cat "$tmp/part.$idx" >> "$out.part" || exit 1
  rm -f "$tmp/part.$idx"
done
mv "$out.part" "$out"
t1=$(date +%s); el=$((t1 - t0)); [ "$el" -lt 1 ] && el=1
got=$(stat -c %s "$out")
echo "[done] $fn  $got bytes in ${el}s ($(awk "BEGIN{printf \"%.1f\", $got/$el/1e6}") MB/s)"
[ "$got" = "$size" ] || { echo "[FAIL] $fn size mismatch"; exit 1; }
rm -rf "$tmp"
