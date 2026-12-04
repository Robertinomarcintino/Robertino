#!/bin/bash
# Copies the owner's own Expert Advisor Robertino_Hybrid_v1_1.mq5 (version 1.1, required) and its data file
# regime_state.csv (required) from the Downloads folder into MetaTrader 5. If Robertino_Hybrid_v1.mq5 (his original
# version 1.0) is also in Downloads it is copied too. Double-click this file. Nothing else is changed. The files are
# copied exactly as they are; this command never edits them.
finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

echo "=== Install Robertino_Hybrid_v1_1 and regime_state.csv into MetaTrader 5 ==="
echo
DL="${MT5BOT_DOWNLOADS:-$HOME/Downloads}"
# The two files may also lie next to this command (same folder); that place is used first.
HERE="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
if [ -n "$HERE" ] && [ -f "$HERE/Robertino_Hybrid_v1_1.mq5" ] && [ -f "$HERE/regime_state.csv" ]; then
  DL="$HERE"
fi
echo "Taking the two files from: $DL"
echo
EA="$DL/Robertino_Hybrid_v1_1.mq5"
EA_OLD="$DL/Robertino_Hybrid_v1.mq5"
CSV="$DL/regime_state.csv"
MISSING=0
for f in "$EA" "$CSV"; do
  if [ ! -f "$f" ]; then
    echo "I cannot find: $f"
    MISSING=1
  fi
done
if [ "$MISSING" -eq 1 ]; then
  echo
  echo "Save both files from the chat into your Downloads folder with exactly these names:"
  echo "  Robertino_Hybrid_v1_1.mq5"
  echo "  regime_state.csv"
  echo "(If the Mac added \" (1)\" or \".txt\" to a name, rename the file first.)"
  echo
  echo "PROBLEM: a file is missing in Downloads. Nothing was copied."
  finish 1
fi

for f in "$EA" "$CSV"; do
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
COMMON=()
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  echo "Looking in: $root"
  while IFS= read -r d; do
    [ -n "$d" ] && EXPERTS+=("$d")
  done < <(find "$root" -maxdepth 14 -type d -path '*/MQL5/Experts' 2>/dev/null | sort -u)
  while IFS= read -r d; do
    [ -n "$d" ] && COMMON+=("$d")
  done < <(find "$root" -maxdepth 14 -type d -path '*/Terminal/Common/Files' 2>/dev/null | sort -u)
done
echo

BAD=0
if [ "${#EXPERTS[@]}" -eq 0 ]; then
  echo "I did not find a MetaTrader 5 Experts folder."
  echo "By hand: MetaTrader 5 > File > Open Data Folder > MQL5 > Experts, drag Robertino_Hybrid_v1_1.mq5 into it."
  BAD=1
fi
for d in "${EXPERTS[@]}"; do
  if cp -f "$EA" "$d/Robertino_Hybrid_v1_1.mq5" && cmp -s "$EA" "$d/Robertino_Hybrid_v1_1.mq5"; then
    echo "Copied the Expert Advisor (version 1.1) into:"
    echo "  $d"
  else
    echo "COULD NOT copy the Expert Advisor (version 1.1) into:"
    echo "  $d"
    BAD=1
  fi
  if [ -f "$EA_OLD" ]; then
    if cp -f "$EA_OLD" "$d/Robertino_Hybrid_v1.mq5" && cmp -s "$EA_OLD" "$d/Robertino_Hybrid_v1.mq5"; then
      echo "Also copied your original Robertino_Hybrid_v1.mq5 into the same folder."
    else
      echo "COULD NOT copy your original Robertino_Hybrid_v1.mq5 into:"
      echo "  $d"
      BAD=1
    fi
  fi
done

if [ "${#COMMON[@]}" -eq 0 ]; then
  echo "I did not find the shared MetaTrader folder (Terminal/Common/Files)."
  echo "By hand: MetaEditor (F4) > File > Open Common Data Folder > Files, drag regime_state.csv into it."
  BAD=1
fi
for d in "${COMMON[@]}"; do
  if cp -f "$CSV" "$d/regime_state.csv" && cmp -s "$CSV" "$d/regime_state.csv"; then
    echo "Copied regime_state.csv into:"
    echo "  $d"
  else
    echo "COULD NOT copy regime_state.csv into:"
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
echo "  2. In the left list open Experts, double-click Robertino_Hybrid_v1_1.mq5, press F7 (Compile)."
echo "  3. Send me a screenshot of the bottom panel (errors and warnings)."
echo
echo "ALL DONE"
finish 0
