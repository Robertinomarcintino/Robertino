#!/bin/bash
# Copies the trade journal of the DEV-2 Expert Advisor (Mt5BotDev2_trades.csv and its .runinfo.txt, small text files
# in MetaTrader's Common/Files folder) into your clone of the data repository robertino-mt5-data, ready to commit.
# Double-click this file after a Strategy Tester run. A run that includes any date from 1 December 2025 on is NOT
# copied: that period is kept back for the final proof and stays on this Mac.
cd "$(dirname "$0")" || exit 1

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

echo "=== Collect the DEV-2 trade journal ==="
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

# the newest journal file of the EA (outside the repository)
JOURNAL=""
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    case "$f" in
      "$REPO"/*) continue ;;
    esac
    if [ -z "$JOURNAL" ] || [ "$f" -nt "$JOURNAL" ]; then JOURNAL="$f"; fi
  done < <(find "$root" -maxdepth 16 -type f -name 'Mt5BotDev2_trades.csv' 2>/dev/null)
done

if [ -z "$JOURNAL" ]; then
  echo "I did not find the file Mt5BotDev2_trades.csv."
  echo "Run the Expert Advisor Mt5BotDev2 in the Strategy Tester first (not an optimisation run), then try again."
  echo
  echo "PROBLEM: nothing to collect."
  finish 1
fi
echo "Found the journal: Mt5BotDev2_trades.csv"
INFO="$JOURNAL.runinfo.txt"

# kept back: any date from 2025.12.01 on anywhere in the journal (dates are written as YYYY.MM.DD)
LATE=$(grep -o '20[0-9][0-9]\.[0-9][0-9]\.[0-9][0-9]' "$JOURNAL" | awk '$0 >= "2025.12.01" { n++ } END { print n + 0 }')
if [ "$LATE" -gt 0 ]; then
  echo "This run includes dates from 1 December 2025 on. That period stays on your Mac: nothing was copied."
  echo "To send a run, end its test dates at 2025.11.30 or earlier."
  echo
  echo "PROBLEM: run kept back (sealed period)."
  finish 1
fi

ROWS=$(($(wc -l < "$JOURNAL" | tr -d ' ') - 1))
if [ "$ROWS" -le 0 ]; then
  echo "PROBLEM: the journal has no trades. Check the test settings (symbol USDJPY, timeframe H1) and run again."
  finish 1
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
DEST="$REPO/mt5bot_dev2/$STAMP"
mkdir -p "$DEST" || { echo "PROBLEM: I could not create the folder in the repository."; finish 1; }
cp -p "$JOURNAL" "$DEST/Mt5BotDev2_trades.csv" || { echo "PROBLEM: copy failed."; finish 1; }
if [ -f "$INFO" ]; then
  cp -p "$INFO" "$DEST/Mt5BotDev2_trades.csv.runinfo.txt" || { echo "PROBLEM: copy of the run info failed."; finish 1; }
fi
echo "Copied $ROWS trades into the repository folder mt5bot_dev2/$STAMP"
echo
echo "Next, in GitHub Desktop:"
echo "  1. Open GitHub Desktop and select the repository robertino-mt5-data."
echo "  2. In the Summary box type: dev2 test usdjpy."
echo "  3. Click the blue button 'Commit to main'."
echo "  4. Click 'Push origin' (top bar)."
echo
echo "DONE: the journal is staged. Nothing else was copied."
finish 0
