extdata - outside (non-bar) data, strictly point-in-time
=========================================================
Code lives here. Downloaded data lives ONLY in /home/user/ext_cache (outside every repository; the code refuses a
cache directory inside a git working tree). Nothing downloaded is ever executed; files are parsed as CSV / fixed text.

1. Use
------
  cd /home/user/Robertino/mt5_bot
  python3 -m extdata.fetch                    # re-runnable; downloads only what is missing (stored file == manifest sha);
                                              # --force re-downloads all; --only FRED | CFTC | <series names>; --cache DIR
                                              # (rewrites extdata/coverage.tsv only for the default cache; --no-coverage)
  python3 -m extdata.coverage                 # rebuilds extdata/coverage.tsv (metadata only) from the cache
  python3 -m extdata                          # prints ext_data_hash (verifies the stored files)
  python3 -c "import extdata; print(extdata.ext_data_hash())"
  HOME=/home/user python3 -m pytest -q -p no:cacheprovider extdata/tests

  from extdata import load_series, asof, ext_data_hash, usd_overnight_rate, overnight_rate
  s = load_series("VIXCLS", period="discovery", track="long")       # s.dates, s.values, s.available_from
  v = asof("cftc.fin.13874A.lev_long", bar_times_server_epoch)      # last value with available_from <= t
  usd_overnight_rate(datetime.date(2017, 6, 1))                      # percent p.a.

Series names: FRED ids (VIXCLS ...); CFTC "cftc.<disagg|fin>.<contract market code>.<field>", e.g.
cftc.disagg.088691.mm_long (gold, managed money long), cftc.fin.13874A.lev_short. list_series() lists files.

2. Server time (verified)
-------------------------
research/common/dataloader.py: bar times are "raw server-time epoch = epoch of the naive datetime as UTC".
Documented in: research/p3_windows/windows.py (module doc), research/p3_sessions/findings.md (SS-1 and "Rollover: 18:00 New York
= 01:00 server time ... all year"), research/tests/test_p3_sessions.py line ~551 ("Server = NY + 7 h all year").
research/p3_windows/windows.py: server = UTC+3 in US summer time, UTC+2 otherwise, switching at the same instant as
the US (02:00 New York = 09:00 server). The measured server_time.tsv of the export (mt5bot_export/small, written
2026-12-03, US winter) says server_minus_gmt_seconds = 7200. Hence server wall clock = New York wall clock + 7 h all
year. Consequences used here: 00:00 server = 17:00 New York of the previous day; "15:30 New York" = 22:30 server;
a server epoch for a calendar date is plain calendar.timegm (no DST arithmetic). Tested for every day 2006-2025
against the tz database and windows.server_offset_hours.

3. available_from rules (conservative; all values are epoch seconds on the server axis)
-----------------------------------------------------------------------------------------
Business days: Monday-Friday except US federal holidays (own calendar in timeaxis.py, observed dates; one-off closures
by executive order are not in it). The same US calendar is used for ECB / UK series (a superset of their closures).
  VIXCLS VXVCLS VXNCLS GVZCLS OVXCLS   00:00 server of the next calendar day after the observation date.
  DFII10 DGS10 DGS2 DGS3MO T10YIE DFF EFFR SOFR BAMLH0A0HYM2 ECBDFR ECBESTRVOLWGTTRMDMNRT IUDSOIA
                                       00:00 server two business days after the observation date (a weekend/holiday
                                       observation date counts as day 0).
  DTWEXBGS                             H.10 is released weekly (Mondays; FRED page shows weekly "Next Release Date"):
                                       release = first Monday after the observation week (next business day if holiday),
                                       usable 00:00 server two business days after that release.
  IRSTCI01xx (OECD monthly, dated 1st) 00:00 server on the 1st of the third month after the reference month. ASSUMED,
                                       not verifiable on the two hosts.
  CFTC COT (futures only)              report date = Tuesday (Monday after a Monday holiday-shifted week), release Friday
                                       15:30 New York = 22:30 server; usable from 00:00 server of the following Monday.
                                       If the Friday is closed (US federal holiday or listed closure) the release is the next
                                       open day (basis 'holiday'). If any other closed weekday lies between the report date and
                                       the Friday, the release is the next open day after the Friday (basis 'holiday_week';
                                       CFTC page, note of Dec 2008: "Federal holidays delay the release by one day", Thursday
                                       holidays moved the releases to Monday 29 Dec / 5 Jan 2009). Conservative: Thanksgiving
                                       weeks etc. are treated the same; exception from the page (21 Dec 2018): a Tuesday holiday
                                       after a Monday report date keeps the Friday release. Closed-day list for this rule only:
                                       rules.CFTC_EXTRA_CLOSURES (some entries from memory, marked there). A release on a Friday
                                       is usable from 00:00 server of the following Monday; any other release day from the next
                                       calendar day. Documented delays are overrides in rules.RELEASE_OVERRIDES (CFTC "Historical
                                       Special Announcements" page, actual publication dates: ION incident Feb-Mar 2023,
                                       Oct-Nov 2025 lapse, holiday shifts 2014/2015/2020/2021/2025).
                                       Reports whose release date could not be established -> available_from = "unknown",
                                       stored as the text "unknown", never served by the loader (rules.UNKNOWN_RELEASE_RANGES):
                                       report dates 2013-10-01..2013-10-29 (Oct 2013 shutdown; range widened as margin) and
                                       2018-12-24..2019-03-05 (22 Dec 2018 shutdown; the CFTC press release 7864-19 gives only
                                       EXPECTED catch-up dates, not actual ones). 16 report dates x 16 markets.
extdata.unknown_release_report() lists them.

4. Sealed cut and periods
-------------------------
Rows dated 2025-12-01 or later (report date or as-of date for CFTC) are dropped INSIDE the parsers
(parsing.parse_fred_csv / parse_cftc_text) before anything is written or printed; FRED is also asked with coed=2025-11-30.
The stored-file writer and the loader each refuse a sealed row. Raw downloads are never stored (they contain sealed rows);
the manifest keeps raw_sha256 of the download for provenance only (not in the data hash).
Loader periods use research.common.dataloader: discovery (track long: before 2019-01-01 server time; recent: before
2022-01-01); confirmation / validation need the gate.py marker files and are refused otherwise; development, structure
and unknown names are refused. A row is served only if its observation date AND its available_from are before the
period's upper bound (so a value observed on 2018-12-31 with available_from 2019-01-01 is not in discovery). The lower
bound is not applied (earlier rows are past information). asof() refuses bar times at or after the upper bound.
Missing source values ("." in FRED, blank in CFTC) are stored as empty and loaded as NaN; asof() carries the last
non-missing available value FORWARD in time only; NaN before the first available value.

5. Files in /home/user/ext_cache
--------------------------------
fred/<ID>.tsv  date, value, available_from       cftc/<disagg|fin>_<code>.tsv  date, available_from, release_date,
release_basis (nominal|holiday|override|unknown), then fields.   manifest.tsv (series, file, source_url, download_time_utc,
rows_kept, first_date, last_date, sha256, raw_sha256, raw_bytes).   ext_data_hash() = SHA-256 over the sorted lines
"series<TAB>file sha256" of the manifest (re-hashes the stored files first; mismatch raises).   fred_meta.tsv (title,
frequency, units, source, release; metadata only), cftc/codes_*.tsv (contract market codes and names seen),
provenance.tsv, fetch_log.tsv (last run).

6. CFTC contract market codes used (matched by code, not name)
--------------------------------------------------------------
Disaggregated, futures only (fut_disagg_txt_hist_2006_2016.zip + fut_disagg_txt_2017..2025.zip):
  088691 gold COMEX, 084691 silver COMEX, 067651 WTI (NYMEX light sweet), 067411 WTI (ICE Europe), 06765T Brent last day
  (NYMEX), 06765J Brent financial (NYMEX, ends 2013-05), 023651 natural gas NYMEX, 073732 cocoa, 083731 coffee C,
  080732 sugar no. 11, 033661 cotton no. 2 (ICE US).  Fields: oi, prod_*, swap_*, mm_* (managed money), other_*,
  totrept_*, nonrept_* (long/short/spread where the report has them).
Traders in Financial Futures, futures only (fin_fut_txt_2006_2016.zip + fut_fin_txt_2017..2025.zip):
  13874A E-mini S&P 500, 209742 E-mini Nasdaq-100, 124603 Dow Jones x $5, 099741 euro FX, 096742 British pound,
  097741 Japanese yen.  Fields: oi, dealer_*, assetmgr_*, lev_* (leveraged funds), other_*, totrept_*, nonrept_*.
The "consolidated" codes (13874+, 20974+, 12460+) and full-size contracts are not fetched. Files for 2026 hold only sealed
rows and are not downloaded.

7. Financing rates (rates.py), percent p.a., retrospective cost parameter (no available_from lag, no period lock)
------------------------------------------------------------------------------------------------------------------
USD SOFR (from 2018-04-03) > EFFR (from 2000-07-03) > DFF.  EUR ECBESTRVOLWGTTRMDMNRT (from 2019-10-01) > IRSTCI01EZM156N
(OECD euro-area call money, monthly, market rate) > ECBDFR (policy deposit rate, last resort).  GBP IUDSOIA (SONIA).  JPY IRSTCI01JPM156N, AUD IRSTCI01AUM156N, CHF IRSTCI01CHM156N (OECD call money,
MONTHLY, the month's value applies to every day of the month).  Day count (market convention, not in the data): USD, EUR, JPY,
CHF ACT/360; GBP, AUD ACT/365; accrual = rate/100 * calendar days / basis.  Value = latest non-missing observation dated on/before
the date; NaN if older than 10 days (daily) / 62 days (monthly); dates >= 2025-12-01 refused.

8. Known limits (also in the report to the lead)
------------------------------------------------
Revision status of FRED series is unknown (FRED page: "All data are subject to revision"; ALFRED vintages are on another
host; the vintage parameter of fredgraph.csv is ignored). CFTC history files hold the final (possibly corrected) reports.
BAMLH0A0HYM2 starts 2023-12-05 on FRED (licence) - useless for discovery. No option gamma-exposure history exists on
these hosts. Early-year (2006-2012) holiday delays not listed on the CFTC page cannot be seen and are not modelled.

9. Re-running, rules versions
-----------------------------
The stored files hold available_from computed by rules.py at write time. fetch_all() ends with rederive.rederive(), which
rewrites available_from / release columns that disagree with the current rules (values untouched, manifest hashes updated,
rederive_log.tsv in the cache); rederive.check(cache) lists disagreeing files. A rule change therefore changes ext_data_hash.
The cache is rebuildable in a new session: python3 -m extdata.fetch (empty cache = full download; sealed rows are dropped in
the parsers and FRED is asked with coed=2025-11-30). Tests never write extdata/coverage.tsv (tests/conftest.py guard).
