#!/bin/bash
# Stages the MT5 export for upload to the data repository (robertino-mt5-data).
# It copies the small files, gzips the bulk bar files and writes a hash list.
# It NEVER copies 3_keep_local or 4_SEALED_do_not_send, unless you start it with
#   --also-local M5   (or M1)   which adds that timeframe from 3_keep_local only.
cd "$(dirname "$0")" || exit 1

MAX_BYTES=95000000
BENCH_ONLY=0
ALSO_LOCAL=()
PROBLEMS=0
N_FILES=0
N_BYTES=0
N_SKIPPED=0

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --also-local)
      if [ "${2:-}" = "M1" ] || [ "${2:-}" = "M5" ] || [ "${2:-}" = "M15" ]; then
        ALSO_LOCAL+=("$2")
        shift 2
      else
        echo "PROBLEM: --also-local needs M1, M5 or M15."
        finish 1
      fi
      ;;
    --bench-only)
      BENCH_ONLY=1
      shift
      ;;
    *)
      echo "PROBLEM: I do not understand the argument: $1"
      finish 1
      ;;
  esac
done

fsize() {
  wc -c < "$1" | tr -d ' '
}

fhash() {
  if command -v shasum > /dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    sha256sum "$1" | awk '{print $1}'
  fi
}

mb() {
  awk -v b="$1" 'BEGIN { printf "%.1f", b / 1048576 }'
}

echo "=== Collect the MT5 export for upload ==="
echo

# ---------- search roots ----------
ROOTS=()
if [ -n "${MT5BOT_SEARCH_ROOTS:-}" ]; then
  IFS=':' read -r -a ROOTS <<< "$MT5BOT_SEARCH_ROOTS"
else
  ROOTS=("$HOME/Library/Application Support" "$HOME/Library/Containers" "$HOME/.wine")
fi

# ---------- the data repository ----------
REPO=""
if [ -n "${MT5BOT_REPO:-}" ]; then
  if [ -d "$MT5BOT_REPO" ]; then REPO="$MT5BOT_REPO"; fi
elif [ -d "$HOME/Documents/GitHub/robertino-mt5-data/.git" ]; then
  REPO="$HOME/Documents/GitHub/robertino-mt5-data"
else
  while IFS= read -r d; do
    if [ -d "$d/.git" ]; then REPO="$d"; break; fi
  done < <(find "$HOME" -maxdepth 5 \( -name Library -o -name .Trash \) -prune -o -type d -name robertino-mt5-data -print 2>/dev/null)
fi

if [ -z "$REPO" ]; then
  echo "I cannot find the data repository folder 'robertino-mt5-data' on this Mac."
  echo "Please clone it first:"
  echo "  1. Open GitHub Desktop."
  echo "  2. Menu: File > Clone Repository."
  echo "  3. Pick robertino-mt5-data from the list (tab GitHub.com)."
  echo "  4. Keep the suggested folder (Documents/GitHub) and click Clone."
  echo "  5. Then double-click this file again."
  echo
  echo "PROBLEM: the repository robertino-mt5-data is not cloned yet."
  finish 1
fi
echo "Repository folder found."
if [ ! -d "$REPO/.git" ]; then
  echo "Note: it has no .git folder (testing mode?)."
fi

# ---------- find the output folders ----------
find_output() {
  # $1 = folder name. Sets FOUND_PATH (first match) and prints extra matches.
  FOUND_PATH=""
  for root in "${ROOTS[@]}"; do
    [ -n "$root" ] || continue
    [ -d "$root" ] || continue
    while IFS= read -r c; do
      [ -n "$c" ] || continue
      [ -d "$c/1_send_now_small" ] || continue
      case "$c/" in
        "$REPO"/*) continue ;;
      esac
      if [ -z "$FOUND_PATH" ]; then
        FOUND_PATH="$c"
      elif [ "$c" != "$FOUND_PATH" ]; then
        echo "  (another copy of $1 was found and ignored: $c)"
      fi
    done < <(find "$root" -maxdepth 14 -type d -name "$1" 2>/dev/null)
  done
}

# gz_stage SOURCE DESTINATION : gzip (deterministic) unless the destination is newer
gz_stage() {
  local src="$1" dst="$2" tmp size
  if [ -f "$dst" ] && [ "$dst" -nt "$src" ]; then
    N_SKIPPED=$((N_SKIPPED + 1))
    N_FILES=$((N_FILES + 1))
    N_BYTES=$((N_BYTES + $(fsize "$dst")))
    return 0
  fi
  mkdir -p "$(dirname "$dst")" || return 1
  tmp="$dst.tmp$$"
  if ! gzip -n -c "$src" > "$tmp"; then
    rm -f "$tmp"
    echo "  PROBLEM: could not compress $src"
    PROBLEMS=$((PROBLEMS + 1))
    return 1
  fi
  size=$(fsize "$tmp")
  if [ "$size" -gt "$MAX_BYTES" ]; then
    rm -f "$tmp"
    echo "  REFUSED (over 95 MB after compression): $(basename "$src")"
    PROBLEMS=$((PROBLEMS + 1))
    return 1
  fi
  mv -f "$tmp" "$dst"
  N_FILES=$((N_FILES + 1))
  N_BYTES=$((N_BYTES + size))
  return 0
}

stage_folder() {
  local name="$1" src="$2" dst f rel size n tf list line sha
  dst="$REPO/$name"
  echo "--- $name"
  mkdir -p "$dst/small" "$dst/bulk/bars" || { PROBLEMS=$((PROBLEMS + 1)); return 1; }

  # 1. small files, copied as they are
  n=0
  if [ -d "$src/1_send_now_small" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      rel=${f#"$src/1_send_now_small/"}
      size=$(fsize "$f")
      if [ "$size" -gt "$MAX_BYTES" ]; then
        echo "  REFUSED (over 95 MB): $rel"
        PROBLEMS=$((PROBLEMS + 1))
        continue
      fi
      mkdir -p "$(dirname "$dst/small/$rel")"
      if cp -p "$f" "$dst/small/$rel"; then
        n=$((n + 1))
        N_FILES=$((N_FILES + 1))
        N_BYTES=$((N_BYTES + size))
      else
        echo "  PROBLEM: could not copy $rel"
        PROBLEMS=$((PROBLEMS + 1))
      fi
    done < <(find "$src/1_send_now_small" -type f ! -name '*.tmp' -print)
  else
    echo "  PROBLEM: folder 1_send_now_small is missing"
    PROBLEMS=$((PROBLEMS + 1))
  fi
  echo "  small files copied: $n"

  # 2. bulk bar files, gzipped
  n=0
  if [ -d "$src/2_send_bulk/bars" ]; then
    while IFS= read -r f; do
      [ -n "$f" ] || continue
      rel=${f#"$src/2_send_bulk/bars/"}
      if gz_stage "$f" "$dst/bulk/bars/$rel.gz"; then n=$((n + 1)); fi
    done < <(find "$src/2_send_bulk/bars" -type f -name '*.bars' -print)
  fi
  echo "  bulk bar files ready: $n"

  # 3. optional: local bars of the chosen timeframes
  for tf in "${ALSO_LOCAL[@]}"; do
    n=0
    if [ -d "$src/3_keep_local/bars/$tf" ]; then
      while IFS= read -r f; do
        [ -n "$f" ] || continue
        rel=${f#"$src/3_keep_local/bars/$tf/"}
        if gz_stage "$f" "$dst/local/bars/$tf/$rel.gz"; then n=$((n + 1)); fi
      done < <(find "$src/3_keep_local/bars/$tf" -type f -name '*.bars' -print)
    fi
    echo "  local $tf bar files ready: $n"
  done

  # 4. manifest: hashes of the raw files in all four numbered folders
  echo "  writing the hash list (this can take a while) ..."
  list=$(cd "$src" && find 1_send_now_small 2_send_bulk 3_keep_local 4_SEALED_do_not_send -type f ! -name '*.tmp' -print 2>/dev/null | LC_ALL=C sort)
  local mf="$dst/manifest_sha256.tsv" mtmp="$dst/manifest_sha256.tsv.tmp$$" cnt=0
  printf 'path\tbytes\tsha256\n' > "$mtmp"
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    size=$(fsize "$src/$line")
    sha=$(fhash "$src/$line")
    printf '%s\t%s\t%s\n' "$line" "$size" "$sha" >> "$mtmp"
    cnt=$((cnt + 1))
  done <<< "$list"
  mv -f "$mtmp" "$mf"
  echo "  files listed in the hash list: $cnt"

  # 5. safety check: nothing sealed or local may sit in the repository folder
  if [ -n "$(find "$dst" -type d \( -name 3_keep_local -o -name 4_SEALED_do_not_send \) -print 2>/dev/null)" ]; then
    echo "  PROBLEM: a sealed or local folder is inside the repository folder."
    PROBLEMS=$((PROBLEMS + 1))
  fi
  return 0
}

# ---------- main ----------
GOT_ANY=0
EXPORT_NAMES="mt5bot_export mt5bot_export_quicktest"
if [ "$BENCH_ONLY" -eq 1 ]; then
  EXPORT_NAMES=""
  echo "Collecting only the Strategy Tester test results."
fi
for name in $EXPORT_NAMES; do
  find_output "$name"
  if [ -z "$FOUND_PATH" ]; then
    echo "Not found (fine if you did not run it): $name"
    continue
  fi
  GOT_ANY=1
  echo "Found the export folder: $name"
  stage_folder "$name" "$FOUND_PATH"
done

# ---------- Strategy Tester bench output (small text files) ----------
# Only test runs that end before 2019-01-01 are copied: later dates belong to periods that must
# not leave this computer yet.
BENCH_LIMIT=1546300800
bench_ok() {
  # $1 = file, $2 = column with the time. Returns 0 when every time is before the limit.
  [ -f "$1" ] || return 0
  awk -F'\t' -v c="$2" -v lim="$BENCH_LIMIT" 'NR > 1 && ($c + 0) >= lim { bad = 1 } END { exit bad ? 1 : 0 }' "$1"
}
BENCH_PATH=""
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    case "$c/" in
      "$REPO"/*) continue ;;
    esac
    if [ -z "$BENCH_PATH" ]; then BENCH_PATH="$c"; fi
  done < <(find "$root" -maxdepth 14 -type d -name mt5bot_bench 2>/dev/null)
done
if [ -n "$BENCH_PATH" ]; then
  GOT_ANY=1
  echo "Found the Strategy Tester test folder: mt5bot_bench"
  for sub in "$BENCH_PATH"/*; do
    [ -d "$sub" ] || continue
    subname=$(basename "$sub")
    if bench_ok "$sub/bars.tsv" 1 && bench_ok "$sub/deals.tsv" 4; then
      mkdir -p "$REPO/mt5bot_bench/$subname"
      n=0
      for f in "$sub"/*.tsv; do
        [ -f "$f" ] || continue
        if cp -p "$f" "$REPO/mt5bot_bench/$subname/"; then
          n=$((n + 1))
          N_FILES=$((N_FILES + 1))
          N_BYTES=$((N_BYTES + $(fsize "$f")))
        fi
      done
      echo "  $subname: $n file(s) copied"
    else
      echo "  $subname: NOT copied. This test ran on dates from 2019 or later."
      echo "  Please run the test again with the dates given in the guide."
      PROBLEMS=$((PROBLEMS + 1))
    fi
  done
fi

echo
if [ "$GOT_ANY" -eq 0 ]; then
  echo "I did not find any export folder (mt5bot_export or mt5bot_export_quicktest)."
  echo "Run the script in MetaTrader first, wait for its final message, then try again."
  echo
  echo "PROBLEM: nothing to collect."
  finish 1
fi

echo "Totals: $N_FILES files, $(mb "$N_BYTES") MB staged ($N_SKIPPED compressed files were already up to date)."
echo
echo "Next, in GitHub Desktop:"
echo "  1. Open GitHub Desktop and select the repository robertino-mt5-data."
echo "  2. In the Summary box type a short text, for example: MT5 export."
echo "  3. Click the blue button 'Commit to main'."
echo "  4. Click 'Push origin' (top bar)."
echo
if [ "$PROBLEMS" -gt 0 ]; then
  echo "PROBLEM: $PROBLEMS item(s) need attention (see the lines above)."
  finish 1
fi
echo "DONE: everything is staged. Nothing sealed or local was copied."
finish 0
