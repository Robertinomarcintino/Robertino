# Owner guide 1 — export the data from MetaTrader 5 on a Mac

**Goal:** about 30 minutes of your time in total. First a 5-minute quick test, then the long export
that runs alone for several hours (best overnight).

**Safety:** the export script only *reads*. It contains no order functions and cannot open, change
or close a trade. It does not write your account number, name or balance to any file.

**You need:** MetaTrader 5 on the Mac, logged in to the Pepperstone Razor account; about 30 GB of
free disk space; a GitHub login.

If your MetaTrader 5 actually runs somewhere else (a Windows VPS, Parallels), tell me before you
start: the script is the same, only the file-collecting step differs.

---

## Step 1 — GitHub Desktop (10 min, once)

This one app does two jobs: it brings my files to your Mac and sends your data back.

1. Download it from `https://desktop.github.com`, move it to Applications, open it.
2. Click **Sign in to GitHub.com** and log in with your GitHub account.
3. Menu **File → Clone Repository…** → pick **Robertinomarcintino/Robertino** → leave the local
   path as proposed (`Documents/GitHub/Robertino`) → **Clone**.
4. At the top, click **Current Branch** → choose **claude/gallant-thompson-np72e0**
   (it may be listed under "Other branches").
5. Again **File → Clone Repository…** → pick **Robertinomarcintino/robertino-mt5-data** →
   leave the path as proposed → **Clone**.

Later, when I say "I updated the script": select **Robertino** in GitHub Desktop and click
**Fetch origin**, then **Pull origin**.

## Step 2 — Let MetaTrader 5 give out its full history (2 min)

1. In MetaTrader 5: menu **Tools → Options → Charts** tab.
2. **Max bars in chart**: choose **Unlimited**. Click **OK**.
3. Quit MetaTrader 5 completely (Cmd+Q) and start it again. Check that it is connected.

## Step 3 — Put the export script into MetaTrader 5 (2 min)

1. In Finder open **Documents → GitHub → Robertino → mt5_bot → export → mac**.
2. Double-click **`1_install_script_into_mt5.command`**.
   If macOS refuses to open it: right-click the file → **Open** → **Open**.
3. A Terminal window says where it copied `Mt5BotExport.mq5`. Close the window.

## Step 4 — Compile the script (3 min)

1. In MetaTrader 5 open MetaEditor: menu **Tools → MetaQuotes Language Editor** (or the **IDE**
   button in the toolbar).
2. In MetaEditor's left panel (Navigator) open **Scripts** and double-click **Mt5BotExport.mq5**.
3. Click **Compile** in the toolbar.
4. Look at the bottom panel. It must end with **0 errors**.
   - **If it shows errors: stop here.** Select the lines in the bottom panel, copy them
     (right-click → Copy) and paste them to me in the chat. This script could not be compiled on my
     side, so a first-time error is possible and quick to fix.
5. Close MetaEditor.

## Step 5 — Quick test (5 min)

1. In MetaTrader 5 show the Navigator (menu **View → Navigator**). Right-click **Scripts** →
   **Refresh**.
2. Drag **Mt5BotExport** onto any open chart.
3. A settings window opens. **Mode** must say **QUICK_TEST**. Click **OK**.
4. Progress is shown in the top-left corner of that chart. Do not close the chart or change its
   symbol or timeframe while it runs.
5. After a few minutes an alert window says "QUICK TEST finished". Close it.

## Step 6 — Send the quick test (3 min)

1. In Finder, same folder as in step 3: double-click **`2_collect_for_upload.command`**.
   It finds the exported files and copies the ones meant for me into the data folder. Wait for
   the line **DONE**, press any key.
2. Open GitHub Desktop → at the top left choose **robertino-mt5-data**.
3. Bottom left: type `quick test` in the Summary box → click **Commit to main**.
4. At the top click **Push origin**.
5. Tell me in the chat: **"quick test pushed"**. (If you say nothing I still notice: I look at the
   data repository automatically every 6 hours. Telling me is just faster.)

**Then wait for my answer.** I check that the files are readable and complete before you spend
hours on the full export.

## Step 7 — Full export (start it, then leave the Mac on)

1. Keep the Mac awake: open the **Terminal** app, paste the line below, press Return, and leave
   that window open until the export is finished. Keep the Mac on its charger.

   ```bash
   caffeinate -dims
   ```

2. In MetaTrader 5 drag **Mt5BotExport** onto a chart again, set **Mode** to **FULL_EXPORT**,
   click **OK**.
3. Leave it. Expect about a day (roughly 17 hours for forex, metals, indices and crypto, then about 10 more for tick statistics and shares).
4. It is safe to interrupt. If the chart or MetaTrader gets closed, just start it again the same
   way: it continues where it stopped.
5. When the alert says "FULL EXPORT finished": repeat step 6 with the summary `full export`.
   This upload is large (hundreds of MB) and can take a while.

## What stays on your Mac

| Folder (inside MetaTrader's files) | What it is | Sent? |
|---|---|---|
| `1_send_now_small` | specifications, history inventory, spread statistics | yes, by the collect script |
| `2_send_bulk` | price bars H1 and D1 before 2025-12-01 | yes, by the collect script |
| `3_keep_local` | M15 and M5 bars (tens of GB) | no; I ask for specific ones later |
| `4_SEALED_do_not_send` | everything from 2025-12-01 onward, and today's prices | **never.** This is the sealed final-exam period. The collect script cannot copy it. |

---

## If something goes wrong

| What you see | What to do |
|---|---|
| The `.command` file will not open | Right-click → **Open** → **Open**. |
| "No MetaTrader 5 scripts folder found" | In MetaTrader 5: **File → Open Data Folder → MQL5 → Scripts**, and copy `Mt5BotExport.mq5` from `Documents/GitHub/Robertino/mt5_bot/export/` into it. Tell me, so I can fix the search. |
| Compile errors in step 4 | Copy the error lines to me. Do not continue. |
| Alert "Max bars in chart is too low" | Step 2 was not applied, or MetaTrader 5 was not restarted. |
| The script seems stuck on one symbol for more than 20 minutes | Remove it (right-click the chart → **Expert List** → remove, or close the chart) and start it again. It resumes. |
| "No export folder found" in step 6 | The script has not finished a stage yet, or MetaTrader runs in an unusual location. Tell me what the Terminal window says. |
| GitHub Desktop says a file is too large | Tell me which. Nothing is lost. |
