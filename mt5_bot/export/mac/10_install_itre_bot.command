#!/bin/bash
# Copies the Expert Advisor ITRE_v5.mq5 into the MetaTrader 5 folder MQL5/Experts and the script
# ITRE_v5_CalendarExport.mq5 into MQL5/Scripts. Both files are looked for first next to this command, then in
# your Downloads folder. Double-click this file. Nothing else is changed. The files are copied exactly as they
# are; this command never edits them.
finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

echo "=== Install ITRE_v5 and ITRE_v5_CalendarExport into MetaTrader 5 ==="
echo
DL="${MT5BOT_DOWNLOADS:-$HOME/Downloads}"
# The two files may lie next to this command (same folder); that place is used first.
HERE="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
if [ -n "$HERE" ] && [ -f "$HERE/ITRE_v5.mq5" ] && [ -f "$HERE/ITRE_v5_CalendarExport.mq5" ]; then
  DL="$HERE"
fi
echo "Taking the two files from: $DL"
echo
EA="$DL/ITRE_v5.mq5"
SC="$DL/ITRE_v5_CalendarExport.mq5"
MISSING=0
for f in "$EA" "$SC"; do
  if [ ! -f "$f" ]; then
    echo "I cannot find: $f"
    MISSING=1
  fi
done
if [ "$MISSING" -eq 1 ]; then
  echo
  echo "Save both files from the chat into your Downloads folder with exactly these names:"
  echo "  ITRE_v5.mq5"
  echo "  ITRE_v5_CalendarExport.mq5"
  echo "(If the Mac added \" (1)\" or \".txt\" to a name, rename the file first.)"
  echo
  echo "PROBLEM: a file is missing in Downloads. Nothing was copied."
  finish 1
fi

for f in "$EA" "$SC"; do
  if ! head -c 1 "$f" >/dev/null 2>&1; then
    echo "The Mac does not let this window read: $f"
    echo
    echo "Fix (once): Apple menu > System Settings > Privacy & Security > Files and Folders > Terminal >"
    echo "switch ON \"Downloads Folder\". Then double-click this command again."
    echo "Or: copy the two files into the same folder as this command and double-click it again."
    echo
    echo "PROBLEM: the Mac blocked reading the file. Nothing was copied."
    finish 1
  fi
done

ROOTS=()
if [ -n "${MT5BOT_SEARCH_ROOTS:-}" ]; then
  IFS=':' read -r -a ROOTS <<< "$MT5BOT_SEARCH_ROOTS"
else
  ROOTS=("$HOME/Library/Application Support" "$HOME/Library/Containers" "$HOME/.wine")
fi

EXPERTS=()
SCRIPTS=()
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  echo "Looking in: $root"
  while IFS= read -r d; do
    [ -n "$d" ] && EXPERTS+=("$d")
  done < <(find "$root" -maxdepth 14 -type d -path '*/MQL5/Experts' 2>/dev/null | sort -u)
  while IFS= read -r d; do
    [ -n "$d" ] && SCRIPTS+=("$d")
  done < <(find "$root" -maxdepth 14 -type d -path '*/MQL5/Scripts' 2>/dev/null | sort -u)
done
echo

BAD=0
if [ "${#EXPERTS[@]}" -eq 0 ]; then
  echo "I did not find a MetaTrader 5 Experts folder."
  echo "By hand: MetaTrader 5 > File > Open Data Folder > MQL5 > Experts, drag ITRE_v5.mq5 into it."
  BAD=1
fi
for d in "${EXPERTS[@]}"; do
  if cp -f "$EA" "$d/ITRE_v5.mq5" && cmp -s "$EA" "$d/ITRE_v5.mq5"; then
    echo "Copied the Expert Advisor ITRE_v5.mq5 into:"
    echo "  $d"
  else
    echo "COULD NOT copy the Expert Advisor ITRE_v5.mq5 into:"
    echo "  $d"
    BAD=1
  fi
done

if [ "${#SCRIPTS[@]}" -eq 0 ]; then
  echo "I did not find a MetaTrader 5 Scripts folder."
  echo "By hand: MetaTrader 5 > File > Open Data Folder > MQL5 > Scripts, drag ITRE_v5_CalendarExport.mq5 into it."
  BAD=1
fi
for d in "${SCRIPTS[@]}"; do
  if cp -f "$SC" "$d/ITRE_v5_CalendarExport.mq5" && cmp -s "$SC" "$d/ITRE_v5_CalendarExport.mq5"; then
    echo "Copied the script ITRE_v5_CalendarExport.mq5 into:"
    echo "  $d"
  else
    echo "COULD NOT copy the script ITRE_v5_CalendarExport.mq5 into:"
    echo "  $d"
    BAD=1
  fi
done

echo
if [ "$BAD" -ne 0 ]; then
  echo "PROBLEM: not everything was copied. Send me a screenshot of this window."
  finish 1
fi
echo "What to do next:"
echo "  1. Open MetaTrader 5 and press F4 (MetaEditor)."
echo "  2. In the left list open Experts, double-click ITRE_v5.mq5, press F7 (Compile)."
echo "  3. Open Scripts, double-click ITRE_v5_CalendarExport.mq5, press F7 (Compile)."
echo "  4. Send me a screenshot of the bottom panel (errors and warnings) for both files."
echo
echo "ALL DONE"
finish 0
