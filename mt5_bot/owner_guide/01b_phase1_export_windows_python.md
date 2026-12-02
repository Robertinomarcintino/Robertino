# Owner guide 1b — Windows + Python variant (NOT USED: the owner works on a Mac; see guide 1)

**Goal:** one sitting of about 20 minutes of your time, then the PC works alone (several hours,
best left overnight). At the end you send back one small zip file.

**Safety:** the scripts only *read* from the terminal. They contain no order functions and cannot
open, change or close a trade. They do not write your account number, name or balance to any file.

**You need:** the Windows PC with MetaTrader 5 logged in to the Pepperstone Razor account, a stable
internet connection, about 30 GB of free space on drive C:.

---

## Step 1 — Get the project files (2 min)

1. Open this link in your browser (you must be logged in to GitHub):
   `https://github.com/Robertinomarcintino/Robertino/archive/refs/heads/claude/gallant-thompson-np72e0.zip`
2. Open the downloaded zip, and drag the folder inside it to `C:\`.
3. Rename that folder to `C:\mt5_bot_repo`.
   You should now have `C:\mt5_bot_repo\mt5_bot\export\run_export.bat`.

## Step 2 — Let MetaTrader 5 give out its full history (2 min)

1. In MetaTrader 5: menu **Tools → Options → Charts** tab.
2. **Max bars in chart**: choose **Unlimited**. Click **OK**.
3. Close MetaTrader 5 completely and start it again. Check bottom right that it is connected
   (not "No connection").

Without this the terminal hands out only the latest 100,000 bars and the script will stop and tell
you so.

## Step 3 — Install Python (5 min, once)

1. Go to `https://www.python.org/downloads/windows/` and download the **Windows installer (64-bit)**
   of Python **3.12**.
2. Run it. On the first screen **tick "Add python.exe to PATH"**, then click **Install Now**.
3. When it says "Setup was successful", close it.

## Step 4 — Run the trading-hours script inside MetaTrader 5 (3 min)

This collects the trading hours of every symbol, which Python cannot read.

1. In MetaTrader 5: menu **File → Open Data Folder**. A Windows folder opens.
2. Go into `MQL5` → `Scripts`.
3. Copy the file `C:\mt5_bot_repo\mt5_bot\export\ExportSessions.mq5` into that `Scripts` folder.
4. Back in MetaTrader 5, press **F4**. MetaEditor opens.
5. In MetaEditor, left panel (Navigator): open `Scripts`, double-click `ExportSessions.mq5`.
6. Press **F7** (Compile). At the bottom it must say **0 errors**.
   If it shows errors: copy the error lines, send them to me, and continue with step 5 anyway.
7. Close MetaEditor. In MetaTrader 5, left panel **Navigator → Scripts**, right-click **Scripts →
   Refresh**, then double-click **ExportSessions**. Any chart may be open; it does not matter which.
8. After a few seconds (up to a minute) an alert window says how many symbols were written. Close it.

## Step 5 — Quick test (5 min)

1. Keep MetaTrader 5 open and connected.
2. Open `C:\mt5_bot_repo\mt5_bot\export\` and double-click **`run_quick_test.bat`**.
   If Windows shows "Windows protected your PC", click **More info → Run anyway**.
3. A black window installs what is needed and tests a handful of symbols. It takes a few minutes.
4. When it ends with **DONE.** it names a zip file in `C:\mt5_bot_data_quicktest\1_send_now_small\`.
   **Send me that zip in the chat.** If it did not end with DONE, also copy me the last 20 lines.
5. You do not have to wait for my answer: if it ended with DONE, go straight on to step 6.

## Step 6 — Full export (start it, then leave the PC on)

1. Windows: **Settings → System → Power**: set the PC to **never sleep** while plugged in.
2. Keep MetaTrader 5 open and connected. Do not log in to another account while it runs.
3. Double-click **`run_export.bat`**.
4. Leave it. It prints one line per symbol. Expect several hours; with all share CFDs it may run
   through the night.
5. It is safe to stop it (close the window or Ctrl+C) and start it again: it continues where it
   stopped. If it stops by itself with an error, just start it again once; if it stops a second
   time at the same place, send me the last 20 lines.

## Step 7 — Send back

When the window says it is finished, in `C:\mt5_bot_data\` you will find:

| Folder | What it is | What to do |
|---|---|---|
| `1_send_now_small\` | specifications, history inventory, spread statistics — one zip `mt5_small_<date>.zip`, a few MB | **attach the zip in the chat now** |
| `2_send_bulk\` | price bars M15 to D1 (hundreds of MB) | keep; I will tell you how to upload once we agree the channel |
| `3_keep_local\` | M1 and M5 bars (several GB) | keep on the PC; I ask for specific symbols later |
| `4_SEALED_do_not_send\` | everything from 2025-12-01 onward, and today's prices | **never send.** This is the sealed final-exam period. It stays on your PC so that I cannot see it. |

You can also send the small zip while the export is still running: it is refreshed after every stage.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| "Python was not found" | Step 3 was skipped or "Add python.exe to PATH" was not ticked. Run the installer again, choose **Modify**, tick it. |
| "Could not connect to MetaTrader 5" | Start MetaTrader 5, log in, wait until it is connected, run the .bat again. If you have several MetaTrader installations, tell me; the script can be pointed at one. |
| "Max bars in chart is too low" | Step 2 was not applied, or the terminal was not restarted. |
| pip / installation errors | Send me the lines. Usually the Python version; 3.12 64-bit is the one to use. |
| It seems stuck on one symbol for more than 15 minutes | Close the window and start `run_export.bat` again. It resumes. |
| Disk full | Free space, start again. It resumes. |
