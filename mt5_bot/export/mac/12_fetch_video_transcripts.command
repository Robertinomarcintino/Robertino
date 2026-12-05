#!/bin/bash
# Fetches, for every YouTube link in the list below, the public text of the video: title, channel, date, length,
# description, the spoken words (YouTube's own English captions) and the small preview frames YouTube publishes.
# Writes them into your clone of the data repository robertino-mt5-data, folder "videos", ready to commit with
# GitHub Desktop. Nothing is uploaded by this file.
# It uses the free program yt-dlp (one file from its official GitHub page), saved in the folder ~/.mt5bot_tools.
# It does not use your browser, your YouTube login or any password. Double-click this file to run it.
# Other links: put a file video_links.txt (one link per line) next to this file; it is then used instead of the list.
cd "$(dirname "$0")" || exit 1

finish() {
  echo
  read -n 1 -s -r -p "Press any key to close" || true
  echo
  exit "$1"
}

echo "=== Fetch the text of the YouTube videos ==="
echo

LINKS="${MT5BOT_VIDEO_LINKS:-$(pwd)/video_links.txt}"
if [ ! -f "$LINKS" ]; then
  LINKS="$(mktemp)"
  cat > "$LINKS" <<'LIST'
https://www.youtube.com/watch?v=uJOXkz3qgw8
https://www.youtube.com/watch?v=3T0IUQRdNdo
https://www.youtube.com/watch?v=crjn6IanPcc
https://www.youtube.com/watch?v=RSwPo0iS-uo
https://www.youtube.com/watch?v=kJyooWDFXyk
https://www.youtube.com/watch?v=H_w4c63UF2c
https://www.youtube.com/watch?v=RxAi1LsRIfE
https://www.youtube.com/watch?v=ouP1g21Tz-Y
https://www.youtube.com/watch?v=6K2lZiXUEto
https://www.youtube.com/watch?v=jK1LxA9kJ_U
https://www.youtube.com/watch?v=Cj2-u2XplpA
https://www.youtube.com/watch?v=7gx3OPJYazQ
https://www.youtube.com/watch?v=tSTd_kvNFGw
https://www.youtube.com/watch?v=7BTHM000us4
https://www.youtube.com/watch?v=PpysVy2NNQ4
https://www.youtube.com/watch?v=n6iGHe39udE
https://www.youtube.com/watch?v=z97PnFIPoFg
https://www.youtube.com/watch?v=qgFzxaffb04
LIST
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
  echo "PROBLEM: the repository robertino-mt5-data is not cloned yet."
  finish 1
fi
echo "Repository folder found."

YTDLP="${MT5BOT_YTDLP:-}"
if [ -z "$YTDLP" ]; then
  TOOLS="$HOME/.mt5bot_tools"
  YTDLP="$TOOLS/yt-dlp_macos"
  mkdir -p "$TOOLS"
  echo "Getting the current yt-dlp (one file, from github.com/yt-dlp) ..."
  if curl -fsSL --max-time 180 -o "$YTDLP.new" "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos"; then
    mv -f "$YTDLP.new" "$YTDLP"
    chmod +x "$YTDLP"
  else
    rm -f "$YTDLP.new"
    if [ ! -x "$YTDLP" ]; then
      echo "PROBLEM: yt-dlp could not be downloaded. Check the internet connection and run this file again."
      finish 1
    fi
    echo "Could not refresh yt-dlp; using the copy from last time."
  fi
fi

OUT="$REPO/videos"
mkdir -p "$OUT"
LOGF="$OUT/fetch_log.txt"
: > "$LOGF"

# Turns YouTube's caption file (.vtt) into plain lines "[h:mm:ss] words", without the repeated rolling lines.
vtt_to_text() {
  awk '
    /-->/ { split($1, a, "."); t = a[1]; next }
    /^WEBVTT/ || /^Kind:/ || /^Language:/ || /^NOTE/ || /^[[:space:]]*$/ { next }
    {
      line = $0
      gsub(/<[^>]*>/, "", line)
      gsub(/&amp;/, "\\&", line); gsub(/&gt;/, ">", line); gsub(/&lt;/, "<", line); gsub(/&nbsp;/, " ", line)
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", line)
      if (line == "" || line == last) next
      last = line
      print "[" t "] " line
    }
  ' "$1"
}

ok=0; bad=0; n=0; fetched=0; slow=0
while IFS= read -r raw || [ -n "$raw" ]; do
  url="$(printf '%s' "$raw" | tr -d '\r' | sed -e 's/#.*$//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  [ -n "$url" ] || continue
  id="$(printf '%s' "$url" | sed -n -e 's/.*[?&]v=\([A-Za-z0-9_-]\{11\}\).*/\1/p' -e 's#.*youtu\.be/\([A-Za-z0-9_-]\{11\}\).*#\1#p' | head -1)"
  if [ -z "$id" ]; then
    echo "SKIPPED (not a YouTube video link): $url"
    echo "SKIPPED not a video link: $url" >> "$LOGF"
    continue
  fi
  n=$((n + 1))
  D="$OUT/$id"
  if [ -s "$D/transcript.txt" ] && [ -s "$D/info.txt" ]; then
    echo "$n. $id  already there"
    ok=$((ok + 1))
    continue
  fi
  if [ "$slow" -eq 1 ]; then
    echo "$n. $id  left for the next run"
    echo "LEFT $id: YouTube asked to slow down" >> "$LOGF"
    bad=$((bad + 1))
    continue
  fi
  [ "$fetched" -gt 0 ] && sleep "${MT5BOT_PAUSE:-25}"
  fetched=$((fetched + 1))
  mkdir -p "$D"
  TMPD="$(mktemp -d)"
  echo "$n. $id  fetching ..."
  # One caption track per request, with pauses. First "en-orig" (the captions as YouTube made them from the
  # sound): YouTube serves that track freely. Plain "en" on such a video goes through YouTube's translation
  # service, which answers "429 Too Many Requests" after very few requests; it is asked only if "en-orig" gave
  # nothing (a video with captions typed by its author has them under "en").
  for lang in en-orig en; do
    "$YTDLP" --no-playlist --skip-download --no-simulate --no-warnings --ignore-config \
      --sleep-requests 1 --sleep-subtitles 5 \
      --write-subs --write-auto-subs --sub-langs "$lang" --sub-format vtt \
      --print-to-file "%(title)s" "$TMPD/title.txt" \
      --print-to-file "%(channel)s" "$TMPD/channel.txt" \
      --print-to-file "%(upload_date)s" "$TMPD/date.txt" \
      --print-to-file "%(duration_string)s" "$TMPD/length.txt" \
      --print-to-file "%(description)s" "$TMPD/description.txt" \
      -o "$TMPD/v.%(ext)s" "https://www.youtube.com/watch?v=$id" > "$TMPD/out.txt" 2>&1
    rc=$?
    VTT="$(ls "$TMPD"/v.*.vtt 2>/dev/null | head -1)"
    if [ -n "$VTT" ] && [ -s "$VTT" ]; then break; fi
    if grep -q "429" "$TMPD/out.txt"; then break; fi
    sleep 5
  done
  if [ -s "$TMPD/title.txt" ] && [ ! -s "$D/info.txt" ]; then
    {
      echo "link: https://www.youtube.com/watch?v=$id"
      echo "title: $(head -1 "$TMPD/title.txt")"
      echo "channel: $(head -1 "$TMPD/channel.txt" 2>/dev/null)"
      echo "date: $(head -1 "$TMPD/date.txt" 2>/dev/null)"
      echo "length: $(head -1 "$TMPD/length.txt" 2>/dev/null)"
      echo
      echo "description:"
      cat "$TMPD/description.txt" 2>/dev/null
    } > "$D/info.txt"
  fi
  if [ -n "$VTT" ] && [ -s "$VTT" ]; then
    vtt_to_text "$VTT" > "$D/transcript.txt"
  fi
  if [ -s "$D/transcript.txt" ] && [ -s "$D/info.txt" ]; then
    # The small preview frames (one picture every few seconds); only if YouTube offers them. Not needed for success.
    if [ ! -s "$D/frames.mhtml" ]; then
      sleep 3
      "$YTDLP" --no-playlist --no-warnings --ignore-config -f sb0 -o "$TMPD/frames.%(ext)s" \
        "https://www.youtube.com/watch?v=$id" >> "$TMPD/frames_out.txt" 2>&1
      [ -s "$TMPD/frames.mhtml" ] && cp "$TMPD/frames.mhtml" "$D/frames.mhtml"
    fi
    echo "   OK ($(wc -l < "$D/transcript.txt" | tr -d ' ') lines of speech$([ -s "$D/frames.mhtml" ] && echo ', frames'))"
    echo "OK $id" >> "$LOGF"
    ok=$((ok + 1))
  else
    why="$(grep -i -E 'ERROR|WARNING' "$TMPD/out.txt" | tail -1 | sed -e "s#$HOME#~#g" | cut -c1-300)"
    [ -n "$why" ] || why="no English captions were offered (exit code $rc)"
    echo "   NOT FETCHED: $why"
    echo "FAILED $id: $why" >> "$LOGF"
    [ -s "$D/info.txt" ] || rmdir "$D" 2>/dev/null
    bad=$((bad + 1))
    if grep -q "429" "$TMPD/out.txt"; then
      slow=1
      echo "   YouTube asks to slow down. The remaining videos are left for the next run."
    fi
  fi
  rm -rf "$TMPD"
done < "$LINKS"

echo
echo "Videos with text: $ok.  Not fetched: $bad."
if [ "$ok" -eq 0 ] && [ "$slow" -eq 1 ]; then
  echo "PROBLEM: YouTube asked to slow down before any video was fetched. Run this file again in a few hours."
  finish 1
fi
if [ "$ok" -eq 0 ]; then
  echo "PROBLEM: no video could be fetched. Send a screenshot of this window."
  finish 1
fi
echo "Next: open GitHub Desktop, choose robertino-mt5-data, write a summary, click Commit, then Push."
if [ "$slow" -eq 1 ]; then
  echo "DONE WITH GAPS: YouTube asked to slow down. Run this file again in a few hours; it only fetches what is missing."
elif [ "$bad" -gt 0 ]; then
  echo "DONE WITH GAPS: $bad video(s) could not be fetched; the rest is ready."
else
  echo "ALL DONE"
fi
finish 0
