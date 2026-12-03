#!/bin/bash
# Copies Mt5BotExport.mq5 into every MetaTrader 5 "Scripts" folder found on this Mac.
# Double-click this file. Nothing is changed except adding that one file.
cd "$(dirname "$0")" || exit 1
HERE="$(pwd)"
SRC="$(cd "$HERE/.." && pwd)/Mt5BotExport.mq5"

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

echo "=== Install the export script into MetaTrader 5 ==="
echo

if [ ! -f "$SRC" ]; then
  echo "I cannot find Mt5BotExport.mq5 next to the mac folder."
  echo "PROBLEM: the file Mt5BotExport.mq5 is missing."
  finish 1
fi

ROOTS=()
if [ -n "${MT5BOT_SEARCH_ROOTS:-}" ]; then
  IFS=':' read -r -a ROOTS <<< "$MT5BOT_SEARCH_ROOTS"
else
  ROOTS=("$HOME/Library/Application Support" "$HOME/Library/Containers" "$HOME/.wine")
fi

FOUND=()
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  echo "Looking in: $root"
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    dup=0
    for e in "${FOUND[@]}"; do
      if [ "$e" = "$d" ]; then dup=1; fi
    done
    if [ "$dup" -eq 0 ]; then FOUND+=("$d"); fi
  done < <(find "$root" -maxdepth 14 -type d -path '*/MQL5/Scripts' 2>/dev/null)
done

echo
if [ "${#FOUND[@]}" -eq 0 ]; then
  echo "I did not find a MetaTrader 5 Scripts folder."
  echo "Please copy the file by hand:"
  echo "  1. Open MetaTrader 5."
  echo "  2. Menu: File > Open Data Folder."
  echo "  3. Open the folder MQL5, then the folder Scripts."
  echo "  4. Drag the file Mt5BotExport.mq5 into it."
  echo "     (It is in the folder above this one: $(dirname "$SRC"))"
  echo
  echo "What to do next:"
  echo "  In MetaTrader open MetaEditor (key F4), open Mt5BotExport.mq5, press F7 to compile."
  echo "  Back in MetaTrader: Navigator > Scripts > right click > Refresh."
  echo "  Drag Mt5BotExport onto any chart and keep Mode = QUICK_TEST."
  echo
  echo "PROBLEM: automatic copy was not possible (no Scripts folder found)."
  finish 1
fi

BENCH_SRC="$(cd "$HERE/../.." && pwd)/ea/bench_v1/Mt5BotBench.mq5"
OK=0
BAD=0
BENCH_OK=0
for d in "${FOUND[@]}"; do
  if cp -f "$SRC" "$d/Mt5BotExport.mq5"; then
    echo "Copied the script into:"
    echo "  $d"
    OK=$((OK + 1))
  else
    echo "COULD NOT copy into:"
    echo "  $d"
    BAD=$((BAD + 1))
  fi
  # the Strategy Tester test bot goes into the Experts folder next to Scripts
  experts="${d%/Scripts}/Experts"
  if [ -f "$BENCH_SRC" ] && [ -d "$experts" ]; then
    if cp -f "$BENCH_SRC" "$experts/Mt5BotBench.mq5"; then
      echo "Copied the test bot (Mt5BotBench) into:"
      echo "  $experts"
      BENCH_OK=$((BENCH_OK + 1))
    else
      echo "COULD NOT copy the test bot into:"
      echo "  $experts"
      BAD=$((BAD + 1))
    fi
  fi
done

echo
echo "What to do next:"
echo "  1. Open MetaTrader 5."
echo "  2. Press F4 to open MetaEditor. In the left list open Scripts,"
echo "     double-click Mt5BotExport.mq5, then press F7 (Compile)."
echo "     It must say 0 errors. If it shows errors, send me a screenshot."
echo "  3. Back in MetaTrader: Navigator window > Scripts > right click > Refresh."
echo "  4. Drag Mt5BotExport onto any chart. Keep Mode = QUICK_TEST. Click OK."
echo "  5. Wait for the message 'QUICK TEST finished'. Then double-click"
echo "     2_collect_for_upload.command."

echo
if [ "$BAD" -gt 0 ] || [ "$OK" -eq 0 ]; then
  echo "PROBLEM: copied to $OK place(s), failed in $BAD place(s)."
  finish 1
fi
echo "DONE: the script was copied to $OK place(s), the test bot to $BENCH_OK place(s)."
finish 0
