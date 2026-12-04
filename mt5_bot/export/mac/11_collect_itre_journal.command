#!/bin/bash
# Copies the Journal of the LAST Strategy Tester run of ITRE_v5 (the lines the bot and the tester wrote
# during the simulated period, the input lines and the [GATES] table) into your clone of the data repository robertino-mt5-data, ready to commit.
# Only lines of that run are taken: no account, server or folder names. Double-click this file after a run.
cd "$(dirname "$0")" || exit 1

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  [ -n "${TMPD:-}" ] && rm -rf "$TMPD"
  exit "$1"
}

echo "=== Collect the tester journal of ITRE_v5 ==="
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

LOG=""
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    if [ -z "$LOG" ] || [ "$f" -nt "$LOG" ]; then LOG="$f"; fi
  done < <(find "$root" -maxdepth 16 -type f -path '*/Tester/Agent-*/logs/*.log' 2>/dev/null)
done
if [ -z "$LOG" ]; then
  echo "PROBLEM: I did not find a Strategy Tester log on this Mac. Run the test first."
  finish 1
fi
echo "Tester log found."

TMPD="$(mktemp -d)"
if ! iconv -f UTF-16 -t UTF-8 "$LOG" > "$TMPD/a.txt" 2>/dev/null; then
  if ! iconv -f UTF-16LE -t UTF-8 "$LOG" > "$TMPD/a.txt" 2>/dev/null; then
    echo "PROBLEM: I could not read the tester log."
    finish 1
  fi
fi
tr -d '\r' < "$TMPD/a.txt" > "$TMPD/b.txt"
START=$(grep -n "testing of " "$TMPD/b.txt" | grep "ITRE_v5" | tail -1 | cut -d: -f1)
if [ -z "$START" ]; then
  echo "PROBLEM: the newest tester log holds no run of ITRE_v5. Run the test, then double-click this again."
  finish 1
fi
tail -n +"$START" "$TMPD/b.txt" > "$TMPD/run.txt"
NEXT=$(tail -n +2 "$TMPD/run.txt" | grep -n "testing of " | head -1 | cut -d: -f1)
if [ -n "$NEXT" ]; then head -n "$NEXT" "$TMPD/run.txt" > "$TMPD/run2.txt"; else cp "$TMPD/run.txt" "$TMPD/run2.txt"; fi

awk -F'\t' -v out="$TMPD/out.txt" -v flag="$TMPD/sealed.flag" '
{
  n = split($0, a, "\t")
  if (n >= 5) { msg = a[5]; for (i = 6; i <= n; i++) msg = msg "\t" a[i] } else msg = $0
  keep = 0
  if (NR == 1) keep = 1
  else if (msg ~ /^ *Inp[A-Za-z0-9_]+=/) keep = 1
  else if (msg ~ /^final balance /) keep = 1
  else if (msg ~ /\[GATES\]/) keep = 1
  if (msg ~ /^20[0-9][0-9]\.[0-9][0-9]\.[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] /) {
    keep = 1
    if (substr(msg, 1, 10) >= "2025.12.01") print "x" > flag
  }
  if (keep) print msg > out
}' "$TMPD/run2.txt"

if [ -f "$TMPD/sealed.flag" ]; then
  echo "This run includes dates from 1 December 2025 on. That period stays on your Mac: nothing was copied."
  echo "PROBLEM: run kept back (sealed period)."
  finish 1
fi
if [ ! -s "$TMPD/out.txt" ]; then
  echo "PROBLEM: the run has no lines to copy."
  finish 1
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
DEST="$REPO/mt5bot_itre/$STAMP"
mkdir -p "$DEST" || { echo "PROBLEM: I could not create the folder in the repository."; finish 1; }
cp "$TMPD/out.txt" "$DEST/tester_journal.txt" || { echo "PROBLEM: copy failed."; finish 1; }
LINES=$(wc -l < "$DEST/tester_journal.txt" | tr -d ' ')
echo "Copied $LINES lines into the repository folder mt5bot_itre/$STAMP"
echo
echo "Next, in GitHub Desktop:"
echo "  1. Select the repository robertino-mt5-data (top left)."
echo "  2. Bottom left, in the box Summary, type: itre journal"
echo "  3. Click Commit to main."
echo "  4. Click Push origin (top)."
echo
echo "ALL DONE"
finish 0
