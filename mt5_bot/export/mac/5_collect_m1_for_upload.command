#!/bin/bash
# Stages the 1-minute (M1) short list export for upload to the data repository (robertino-mt5-data).
# Source : the folder mt5bot_export_m1 written by Mt5BotExport (Mode = M1_SHORTLIST).
# Target : <repository>/mt5bot_export_m1/   small/ (log, inventory), local/bars/M1/ (gzipped bars),
#          manifest_sha256.tsv (one row per raw file: path, bytes, sha256, staged files).
# It reads ONLY 1_send_now_small and 3_keep_local/bars/M1 of that folder. It never opens, lists or
# copies the sealed folder (4_SEALED_do_not_send), and it refuses a source path that points into it.
# A bar file whose compressed size would pass SPLIT_AT bytes is cut at year-block boundaries into
# NAME.part01.bars.gz, NAME.part02.bars.gz, ... (join them by concatenating the unpacked parts).
# Test hooks (environment): MT5BOT_SEARCH_ROOTS, MT5BOT_REPO, M1_SPLIT_AT, M1_MAX_BYTES.
cd "$(dirname "$0")" || exit 1

OUT_NAME="mt5bot_export_m1"
SPLIT_AT=${M1_SPLIT_AT:-80000000}
MAX_BYTES=${M1_MAX_BYTES:-95000000}
PART_TARGET=$((SPLIT_AT * 3 / 4))
STANDARD_LIST="Cocoa Coffee Cotton Sugar LDSugar XAUUSD XAGUSD SpotCrude SpotBrent NatGas US30 US500 NAS100 GER40 UK100"
PROBLEMS=0
N_FILES=0
N_BYTES=0
N_SKIPPED=0
N_SPLIT=0
BIGGEST=0

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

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

echo "=== Collect the 1-minute (M1) export for upload ==="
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

# ---------- find the output folder (exact name, outside the repository) ----------
SRC=""
for root in "${ROOTS[@]}"; do
  [ -n "$root" ] || continue
  [ -d "$root" ] || continue
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    [ -d "$c/1_send_now_small" ] || continue
    case "$c/" in
      "$REPO"/*) continue ;;
    esac
    if [ -z "$SRC" ]; then
      SRC="$c"
    elif [ "$c" != "$SRC" ]; then
      echo "  (another copy of $OUT_NAME was found and ignored: $c)"
    fi
  done < <(find "$root" -maxdepth 14 -type d -name "$OUT_NAME" 2>/dev/null)
done

if [ -z "$SRC" ]; then
  echo "I did not find the folder $OUT_NAME."
  echo "Run the script in MetaTrader first (Mode = M1_SHORTLIST), wait for its final message, then try again."
  echo
  echo "PROBLEM: nothing to collect."
  finish 1
fi
echo "Found the export folder: $OUT_NAME"

M1_SRC="$SRC/3_keep_local/bars/M1"
SMALL_SRC="$SRC/1_send_now_small"
DST="$REPO/$OUT_NAME"
DST_M1="$DST/local/bars/M1"

# the M1 source folder must exist and must not lead into the sealed folder
if [ ! -d "$M1_SRC" ]; then
  echo "There is no M1 bar folder in $OUT_NAME. The script may not have finished its first symbol,"
  echo "or Mode was not M1_SHORTLIST."
  echo
  echo "PROBLEM: no M1 bar files found."
  finish 1
fi
REAL_M1=$(cd "$M1_SRC" && pwd -P)
case "$REAL_M1" in
  *4_SEALED*)
    echo "PROBLEM: the M1 folder points into the sealed folder. Refusing to continue."
    finish 1
    ;;
esac

mkdir -p "$DST/small" "$DST_M1" || { echo "PROBLEM: cannot create folders in the repository."; finish 1; }

# ---------- helpers ----------
# split_blocks SRC PREFIX BUDGET : cuts a .bars file between year blocks into PREFIX.partNN.bars
# (each part about BUDGET raw bytes at most, a block is never cut). Prints the number of parts.
split_blocks() {
  perl -e '
use strict;
use warnings;
my ($src, $prefix, $budget) = @ARGV;
open(my $in, "<:raw", $src) or die "cannot open $src\n";
my $part = 0;
my $out;
my $cur = 0;
while (1) {
  my $h;
  my $n = read($in, $h, 24);
  last if !defined($n) || $n == 0;
  die "truncated header\n" if $n != 24;
  my ($magic, $enc, $cnt) = unpack("l< l< l<", $h);
  die "bad magic\n" if ($magic & 0xFFFFFFFF) != 0x3142354D;
  die "bad encoding\n" if $enc != 1 && $enc != 2;
  die "bad count\n" if $cnt < 1;
  my $body = $cnt * ($enc == 1 ? 44 : 60);
  my $bsz = 24 + $body;
  if (!defined($out) || ($cur > 0 && $cur + $bsz > $budget)) {
    close($out) if defined($out);
    $part++;
    my $name = sprintf("%s.part%02d.bars", $prefix, $part);
    open($out, ">:raw", $name) or die "cannot write $name\n";
    $cur = 0;
  }
  my $b;
  my $m = read($in, $b, $body);
  die "truncated block\n" if !defined($m) || $m != $body;
  print $out $h, $b;
  $cur += $bsz;
}
close($out) if defined($out);
die "no blocks\n" if $part == 0;
print "$part\n";
' "$1" "$2" "$3"
}

note_size() {
  N_FILES=$((N_FILES + 1))
  N_BYTES=$((N_BYTES + $1))
  if [ "$1" -gt "$BIGGEST" ]; then BIGGEST=$1; fi
}

# stage_bars SOURCE REL : REL is the file name below the M1 folder (SYMBOL.bars)
stage_bars() {
  local src="$1" rel="$2" stem dst_dir whole tmp size raw gzsize k budget attempt p i ok part_tmp partname
  case "$src" in
    *4_SEALED_do_not_send*)
      echo "  REFUSED (sealed folder): $rel"
      PROBLEMS=$((PROBLEMS + 1))
      return 1
      ;;
  esac
  stem=${rel%.bars}
  dst_dir=$(dirname "$DST_M1/$rel")
  whole="$DST_M1/$stem.bars.gz"
  mkdir -p "$dst_dir" || return 1
  # up to date?
  if [ -f "$whole" ] && [ "$whole" -nt "$src" ]; then
    N_SKIPPED=$((N_SKIPPED + 1))
    note_size "$(fsize "$whole")"
    return 0
  fi
  if [ ! -f "$whole" ] && [ -f "$DST_M1/$stem.part01.bars.gz" ] && [ "$DST_M1/$stem.part01.bars.gz" -nt "$src" ]; then
    N_SKIPPED=$((N_SKIPPED + 1))
    N_SPLIT=$((N_SPLIT + 1))
    for p in "$DST_M1/$stem".part*.bars.gz; do
      [ -f "$p" ] || continue
      note_size "$(fsize "$p")"
    done
    return 0
  fi
  tmp="$whole.tmp$$"
  if ! gzip -n -c "$src" > "$tmp"; then
    rm -f "$tmp"
    echo "  PROBLEM: could not compress $rel"
    PROBLEMS=$((PROBLEMS + 1))
    return 1
  fi
  gzsize=$(fsize "$tmp")
  if [ "$gzsize" -le "$SPLIT_AT" ]; then
    rm -f "$DST_M1/$stem".part*.bars.gz
    mv -f "$tmp" "$whole"
    note_size "$gzsize"
    return 0
  fi
  # too big for one file: cut at year-block boundaries
  rm -f "$tmp"
  raw=$(fsize "$src")
  k=$(( (gzsize + PART_TARGET - 1) / PART_TARGET ))
  if [ "$k" -lt 2 ]; then k=2; fi
  budget=$(( (raw + k - 1) / k ))
  ok=0
  part_tmp=$(mktemp -d "${TMPDIR:-/tmp}/m1split.XXXXXX") || { PROBLEMS=$((PROBLEMS + 1)); return 1; }
  attempt=0
  while [ "$attempt" -lt 4 ]; do
    attempt=$((attempt + 1))
    rm -f "$part_tmp"/*
    if ! split_blocks "$src" "$part_tmp/$(basename "$stem")" "$budget" > /dev/null; then
      echo "  PROBLEM: could not split $rel (is the file damaged?)"
      break
    fi
    ok=1
    for p in "$part_tmp"/*.bars; do
      gzip -n -c "$p" > "$p.gz" || ok=0
      size=$(fsize "$p.gz")
      if [ "$size" -gt "$MAX_BYTES" ]; then ok=0; fi
    done
    if [ "$ok" -eq 1 ]; then break; fi
    budget=$((budget / 2))
  done
  if [ "$ok" -ne 1 ]; then
    rm -rf "$part_tmp"
    echo "  REFUSED (could not make parts under the size limit): $rel"
    PROBLEMS=$((PROBLEMS + 1))
    return 1
  fi
  rm -f "$whole" "$DST_M1/$stem".part*.bars.gz
  i=0
  for p in "$part_tmp"/*.bars.gz; do
    partname=$(basename "$p")
    mv -f "$p" "$dst_dir/$partname"
    note_size "$(fsize "$dst_dir/$partname")"
    i=$((i + 1))
  done
  rm -rf "$part_tmp"
  N_SPLIT=$((N_SPLIT + 1))
  echo "  $rel was split into $i parts (it would have been over $(mb "$SPLIT_AT") MB in one file)"
  return 0
}

# ---------- 1. small files ----------
n=0
while IFS= read -r f; do
  [ -n "$f" ] || continue
  rel=${f#"$SMALL_SRC/"}
  size=$(fsize "$f")
  if [ "$size" -gt "$MAX_BYTES" ]; then
    echo "  REFUSED (over $(mb "$MAX_BYTES") MB): $rel"
    PROBLEMS=$((PROBLEMS + 1))
    continue
  fi
  mkdir -p "$(dirname "$DST/small/$rel")"
  if cp -p "$f" "$DST/small/$rel"; then
    n=$((n + 1))
    note_size "$size"
  else
    echo "  PROBLEM: could not copy $rel"
    PROBLEMS=$((PROBLEMS + 1))
  fi
done < <(find "$SMALL_SRC" -type f ! -name '*.tmp' -print)
echo "Small files copied: $n"

# ---------- 2. M1 bar files (gzip, split when too big) ----------
n=0
FOUND_STEMS=""
while IFS= read -r f; do
  [ -n "$f" ] || continue
  rel=${f#"$M1_SRC/"}
  if stage_bars "$f" "$rel"; then
    n=$((n + 1))
    FOUND_STEMS="$FOUND_STEMS ${rel%.bars} "
  fi
done < <(find "$M1_SRC" -type f -name '*.bars' -print | LC_ALL=C sort)
echo "M1 bar files ready: $n"

# ---------- 3. hash list (extends an existing one) ----------
echo "Writing the hash list (this can take a minute) ..."
MF="$DST/manifest_sha256.tsv"
NEW="$MF.new$$"
MTMP="$MF.tmp$$"
: > "$NEW"
list=$(cd "$SRC" && { find 1_send_now_small -type f ! -name '*.tmp' -print; find 3_keep_local/bars/M1 -type f -name '*.bars' -print; } 2>/dev/null | LC_ALL=C sort)
cnt=0
while IFS= read -r line; do
  [ -n "$line" ] || continue
  size=$(fsize "$SRC/$line")
  sha=$(fhash "$SRC/$line")
  staged=""
  case "$line" in
    1_send_now_small/*)
      staged="small/${line#1_send_now_small/}"
      ;;
    3_keep_local/bars/M1/*)
      base=${line#3_keep_local/bars/M1/}
      stem=${base%.bars}
      if [ -f "$DST_M1/$stem.bars.gz" ]; then
        staged="local/bars/M1/$stem.bars.gz"
      else
        for p in "$DST_M1/$stem".part*.bars.gz; do
          [ -f "$p" ] || continue
          if [ -n "$staged" ]; then staged="$staged;"; fi
          staged="$staged""local/bars/M1/$(basename "$p")"
        done
      fi
      ;;
  esac
  printf '%s\t%s\t%s\t%s\n' "$line" "$size" "$sha" "$staged" >> "$NEW"
  cnt=$((cnt + 1))
done <<< "$list"
printf 'path\tbytes\tsha256\tstaged\n' > "$MTMP"
if [ -f "$MF" ]; then
  # keep rows of earlier runs for files that are not in this run's list
  awk -F'\t' 'NR == FNR { seen[$1] = 1; next } FNR > 1 && !($1 in seen) { print }' "$NEW" "$MF" >> "$NEW.kept"
  cat "$NEW" "$NEW.kept" | LC_ALL=C sort >> "$MTMP"
  rm -f "$NEW.kept"
else
  LC_ALL=C sort "$NEW" >> "$MTMP"
fi
mv -f "$MTMP" "$MF"
rm -f "$NEW"
echo "Files listed in the hash list (this run): $cnt"

# ---------- 4. safety check ----------
if [ -n "$(find "$DST" -type d \( -name 3_keep_local -o -name 4_SEALED_do_not_send \) -print 2>/dev/null)" ]; then
  echo "PROBLEM: a sealed or local folder is inside the repository folder."
  PROBLEMS=$((PROBLEMS + 1))
fi
if [ -n "$(find "$DST" -name '*SEALED*' -print 2>/dev/null)" ]; then
  echo "PROBLEM: something with SEALED in its name is inside the repository folder."
  PROBLEMS=$((PROBLEMS + 1))
fi

# ---------- 5. summary ----------
MISSING=""
for s in $STANDARD_LIST; do
  case "$FOUND_STEMS" in
    *" $s "*) ;;
    *) MISSING="$MISSING $s" ;;
  esac
done
echo
echo "Summary:"
echo "  M1 symbols collected: $n"
echo "  Files staged: $N_FILES, $(mb "$N_BYTES") MB in total, largest file $(mb "$BIGGEST") MB"
echo "  Symbols split into parts: $N_SPLIT"
echo "  Already up to date from an earlier run: $N_SKIPPED"
if [ -n "$MISSING" ]; then
  echo "  NOTE: these names of the standard short list have no M1 file:$MISSING"
  echo "  (fine only if you chose a different list; otherwise run the script in MetaTrader again)"
fi
echo
echo "Next, in GitHub Desktop:"
echo "  1. Open GitHub Desktop and select the repository robertino-mt5-data."
echo "  2. In the Summary box type a short text, for example: M1 short list."
echo "  3. Click the blue button 'Commit to main'."
echo "  4. Click 'Push origin' (top bar)."
echo "  5. Tell me in the chat: M1 pushed."
echo
if [ "$PROBLEMS" -gt 0 ]; then
  echo "PROBLEM: $PROBLEMS item(s) need attention (see the lines above)."
  finish 1
fi
echo "DONE: everything is staged. Nothing sealed was read or copied."
finish 0
