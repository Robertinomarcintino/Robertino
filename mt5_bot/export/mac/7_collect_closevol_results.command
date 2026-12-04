#!/bin/bash
# Copies the results of the close-volume Expert Advisor (folder mt5bot_closevol, small text files)
# into your clone of the data repository robertino-mt5-data, ready to commit.
# Double-click this file after EACH Strategy Tester run (a new run overwrites the files of the previous
# run for the same symbol).
cd "$(dirname "$0")" || exit 1

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

fsize() {
  wc -c < "$1" | tr -d ' '
}

echo "=== Collect the close-volume test results ==="
echo

ROOTS=()
if [ -n "${MT5BOT_SEARCH_ROOTS:-}" ]; then
  IFS=':' read -r -a ROOTS <<< "$MT5BOT_SEARCH_ROOTS"
else
  ROOTS=("$HOME/Library/Application Support" "$HOME/Library/Containers" "$HOME/.wine")
fi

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

SRC_PATH=""
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    case "$c/" in
      "$REPO"/*) continue ;;
    esac
    if [ -z "$SRC_PATH" ]; then SRC_PATH="$c"; fi
  done < <(find "$root" -maxdepth 14 -type d -name mt5bot_closevol 2>/dev/null)
done

if [ -z "$SRC_PATH" ]; then
  echo "I did not find the folder mt5bot_closevol."
  echo "Run the Expert Advisor in the Strategy Tester first (not an optimisation run), then try again."
  echo
  echo "PROBLEM: nothing to collect."
  finish 1
fi
echo "Found the results folder: mt5bot_closevol"

# Runs that contain dates from 1 December 2025 on (the period kept back for the final proof) are NOT copied:
# their files stay on this Mac. 1764547200 = 2025-12-01 00:00 on the server-time axis.
SEALED_EPOCH=1764547200
STAMP=$(date +%Y%m%d_%H%M%S)
N_FILES=0
N_BYTES=0
N_KEPT_BACK=0
for sub in "$SRC_PATH"/*; do
  [ -d "$sub" ] || continue
  subname=$(basename "$sub")
  late=0
  if [ -f "$sub/sessions.tsv" ]; then
    late=$(awk -F '\t' -v cut="$SEALED_EPOCH" 'NR > 1 && ($1 + 0 >= cut || $2 + 0 >= cut) { n++ } END { print n + 0 }' "$sub/sessions.tsv")
  fi
  if [ "$late" -eq 0 ] && [ -f "$sub/deals.tsv" ]; then
    late=$(awk -F '\t' -v cut="$SEALED_EPOCH" 'NR > 1 && $4 + 0 >= cut { n++ } END { print n + 0 }' "$sub/deals.tsv")
  fi
  if [ "$late" -eq 0 ] && [ -f "$sub/positions.tsv" ]; then
    late=$(awk -F '\t' -v cut="$SEALED_EPOCH" 'NR > 1 && ($2 + 0 >= cut || $3 + 0 >= cut) { n++ } END { print n + 0 }' "$sub/positions.tsv")
  fi
  if [ "$late" -gt 0 ]; then
    N_KEPT_BACK=$((N_KEPT_BACK + 1))
    echo "  $subname: NOT copied. This run includes dates from 1 December 2025 on."
    echo "            Its files stay on this Mac. Look at the result in the Strategy Tester."
    continue
  fi
  dest="$REPO/mt5bot_closevol/$subname/$STAMP"
  n=0
  for f in "$sub"/*.tsv; do
    [ -f "$f" ] || continue
    mkdir -p "$dest"
    if cp -p "$f" "$dest/"; then
      n=$((n + 1))
      N_FILES=$((N_FILES + 1))
      N_BYTES=$((N_BYTES + $(fsize "$f")))
    fi
  done
  echo "  $subname: $n file(s) copied to mt5bot_closevol/$subname/$STAMP"
done

if [ "$N_FILES" -eq 0 ] && [ "$N_KEPT_BACK" -gt 0 ]; then
  echo
  echo "Nothing was copied: every run found includes dates from 1 December 2025 on."
  echo "To send a run, end its test dates at 2025.11.30 or earlier."
  finish 0
fi
if [ "$N_FILES" -eq 0 ]; then
  echo
  echo "PROBLEM: the folder mt5bot_closevol has no result files (sessions.tsv, deals.tsv, positions.tsv, run_info.tsv)."
  finish 1
fi

echo
echo "Totals: $N_FILES files, $N_BYTES bytes copied to the folder mt5bot_closevol in the data repository."
echo
echo "Next, in GitHub Desktop:"
echo "  1. Open GitHub Desktop and select the repository robertino-mt5-data."
echo "  2. In the Summary box type a short text, for example: closevol test cocoa."
echo "  3. Click the blue button 'Commit to main'."
echo "  4. Click 'Push origin' (top bar)."
echo
echo "DONE: the results are staged. Nothing else was copied."
finish 0
