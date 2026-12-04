//+------------------------------------------------------------------+
//| Mt5BotCloseVolume.mq5                                            |
//| Expert Advisor: big volume spike about two hours before the      |
//| session close -> trade in the spike direction at the close,      |
//| exit before the next session's close.                            |
//|                                                                  |
//| SAFETY (not overridable): OnInit fails unless the program runs  |
//| in the Strategy Tester or on a DEMO / CONTEST account. The only  |
//| function that calls the order function (EASend) checks the same |
//| again. It never trades a real account.                           |
//|                                                                  |
//| All bar logic uses PERIOD_M1 whatever the chart period is.       |
//| Volume = tick volume. Times are server times (raw epoch seconds).|
//|                                                                  |
//| Version 1.3.0 adds OPTIONS (all off by default) and two guards:  |
//|  stop in fractions of the day's range without buffer, minimum    |
//|  stop distance in spreads, break-even stop, target in fractions  |
//|  of the day's range, a limit on the risk of the smallest volume, |
//|  and a file positions.tsv (one row per closed position).         |
//|  With the default inputs (and InpMaxRiskOverrun = 0) the         |
//|  decisions are those of 1.2.0.                                   |
//|                                                                  |
//| Rule of version 1.2.0 (the defaults; README.md has the full text)|
//|  1. The close of the session is known in advance (InpCloseSource)|
//|  2. Spike bar P = the completed M1 bar with the highest tick     |
//|     volume among the bars that open from close - 150 minutes to  |
//|     close - 20 minutes (the earliest if tied). Found from the    |
//|     volume, not from a clock time.                               |
//|  3. Direction = close of bar P+1 minus open of bar P-1 (cluster).|
//|  4. Entry: market order at the first tick at or after close - 2  |
//|     minutes, once per session, in the spike direction.           |
//|  5. Stop: behind the last swing high (short) / low (long) of the |
//|     session that lies beyond the entry price, plus a buffer.     |
//|  6. Exit: 5 minutes before the next session's close (or by stop).|
//| The options of 1.1.0 (other spike, direction, entry, stop rules) |
//| are still there as named choices.                                |
//|                                                                  |
//| Output (Common\Files, tab separated, UTF-8, LF):                 |
//|   mt5bot_closevol\<symbol>\sessions.tsv, deals.tsv, positions.tsv,|
//|   run_info.tsv                                                   |
//| No files are written in optimisation passes.                     |
//+------------------------------------------------------------------+
#property copyright   "mt5bot"
#property version     "1.30"
#property description "Close-volume spike EA. Strategy Tester or demo account only. Never trades a real account."

#define SCRIPT_VERSION  "Mt5BotCloseVolume 1.3.0"
#define OUT_DIR         "mt5bot_closevol"
#define RC_DONE         10009
#define RC_DONE_PARTIAL 10010

#define SESSIONS_HEADER "first_bar_time\tlast_bar_time\tclose_time\tclose_source\twindow_start_time\tn_window_bars\tbaseline_median\tn_spikes\tmax_rel_volume\tspike_net_signed_volume\tbiggest_spike_sign\twindow_move_points\tspike_rule\tspike_bar_time\tspike_volume\tspike_reference\tdirection\tentry_timing\taction\td1_atr\tstop_rule\tstop_distance_points\tsizing_distance_points\tspread_points_at_entry\tlots\tplanned_risk_money\tentry_time\tentry_price\tstop_price\tposition_ticket\tskip_reason\tspike_ratio\tcluster_move_points\tdirection_rule\tswing_bar_time\tswing_price\tsession_high\tsession_low\tclose_symbol_time\tclose_learned_time\tclose_check\tstop_in_spreads\tmin_stop_action\ttarget_price\tbreakeven_rule\n"
#define POSITIONS_HEADER "position_ticket\tentry_time\texit_time\tside\tvolume\tentry_price\tstop_at_entry\tstop_at_exit\texit_price\texit_kind\tbreakeven_time\tmax_favourable_points\tmax_adverse_points\tnet_money\n"
#define DEALS_HEADER    "ticket\torder\tposition_id\ttime\ttime_msc\tsymbol\ttype\tentry\tvolume\tprice\tcommission\tfee\tswap\tprofit\tmagic\treason\tcomment\n"

enum ENUM_DIR_RULE
  {
   DIR_SPIKE_NET     = 0,   // sign of sum(volume * sign(close-open)) over spike bars
   DIR_BIGGEST_SPIKE = 1,   // sign(close-open) of the highest-volume spike bar
   DIR_WINDOW_MOVE   = 2,   // sign(close of last window bar - open of first window bar)
   DIR_SPIKE_CLUSTER = 3,   // close of bar P+InpClusterMinutes minus open of bar P-InpClusterMinutes (P = spike bar)
   DIR_SPIKE_CANDLE  = 4,   // close minus open of the spike bar P
   DIR_SPIKE_HELD    = 5    // close of the bar that opens 3 minutes before the close minus open of bar P-InpClusterMinutes
  };

enum ENUM_SPIKE_RULE
  {
   SPIKE_MULT_OF_NORMAL      = 0,   // volume >= InpSpikeMult x median volume before the window
   SPIKE_HIGHEST_OF_LOOKBACK = 1,   // volume higher than each of the previous InpSpikeLookbackBars bars
   SPIKE_HIGHEST_OF_SESSION  = 2,   // volume higher than every earlier bar of the session
   SPIKE_PEAK_BEFORE_CLOSE   = 3    // highest volume among the bars from close-InpSpikeSearchFromMin to close-InpSpikeSearchToMin
  };

enum ENUM_ENTRY_TIMING
  {
   ENTRY_AFTER_FIRST_SPIKE = 0,   // first tick after the first spike candle has completed
   ENTRY_AT_WINDOW_END     = 1,   // first tick at or after close - InpLastEntryMinutes
   ENTRY_NEXT_OPEN         = 2,   // behaviour of 1.0.0: next session, after the close
   ENTRY_AT_SESSION_END    = 3    // first tick at or after close - InpLastEntryMinutes, once per session
  };

enum ENUM_STOP_RULE
  {
   STOP_BEHIND_SPIKE_CANDLE = 0,   // beyond the deciding spike candle
   STOP_BEHIND_WINDOW       = 1,   // beyond all bars of the window so far
   STOP_BEHIND_SESSION      = 2,   // beyond all bars of the session so far
   STOP_ATR                 = 3,   // InpStopAtrMult x daily ATR from the entry price
   STOP_POINTS              = 4,   // InpStopPoints from the entry price
   STOP_BEHIND_LAST_SWING   = 5    // beyond the last swing high / low of the session that lies beyond the entry price
  };

enum ENUM_TIGHT_ACTION
  {
   TIGHT_SKIP  = 0,   // stop closer than InpMinStopSpreads spreads: no trade
   TIGHT_WIDEN = 1    // stop closer than InpMinStopSpreads spreads: move the stop out to exactly that many spreads
  };

enum ENUM_EXIT_RULE
  {
   EXIT_AFTER_NEXT_OPEN    = 0,   // InpExitMinutesAfterOpen minutes after the next session's first bar
   EXIT_BEFORE_NEXT_CLOSE  = 1,   // InpExitMinutesBeforeClose minutes before the next session's close
   EXIT_FIXED_TIME         = 2    // InpExitTimeHHMM on the day of the next session
  };

enum ENUM_CLOSE_SOURCE
  {
   CLOSE_FROM_SYMBOL_SESSIONS = 0,   // trade sessions of the symbol (SymbolInfoSessionTrade)
   CLOSE_LEARNED              = 1,   // last M1 bar of the previous session + 1 minute
   CLOSE_FIXED_HHMM           = 2    // InpCloseTimeHHMM
  };

//--- inputs: the first input of each group is the main choice of that group ---
input group "Spike: which minute is the big spike"
input ENUM_SPIKE_RULE   InpSpikeRule              = SPIKE_PEAK_BEFORE_CLOSE;   // CHOICE: what the spike is
input int            InpSpikeSearchFromMin     = 150;     // Search for the spike from this many minutes before the close
input int            InpSpikeSearchToMin       = 20;      // ... up to this many minutes before the close
input double         InpSpikeMinRatio          = 0.0;     // 0 = off; else spike volume / normal volume must be at least this
input int            InpSpikeLookbackBars      = 60;      // Normal volume = median of this many minutes before the spike
input double         InpSpikeMult              = 3.0;     // Old rule SPIKE_MULT_OF_NORMAL: spike = volume >= this x median
input int            InpBaselineBars           = 240;     // Old rule SPIKE_MULT_OF_NORMAL: minutes for the median
input bool           InpBaselineSameSession    = true;    // Old rule SPIKE_MULT_OF_NORMAL: same session only
input double         InpMinBodyFraction        = 0.0;     // Old rules: candle body at least this fraction of its range
input int            InpWindowMinutes          = 15;      // Old entry timings: minutes watched before the close
input int            InpMinSpikes              = 1;       // Old entry timings: minimum number of spikes
input group "Direction: which side the big players took"
input ENUM_DIR_RULE  InpDirectionRule          = DIR_SPIKE_CLUSTER; // CHOICE: how the direction is read
input int            InpClusterMinutes         = 1;       // Cluster: minutes before and after the spike minute
input bool           InpFollow                 = true;    // true: trade with the spike, false: against it
input bool           InpAllowLong              = true;    // Allow buy trades
input bool           InpAllowShort             = true;    // Allow sell trades
input group "Entry: when the trade is opened"
input ENUM_ENTRY_TIMING InpEntryTiming            = ENTRY_AT_SESSION_END;      // CHOICE: when to enter
input int            InpLastEntryMinutes       = 2;       // Enter this many minutes before the session close
input bool           InpTradeOnFridays         = true;    // false: no entry at the last close before a weekend
input int            InpMaxSpreadPoints        = 0;       // 0 = no check; else wait while the spread (points) is above this
input int            InpConfirmMinutes         = 0;       // Old ENTRY_NEXT_OPEN: 0 = at once; k = wait k minutes
input int            InpEntryDelayMinutes      = 0;       // Old ENTRY_NEXT_OPEN: wait this many minutes after the open
input int            InpEntryWaitMinutes       = 30;      // Old ENTRY_NEXT_OPEN: give up after this many minutes
input group "Stop: where the stop loss goes"
input ENUM_STOP_RULE    InpStopRule               = STOP_BEHIND_LAST_SWING;    // CHOICE: where the stop goes
input int            InpSwingBars              = 5;       // Swing = candle higher (lower) than this many candles on each side
input double         InpStopBufferAtrFrac      = 0.05;    // Buffer behind the level, as a fraction of a normal day's range
input int            InpStopBufferPoints       = 0;       // Extra buffer in points
input int            InpAtrDays                = 14;      // Normal day's range = average of this many days
input double         InpStopAtrMult            = 0.5;     // STOP_ATR: stop distance = this x normal day's range
input bool           InpAtrStopUsesBuffer      = true;    // STOP_ATR: true = add the buffers (as 1.2.0), false = exactly the distance above
input int            InpStopPoints             = 0;       // STOP_POINTS: stop distance in points
input double         InpTakeProfitR            = 0.0;     // 0 = no target; else target = this x stop distance
input double         InpTakeProfitAtrFrac      = 0.0;     // 0 = off; else target = this x normal day's range (the nearer target is used)
input double         InpMinStopSpreads         = 0.0;     // 0 = off; else the stop must be at least this many spreads from the entry
input ENUM_TIGHT_ACTION InpTightStopAction     = TIGHT_SKIP; // When the stop is closer than that: skip the trade or widen the stop
input group "Break-even: move the stop to the entry price"
input double         InpBreakEvenAtrFrac       = 0.0;     // 0 = off; move when a minute closes this x normal day's range in profit
input double         InpBreakEvenR             = 0.0;     // 0 = off; move when a minute closes this x the stop distance in profit
input int            InpBreakEvenLockPoints    = 0;       // The new stop is the entry price plus this many points of profit
input group "Exit next day"
input ENUM_EXIT_RULE    InpExitRule               = EXIT_BEFORE_NEXT_CLOSE;    // CHOICE: when to exit next day
input int            InpExitMinutesBeforeClose = 5;       // EXIT_BEFORE_NEXT_CLOSE: minutes before the next close
input int            InpExitMinutesAfterOpen   = 60;      // EXIT_AFTER_NEXT_OPEN: minutes after the next open
input string         InpExitTimeHHMM           = "";      // EXIT_FIXED_TIME: server time HH:MM
input int            InpMaxHoldSessions        = 2;       // Last safety: close at the start of this later session
input group "Size: how big the trade is"
input double         InpRiskPercent            = 0.5;     // Risk in percent of the balance at the stop
input double         InpFixedLots              = 0.0;     // Above 0: fixed volume instead of risk percent
input double         InpMinRiskDistanceAtrFrac = 0.10;    // Size only: stop counted as at least this x normal day's range
input double         InpMaxLots                = 0.0;     // 0 = symbol maximum; else cap on the volume
input double         InpMaxRiskOverrun         = 2.0;     // 0 = off; no trade if the smallest volume risks more than this x the target risk
input group "Session times: when the session closes"
input ENUM_CLOSE_SOURCE InpCloseSource            = CLOSE_FROM_SYMBOL_SESSIONS; // How the session close is found
input string         InpCloseTimeHHMM          = "";      // CLOSE_FIXED_HHMM only: server time HH:MM
input int            InpBreakMinutes           = 45;      // A pause this long (minutes) separates two sessions
input group "Other"
input ulong          InpMagic                  = 20261204; // Magic number of this EA's trades
input int            InpDeviation              = 20;      // Max deviation in points (market execution ignores it)

//--- global state --------------------------------------------------
string    g_dir = "";
bool      g_files_on = false;
int       g_sess_h = INVALID_HANDLE;
int       g_pos_h = INVALID_HANDLE;
uchar     g_ubuf[];
int       g_exit_override = -1;          // ENTRY_NEXT_OPEN: seconds since midnight, -1 = automatic
int       g_exit_fixed_tod = -1;         // EXIT_FIXED_TIME: seconds since midnight
int       g_close_fixed_tod = -1;        // CLOSE_FIXED_HHMM: seconds since midnight
int       g_learned_tod = -1;            // CLOSE_LEARNED: seconds since midnight, -1 = not known yet
datetime  g_last_m1 = 0;

//--- closes of the current day (and the next day, for windows that start before midnight)
datetime  g_cl[];
datetime  g_cs[];
int       g_ncl = 0;
datetime  g_clday = 0;
bool      g_cl_logged = false;
datetime  g_done_close = 0;              // the last close that has been fully handled

//--- current entry instance (one per session close) or, for ENTRY_NEXT_OPEN, per session start
bool      g_inst_on = false;
datetime  g_inst_close = 0;
datetime  g_inst_ws = 0;
datetime  g_inst_we = 0;
datetime  g_inst_ss = 0;                 // start of the session the window belongs to, 0 = unknown
datetime  g_last_eval = 0;
int       g_sess_dir = 0;                // trade direction after InpFollow
double    g_sess_open = 0.0;             // ENTRY_NEXT_OPEN: open of the session's first M1 bar
int       g_sess_exit_tod = 0;           // ENTRY_NEXT_OPEN: exit time of day
long      g_session_no = 0;
bool      g_pend = false;                // entry pending
bool      g_row_open = false;            // a sessions.tsv row is still unwritten
datetime  g_earliest = 0;                // ENTRY_NEXT_OPEN only
datetime  g_deadline = 0;                // ENTRY_NEXT_OPEN only
bool      g_confirm_done = false;
bool      g_waiting_spread = false;
int       g_entry_fail = 0;

//--- session row (strings are filled when known)
datetime  g_row_t1 = 0;
datetime  g_row_t2 = 0;
datetime  g_row_close = 0;
datetime  g_row_ws = 0;
int       g_row_dir = 0;
datetime  g_row_spk_time = 0;
long      g_row_spk_vol = 0;
double    g_row_spk_ref = 0.0;
string    g_r_atr = "";
string    g_r_stopdist = "";
string    g_r_sizedist = "";
string    g_r_spread = "";
string    g_r_lots = "";
string    g_r_risk = "";
string    g_r_etime = "";
string    g_r_entry = "";
string    g_r_stop = "";
string    g_r_ticket = "";
string    g_r_stopspr = "";              // stop distance in spreads
string    g_r_minact = "none";           // none / widened / skipped
string    g_r_tp = "";                   // target price sent with the order
string    g_r_be = "";                   // break-even rule of the position

//--- scan results (filled by ScanWindow)
int       g_sc_nwin = 0;
double    g_sc_base = 0.0;
int       g_sc_nspk = 0;
double    g_sc_maxrel = 0.0;
long      g_sc_net = 0;
int       g_sc_bigsign = 0;
double    g_sc_move = 0.0;
int       g_sc_movesign = 0;
double    g_sc_win_low = 0.0;
double    g_sc_win_high = 0.0;
double    g_sc_ses_low = 0.0;
double    g_sc_ses_high = 0.0;
//--- spike candles kept by the scan: 0 first with a direction, 1 highest volume, 2 highest up, 3 highest down
datetime  g_cd_time[4];
long      g_cd_vol[4];
double    g_cd_low[4];
double    g_cd_high[4];
double    g_cd_ref[4];
int       g_cd_sign[4];
//--- ENTRY_AT_SESSION_END: values of the spike scan that are logged
double    g_row_ratio = 0.0;             // volume of the spike bar / median volume before it
bool      g_row_ratio_ok = false;
double    g_row_cluster = 0.0;           // cluster move in points (close of P+k minus open of P-k)
bool      g_row_cluster_ok = false;
datetime  g_row_swing_time = 0;          // open time of the swing bar used for the stop, 0 = none (session extreme used)
double    g_row_swing_price = 0.0;       // the level used for the stop before the buffer
double    g_row_ses_high = 0.0;
double    g_row_ses_low = 0.0;
datetime  g_swh_time[];                  // swing highs of the current session, oldest first
double    g_swh_price[];
int       g_nswh = 0;
datetime  g_swl_time[];                  // swing lows of the current session, oldest first
double    g_swl_price[];
int       g_nswl = 0;
//--- check of the symbol session close against the learned close of the previous session
datetime  g_chk_sym = 0;
datetime  g_chk_learned = 0;
string    g_chk_text = "n_a";
//--- stop references of the decision
double    g_ref_spk_low = 0.0;
double    g_ref_spk_high = 0.0;
double    g_ref_win_low = 0.0;
double    g_ref_win_high = 0.0;
double    g_ref_ses_low = 0.0;
double    g_ref_ses_high = 0.0;

//--- position state
ulong     g_pos_ticket = 0;
datetime  g_pos_exit_time = 0;           // 0 = not known yet
int       g_pos_later = 0;
bool      g_force_close = false;
datetime  g_last_close_try = 0;
datetime  g_recover_bar = 0;
int       g_recover_tries = 0;

//--- the position the EA tracks (break-even stop and positions.tsv); one position at a time
bool      g_trk_on = false;
ulong     g_trk_ticket = 0;
bool      g_trk_buy = false;
double    g_trk_entry = 0.0;             // fill price of the position
double    g_trk_sl0 = 0.0;               // stop at the entry
double    g_trk_sl = 0.0;                // stop now (as last set by this EA)
double    g_trk_be_dist = 0.0;           // price distance in profit that triggers the break-even stop, 0 = off
datetime  g_trk_first_bar = 0;           // open time of the M1 bar that was forming at the entry
datetime  g_trk_last_bar = 0;            // last completed bar that has been looked at
bool      g_trk_armed = false;           // a completed bar closed far enough in profit
bool      g_trk_be_done = false;
datetime  g_trk_be_time = 0;             // time the break-even stop was set, 0 = never
double    g_trk_fav = 0.0;               // largest favourable move (price) on completed M1 bars while open
double    g_trk_adv = 0.0;               // largest adverse move (price) on completed M1 bars while open
int       g_trk_exit_req = 0;            // 0 = none, 1 = EA closed at the exit time, 2 = EA closed as last safety
datetime  g_trk_open_time = 0;
int       g_trk_fin_tries = 0;

//--- counters
long      g_sessions_seen = 0;
long      g_signals = 0;
long      g_orders_sent = 0;
long      g_orders_failed = 0;
long      g_opened = 0;
long      g_closed = 0;
long      g_risk_above_target = 0;
long      g_risk_skipped = 0;            // entries skipped by InpMaxRiskOverrun
long      g_risk_above_opened = 0;       // positions opened although the smallest volume risks more than the target
long      g_sltp_sent = 0;               // stop modifications sent (break-even)
long      g_sltp_failed = 0;
long      g_be_set = 0;
long      g_widened = 0;
long      g_tight_skipped = 0;
long      g_days_no_close = 0;
string    g_last_error = "";
double    g_start_balance = 0.0;

//+------------------------------------------------------------------+
//| basic helpers                                                    |
//+------------------------------------------------------------------+
string Clean(const string s)
  {
   string t = s;
   if(t == "")
      return t;
   StringReplace(t, "\t", " ");
   StringReplace(t, "\r", " ");
   StringReplace(t, "\n", " ");
   return t;
  }

string SafeName(const string s)
  {
   string t = s;
   StringReplace(t, "\\", "_");
   StringReplace(t, "/", "_");
   StringReplace(t, ":", "_");
   StringReplace(t, "*", "_");
   StringReplace(t, "?", "_");
   StringReplace(t, "\"", "_");
   StringReplace(t, "<", "_");
   StringReplace(t, ">", "_");
   StringReplace(t, "|", "_");
   return t;
  }

int Sgn(const double x)
  {
   if(x > 0.0)
      return 1;
   if(x < 0.0)
      return -1;
   return 0;
  }

int TodOf(const datetime t)
  {
   return (int)((long)t % 86400);
  }

datetime DayStart(const datetime t)
  {
   return (datetime)((long)t - ((long)t % 86400));
  }

// day of week of a server time, 0 = Sunday ... 5 = Friday, 6 = Saturday (1970-01-01 was a Thursday)
int DowOf(const datetime t)
  {
   return (int)((((long)t / 86400) + 4) % 7);
  }

// next moment after entry_time whose time of day is exit_tod
datetime ExitTimeFor(const datetime entry_time, const int exit_tod)
  {
   long cand = (long)entry_time - ((long)entry_time % 86400) + (long)exit_tod;
   if(cand <= (long)entry_time)
      cand += 86400;
   return (datetime)cand;
  }

// ENTRY_NEXT_OPEN: exit time of day (seconds) for a session whose previous session ended with the bar prev_last
int ExitTod(const datetime prev_last)
  {
   if(g_exit_override >= 0)
      return g_exit_override;
   int tod = TodOf(prev_last) - InpExitMinutesBeforeClose * 60;
   while(tod < 0)
      tod += 86400;
   return tod;
  }

bool ParseHHMM(const string text, int &tod)
  {
   string s = text;
   StringTrimLeft(s);
   StringTrimRight(s);
   if(StringLen(s) != 5)
      return false;
   if(StringGetCharacter(s, 2) != ':')
      return false;
   int idx[4] = {0, 1, 3, 4};
   for(int k = 0; k < 4; k++)
     {
      ushort c = StringGetCharacter(s, idx[k]);
      if(c < '0' || c > '9')
         return false;
     }
   int hh = (int)StringToInteger(StringSubstr(s, 0, 2));
   int mm = (int)StringToInteger(StringSubstr(s, 3, 2));
   if(hh > 23 || mm > 59)
      return false;
   tod = hh * 3600 + mm * 60;
   return true;
  }

double RoundTick(const double price, const int mode)
  {
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0)
      ts = _Point;
   double q = price / ts;
   double n = MathRound(q);
   if(mode < 0)
      n = MathFloor(q + 0.000000001);
   if(mode > 0)
      n = MathCeil(q - 0.000000001);
   return NormalizeDouble(n * ts, _Digits);
  }

//+------------------------------------------------------------------+
//| text file helpers (UTF-8 bytes, LF line ends, written as BIN)    |
//+------------------------------------------------------------------+
int Utf8Bytes(const string s)
  {
   int n = StringToCharArray(s, g_ubuf, 0, -1, CP_UTF8);
   if(n <= 0)
      return 0;
   while(n > 0 && g_ubuf[n - 1] == 0)
      n--;
   return n;
  }

bool TxtWrite(const int h, const string s)
  {
   int n = Utf8Bytes(s);
   if(n == 0)
      return true;
   uint w = FileWriteArray(h, g_ubuf, 0, n);
   return (w == (uint)n);
  }

int TxtOpenRewrite(const string rel)
  {
   return FileOpen(rel, FILE_WRITE | FILE_BIN | FILE_COMMON | FILE_SHARE_READ);
  }

int TxtOpenAppend(const string rel)
  {
   int h = FileOpen(rel, FILE_READ | FILE_WRITE | FILE_BIN | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
      return INVALID_HANDLE;
   if(!FileSeek(h, 0, SEEK_END))
     {
      FileClose(h);
      return INVALID_HANDLE;
     }
   return h;
  }

bool TxtReplace(const string rel, const string text)
  {
   int h = TxtOpenRewrite(rel);
   if(h == INVALID_HANDLE)
      return false;
   bool ok = TxtWrite(h, text);
   FileFlush(h);
   FileClose(h);
   return ok;
  }

string KV(const string k, const string v)
  {
   return k + "\t" + Clean(v) + "\n";
  }

string KVD(const string k, const double v)
  {
   return k + "\t" + DoubleToString(v, 10) + "\n";
  }

string KVI(const string k, const long v)
  {
   return k + "\t" + IntegerToString(v) + "\n";
  }

//+------------------------------------------------------------------+
//| safety check and order sending: the ONLY place with OrderSend    |
//+------------------------------------------------------------------+
bool TradingAllowed()
  {
   if(MQLInfoInteger(MQL_TESTER) != 0)
      return true;
   long tm = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(tm == (long)ACCOUNT_TRADE_MODE_DEMO)
      return true;
   if(tm == (long)ACCOUNT_TRADE_MODE_CONTEST)
      return true;
   return false;
  }

ENUM_ORDER_TYPE_FILLING FillingMode()
  {
   long fm = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((fm & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return ORDER_FILLING_FOK;
   if((fm & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return ORDER_FILLING_IOC;
   return ORDER_FILLING_RETURN;
  }

// The ONLY function that sends a trade request (one OrderSend call), after TradingAllowed().
// sltp_only = false: position_ticket = 0 opens a new position (with stop / target when > 0); otherwise the
// opposite deal with request.position = ticket closes that position.
// sltp_only = true: changes the stop and target of the position position_ticket to price_sl / price_tp
// (volume and is_buy are not used; a price of 0 means none).
bool EASend(const bool is_buy, const ulong position_ticket, const double volume,
            const double price_sl, const double price_tp, const string cmt, const bool sltp_only)
  {
   if(!TradingAllowed())
     {
      Print("EASend refused: not in the Strategy Tester and not a demo or contest account");
      return false;
     }
   MqlTick tk;
   if(!sltp_only)
     {
      if(!SymbolInfoTick(_Symbol, tk))
        {
         g_orders_failed++;
         g_last_error = "SymbolInfoTick failed, error " + IntegerToString(GetLastError());
         Print(g_last_error);
         return false;
        }
     }
   else
     {
      if(position_ticket == 0)
         return false;
     }
   MqlTradeRequest req = {};
   MqlTradeResult  res = {};
   req.symbol = _Symbol;
   req.magic  = InpMagic;
   if(sltp_only)
     {
      req.action   = TRADE_ACTION_SLTP;
      req.position = position_ticket;
      req.sl       = price_sl;
      req.tp       = price_tp;
      g_sltp_sent++;
     }
   else
     {
      req.action       = TRADE_ACTION_DEAL;
      req.volume       = volume;
      req.deviation    = (ulong)InpDeviation;
      req.type_filling = FillingMode();
      req.comment      = cmt;
      if(is_buy)
        {
         req.type  = ORDER_TYPE_BUY;
         req.price = tk.ask;
        }
      else
        {
         req.type  = ORDER_TYPE_SELL;
         req.price = tk.bid;
        }
      if(position_ticket != 0)
         req.position = position_ticket;
      if(price_sl > 0.0)
         req.sl = price_sl;
      if(price_tp > 0.0)
         req.tp = price_tp;
      g_orders_sent++;
     }
   ResetLastError();
   bool sent = OrderSend(req, res);
   int rc = (int)res.retcode;
   if(!sent || (rc != RC_DONE && rc != RC_DONE_PARTIAL))
     {
      if(sltp_only)
         g_sltp_failed++;
      else
         g_orders_failed++;
      g_last_error = "OrderSend failed: sent=" + IntegerToString((long)sent) + " retcode=" + IntegerToString(rc) +
                     " lasterror=" + IntegerToString(GetLastError()) + " comment=" + res.comment;
      Print(g_last_error);
      return false;
     }
   if(rc == RC_DONE_PARTIAL && !sltp_only)
      Print("WARNING partial fill: volume ", DoubleToString(res.volume, 8), " of ", DoubleToString(volume, 8));
   return true;
  }

//+------------------------------------------------------------------+
//| positions                                                        |
//+------------------------------------------------------------------+
ulong FindPosition()
  {
   int total = PositionsTotal();
   for(int i = total - 1; i >= 0; i--)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      return tk;
     }
   return 0;
  }

bool ClosePosition(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
     {
      g_last_error = "PositionSelectByTicket failed, error " + IntegerToString(GetLastError());
      Print(g_last_error);
      return false;
     }
   double vol = PositionGetDouble(POSITION_VOLUME);
   long ptype = PositionGetInteger(POSITION_TYPE);
   bool close_with_buy = (ptype == (long)POSITION_TYPE_SELL);
   return EASend(close_with_buy, ticket, vol, 0.0, 0.0, "closevol exit", false);
  }

// Finds the session that contains time t: first bar of that session and the last bar of the session before.
bool FindSessionAt(const datetime t, datetime &sess_first, datetime &prev_last)
  {
   long brk = (long)InpBreakMinutes * 60;
   datetime t_from = (datetime)((long)t - 10 * 86400);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, t_from, t, r);
   if(n < 2)
      return false;
   int i = n - 1;
   while(i > 0)
     {
      if((long)(r[i].time - r[i - 1].time) >= brk)
         break;
      i--;
     }
   if(i <= 0)
      return false;
   sess_first = r[i].time;
   prev_last = r[i - 1].time;
   return true;
  }

// Number of session starts between entry_time and now (gaps of at least InpBreakMinutes).
int CountSessionStarts(const datetime entry_time, const datetime now_time)
  {
   long brk = (long)InpBreakMinutes * 60;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, entry_time, now_time, r);
   int cnt = 0;
   for(int i = 1; i < n; i++)
     {
      if((long)(r[i].time - r[i - 1].time) >= brk)
         cnt++;
     }
   return cnt;
  }

// The first session start after entry_time: its first bar and the last bar of the session before.
bool FirstSessionStartAfter(const datetime entry_time, const datetime now_time, datetime &sess_first, datetime &prev_last)
  {
   long brk = (long)InpBreakMinutes * 60;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, entry_time, now_time, r);
   for(int i = 1; i < n; i++)
     {
      if((long)(r[i].time - r[i - 1].time) >= brk)
        {
         sess_first = r[i].time;
         prev_last = r[i - 1].time;
         return true;
        }
     }
   return false;
  }

//+------------------------------------------------------------------+
//| the session close, known in advance                              |
//+------------------------------------------------------------------+
// Appends the closes that fall on the server day starting at day_start to cl[] and the start of the merged session
// that ends there to cs[] (absolute server times). The trade sessions of the day before, of the day and of the
// day after are merged first (sessions separated by less than InpBreakMinutes become one), so a session that
// ends at 24:00 and goes on at 00:00 has no close at midnight. A close is the end of a merged session;
// ends in (00:00, 24:00] of the day belong to the day. Returns false when the symbol gives no session data.
bool AddDayCloses(const datetime day_start, datetime &cl[], datetime &cs[])
  {
   long brk = (long)InpBreakMinutes * 60;
   long sf[64];
   long st[64];
   int n = 0;
   for(int off = -1; off <= 1; off++)
     {
      datetime dd = (datetime)((long)day_start + (long)off * 86400);
      int dow = DowOf(dd);
      for(int idx = 0; idx < 16; idx++)
        {
         datetime f = 0;
         datetime t = 0;
         if(!SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)dow, (uint)idx, f, t))
            break;
         long fs = (long)f;
         long te = (long)t;
         if(te == fs)
            continue;
         if(te < fs)
           {
            if(te == 0)
               te = 86400;
            else
               te += 86400;
           }
         if(n >= 64)
            break;
         sf[n] = fs + (long)off * 86400;
         st[n] = te + (long)off * 86400;
         n++;
        }
     }
   if(n == 0)
      return false;
   // sort by start (insertion sort, n is small)
   for(int i = 1; i < n; i++)
     {
      long a = sf[i];
      long b = st[i];
      int j = i - 1;
      while(j >= 0 && sf[j] > a)
        {
         sf[j + 1] = sf[j];
         st[j + 1] = st[j];
         j--;
        }
      sf[j + 1] = a;
      st[j + 1] = b;
     }
   // merge sessions separated by less than the break; the end of a merged session is a close
   long cur_s = sf[0];
   long cur_e = st[0];
   for(int i = 1; i <= n; i++)
     {
      bool flush = false;
      if(i == n)
         flush = true;
      else
        {
         if(sf[i] - cur_e >= brk)
            flush = true;
        }
      if(!flush)
        {
         if(st[i] > cur_e)
            cur_e = st[i];
         continue;
        }
      if(cur_e > 0 && cur_e <= 86400)
        {
         int m = ArraySize(cl);
         ArrayResize(cl, m + 1);
         ArrayResize(cs, m + 1);
         cl[m] = (datetime)((long)day_start + cur_e);
         cs[m] = (datetime)((long)day_start + cur_s);
        }
      if(i < n)
        {
         cur_s = sf[i];
         cur_e = st[i];
        }
     }
   return true;
  }

// Closes of the server day starting at day_start and of the day after (a window can start before midnight).
// Fills cl[] (close times, ascending) and cs[] (session start, 0 = unknown). why = reason when there is none.
int CloseList(const datetime day_start, datetime &cl[], datetime &cs[], string &why)
  {
   ArrayResize(cl, 0);
   ArrayResize(cs, 0);
   why = "";
   if(InpCloseSource == CLOSE_FIXED_HHMM)
     {
      ArrayResize(cl, 1);
      ArrayResize(cs, 1);
      cl[0] = (datetime)((long)day_start + (long)g_close_fixed_tod);
      cs[0] = 0;
      return 1;
     }
   if(InpCloseSource == CLOSE_LEARNED)
     {
      if(g_learned_tod < 0)
        {
         why = "close_unknown_nothing_learned_yet";
         return 0;
        }
      ArrayResize(cl, 1);
      ArrayResize(cs, 1);
      cl[0] = (datetime)((long)day_start + (long)g_learned_tod);
      cs[0] = 0;
      return 1;
     }
   bool ok0 = AddDayCloses(day_start, cl, cs);
   bool ok1 = AddDayCloses((datetime)((long)day_start + 86400), cl, cs);
   int cnt = ArraySize(cl);
   if(cnt == 0)
     {
      if(!ok0 && !ok1)
         why = "close_unknown_no_session_info";
      else
         why = "close_unknown_no_session_end_in_day";
     }
   return cnt;
  }

// Consistency check at a session start: the close the symbol's session table gives for the session that has just
// ended (the table close nearest to the last M1 bar + 1 minute) against that learned close. When they differ by
// more than 5 minutes the check text is "mismatch" and both times are logged in sessions.tsv; the symbol sessions
// stay in use (the learned close is only used with InpCloseSource = CLOSE_LEARNED).
void CheckPreviousClose(const datetime prev)
  {
   g_chk_learned = (datetime)((long)prev + 60);
   g_chk_sym = 0;
   g_chk_text = "n_a";
   if(InpCloseSource != CLOSE_FROM_SYMBOL_SESSIONS)
      return;
   datetime cl[];
   datetime cs[];
   string why = "";
   int n = CloseList(DayStart(prev), cl, cs, why);
   if(n <= 0)
      return;
   long best = (long)cl[0];
   long bestd = (long)cl[0] - (long)g_chk_learned;
   if(bestd < 0)
      bestd = -bestd;
   for(int i = 1; i < n; i++)
     {
      long d = (long)cl[i] - (long)g_chk_learned;
      if(d < 0)
         d = -d;
      if(d < bestd)
        {
         bestd = d;
         best = (long)cl[i];
        }
     }
   g_chk_sym = (datetime)best;
   if(bestd > 300)
     {
      g_chk_text = "mismatch";
      Print("Session close check: the symbol sessions say ", TimeToString(g_chk_sym, TIME_DATE | TIME_MINUTES),
            ", the last bar of the session was at ", TimeToString(prev, TIME_DATE | TIME_MINUTES),
            " (the symbol sessions stay in use)");
     }
   else
      g_chk_text = "ok";
  }

// Exit time inside the session that starts with the bar sbt (prev = last bar of the session before).
// Returns 0 when it cannot be determined.
datetime ExitTimeForSession(const datetime sbt, const datetime prev)
  {
   datetime ds = DayStart(sbt);
   if(InpExitRule == EXIT_AFTER_NEXT_OPEN)
      return (datetime)((long)sbt + (long)InpExitMinutesAfterOpen * 60);
   if(InpExitRule == EXIT_FIXED_TIME)
     {
      long ex1 = (long)ds + (long)g_exit_fixed_tod;
      if(ex1 < (long)sbt)
         ex1 = (long)sbt;
      return (datetime)ex1;
     }
   // EXIT_BEFORE_NEXT_CLOSE
   long cl_time = 0;
   if(InpCloseSource == CLOSE_FROM_SYMBOL_SESSIONS)
     {
      datetime cl[];
      datetime cs[];
      string why = "";
      int n = CloseList(ds, cl, cs, why);
      for(int i = 0; i < n; i++)
        {
         if(cl[i] > sbt)
           {
            cl_time = (long)cl[i];
            break;
           }
        }
     }
   else
     {
      long tod = (long)g_close_fixed_tod;
      if(InpCloseSource == CLOSE_LEARNED)
         tod = ((long)prev + 60) % 86400;
      cl_time = (long)ds + tod;
      if(cl_time <= (long)sbt)
         cl_time += 86400;
     }
   if(cl_time == 0)
      return 0;
   long ex2 = cl_time - (long)InpExitMinutesBeforeClose * 60;
   if(ex2 < (long)sbt)
      ex2 = (long)sbt;
   return (datetime)ex2;
  }

// Restart recovery: entry time comes from the position itself; the exit time and the number of later sessions
// are recomputed from the M1 history. One try per M1 bar; after 5 failures a fallback is used.
void RecoverPosition(const ulong pt)
  {
   if(g_recover_bar == g_last_m1 && g_recover_tries > 0)
      return;
   g_recover_bar = g_last_m1;
   g_recover_tries++;
   if(!PositionSelectByTicket(pt))
      return;
   datetime et = (datetime)PositionGetInteger(POSITION_TIME);
   datetime now = TimeCurrent();
   datetime sf = 0;
   datetime pl = 0;
   bool found = false;
   if(InpEntryTiming == ENTRY_NEXT_OPEN)
     {
      found = FindSessionAt(et, sf, pl);
      if(found)
        {
         g_pos_exit_time = ExitTimeFor(et, ExitTod(pl));
         g_pos_later = CountSessionStarts(et, now);
        }
     }
   else
     {
      g_pos_later = CountSessionStarts(et, now);
      if(g_pos_later == 0)
        {
         found = true;
         g_pos_exit_time = 0;
        }
      else
        {
         found = FirstSessionStartAfter(et, now, sf, pl);
         if(found)
           {
            datetime ex = ExitTimeForSession(sf, pl);
            if(ex == 0)
               ex = sf;
            g_pos_exit_time = ex;
           }
        }
     }
   if(found)
     {
      g_pos_ticket = pt;
      Print("Recovered open position ", IntegerToString((long)pt), ": exit time ", TimeToString(g_pos_exit_time, TIME_DATE | TIME_MINUTES),
            ", later sessions ", IntegerToString(g_pos_later));
      return;
     }
   if(g_recover_tries >= 5)
     {
      g_pos_exit_time = (datetime)((long)et + 86400);
      g_pos_later = 0;
      g_pos_ticket = pt;
      g_last_error = "restart recovery: session not found in M1 history, exit set to entry time + 24h";
      Print(g_last_error);
     }
  }

//+------------------------------------------------------------------+
//| tracked position: break-even stop and positions.tsv              |
//+------------------------------------------------------------------+
// Starts tracking the position that has just been opened. fill = its open price, sl = the stop sent with the
// order, atr = the daily range known at the entry (0 when not computed).
void TrackStart(const bool is_buy, const ulong ticket, const double fill, const double sl, const double atr)
  {
   g_trk_on = true;
   g_trk_ticket = ticket;
   g_trk_buy = is_buy;
   g_trk_entry = fill;
   g_trk_sl0 = sl;
   g_trk_sl = sl;
   g_trk_be_dist = 0.0;
   if(InpBreakEvenAtrFrac > 0.0)
      g_trk_be_dist = InpBreakEvenAtrFrac * atr;
   if(InpBreakEvenR > 0.0)
     {
      double dr = InpBreakEvenR * MathAbs(fill - sl);
      if(g_trk_be_dist <= 0.0 || dr < g_trk_be_dist)
         g_trk_be_dist = dr;
     }
   g_trk_first_bar = g_last_m1;
   g_trk_last_bar = 0;
   g_trk_armed = false;
   g_trk_be_done = false;
   g_trk_be_time = 0;
   g_trk_fav = 0.0;
   g_trk_adv = 0.0;
   g_trk_exit_req = 0;
   g_trk_open_time = TimeCurrent();
   g_trk_fin_tries = 0;
  }

// Moves the stop to the entry price plus InpBreakEvenLockPoints, once. Only when that tightens the stop and the
// new stop is on the right side of the current price and not closer than the broker's stops level; otherwise
// nothing is sent and the next completed bar tries again. The request goes through EASend.
void TryBreakEven()
  {
   if(!PositionSelectByTicket(g_trk_ticket))
      return;
   double cur_sl = PositionGetDouble(POSITION_SL);
   double cur_tp = PositionGetDouble(POSITION_TP);
   double lock_px = (double)InpBreakEvenLockPoints * _Point;
   double nsl = 0.0;
   if(g_trk_buy)
      nsl = RoundTick(g_trk_entry + lock_px, -1);
   else
      nsl = RoundTick(g_trk_entry - lock_px, 1);
   bool tighter = (cur_sl <= 0.0);
   if(g_trk_buy && nsl > cur_sl)
      tighter = true;
   if(!g_trk_buy && nsl < cur_sl)
      tighter = true;
   if(!tighter)
     {
      g_trk_be_done = true;
      return;
     }
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return;
   double minlvl = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(g_trk_buy)
     {
      if(nsl >= tk.bid || tk.bid - nsl < minlvl)
         return;
     }
   else
     {
      if(nsl <= tk.ask || nsl - tk.ask < minlvl)
         return;
     }
   if(!EASend(g_trk_buy, g_trk_ticket, 0.0, nsl, cur_tp, "closevol breakeven", true))
      return;
   g_trk_sl = nsl;
   g_trk_be_done = true;
   g_trk_be_time = TimeCurrent();
   g_be_set++;
  }

// Called at every new M1 bar: looks at the bar that has just been completed (index 1) while the position is
// open: largest favourable / adverse move, and the break-even trigger (the close of the completed bar).
void TrackBar()
  {
   if(!g_trk_on)
      return;
   datetime bt1 = iTime(_Symbol, PERIOD_M1, 1);
   if(bt1 == 0 || bt1 < g_trk_first_bar || bt1 <= g_trk_last_bar)
      return;
   if(FindPosition() != g_trk_ticket)
      return;
   g_trk_last_bar = bt1;
   double hi = iHigh(_Symbol, PERIOD_M1, 1);
   double lo = iLow(_Symbol, PERIOD_M1, 1);
   double cl = iClose(_Symbol, PERIOD_M1, 1);
   double fav = hi - g_trk_entry;
   double adv = g_trk_entry - lo;
   double prof = cl - g_trk_entry;
   if(!g_trk_buy)
     {
      fav = g_trk_entry - lo;
      adv = hi - g_trk_entry;
      prof = g_trk_entry - cl;
     }
   if(fav > g_trk_fav)
      g_trk_fav = fav;
   if(adv > g_trk_adv)
      g_trk_adv = adv;
   if(g_trk_be_done || g_trk_be_dist <= 0.0)
      return;
   if(!g_trk_armed && prof + 0.0000000001 >= g_trk_be_dist)
      g_trk_armed = true;
   if(g_trk_armed)
      TryBreakEven();
  }

// Writes the positions.tsv row of the tracked position once its deals are in the history (force = write what is
// known). Returns true when the row has been written (or there was nothing to write).
bool FinishTracked(const bool force)
  {
   if(!g_trk_on)
      return true;
   int n_deals = 0;
   ulong d_first = 0;
   ulong d_last = 0;
   double net = 0.0;
   if(HistorySelect((datetime)((long)g_trk_open_time - 60), (datetime)((long)TimeCurrent() + 86400)))
     {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
        {
         ulong tk = HistoryDealGetTicket(i);
         if(tk == 0)
            continue;
         if((ulong)HistoryDealGetInteger(tk, DEAL_POSITION_ID) != g_trk_ticket)
            continue;
         if(HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol)
            continue;
         net += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) +
                HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
         if(d_first == 0)
            d_first = tk;
         d_last = tk;
         n_deals++;
        }
     }
   if(n_deals < 2 && !force)
      return false;
   string side = "short";
   if(g_trk_buy)
      side = "long";
   string t_in = IntegerToString((long)g_trk_open_time);
   string vol = "";
   string p_in = DoubleToString(g_trk_entry, _Digits);
   if(d_first != 0)
     {
      t_in = IntegerToString(HistoryDealGetInteger(d_first, DEAL_TIME));
      vol = DoubleToString(HistoryDealGetDouble(d_first, DEAL_VOLUME), 8);
      p_in = DoubleToString(HistoryDealGetDouble(d_first, DEAL_PRICE), _Digits);
     }
   string t_out = "";
   string p_out = "";
   string kind = "unknown";
   if(n_deals >= 2)
     {
      t_out = IntegerToString(HistoryDealGetInteger(d_last, DEAL_TIME));
      p_out = DoubleToString(HistoryDealGetDouble(d_last, DEAL_PRICE), _Digits);
      long reason = HistoryDealGetInteger(d_last, DEAL_REASON);
      kind = "other";
      if(reason == (long)DEAL_REASON_SL)
        {
         kind = "stop";
         if(g_trk_be_time > 0)
            kind = "break-even stop";
        }
      if(reason == (long)DEAL_REASON_TP)
         kind = "target";
      if(reason == (long)DEAL_REASON_EXPERT)
        {
         kind = "time";
         if(g_trk_exit_req == 2)
            kind = "safety";
        }
     }
   if(g_pos_h != INVALID_HANDLE)
     {
      string r = IntegerToString((long)g_trk_ticket) + "\t" + t_in + "\t" + t_out + "\t" + side + "\t" + vol + "\t" +
                 p_in + "\t" + DoubleToString(g_trk_sl0, _Digits) + "\t" + DoubleToString(g_trk_sl, _Digits) + "\t" +
                 p_out + "\t" + kind + "\t" + IntegerToString((long)g_trk_be_time) + "\t";
      if(_Point > 0.0)
         r = r + DoubleToString(g_trk_fav / _Point, 1) + "\t" + DoubleToString(g_trk_adv / _Point, 1) + "\t";
      else
         r = r + "\t\t";
      r = r + DoubleToString(net, 2) + "\n";
      TxtWrite(g_pos_h, r);
      FileFlush(g_pos_h);
     }
   g_trk_on = false;
   return true;
  }

void ManagePosition()
  {
   ulong pt = FindPosition();
   if(pt == 0)
     {
      g_pos_ticket = 0;
      g_force_close = false;
      if(g_trk_on)
        {
         g_trk_fin_tries++;
         FinishTracked(g_trk_fin_tries >= 50);
        }
      return;
     }
   if(pt != g_pos_ticket)
     {
      RecoverPosition(pt);
      if(pt != g_pos_ticket)
         return;
     }
   bool due = g_force_close;
   datetime now = TimeCurrent();
   if(!due && g_pos_exit_time > 0 && now >= g_pos_exit_time)
      due = true;
   if(!due)
      return;
   if(now == g_last_close_try)
      return;
   g_last_close_try = now;
   if(g_trk_on && g_trk_exit_req == 0)
     {
      g_trk_exit_req = 1;
      if(g_pos_later >= InpMaxHoldSessions)
         g_trk_exit_req = 2;
     }
   if(ClosePosition(pt))
     {
      g_closed++;
      g_force_close = false;
      g_pos_ticket = 0;
     }
   else
      g_force_close = true;
  }

//+------------------------------------------------------------------+
//| D1 ATR from completed bars (simple mean of the true range)       |
//+------------------------------------------------------------------+
bool ComputeAtr(double &atr)
  {
   atr = 0.0;
   if(InpAtrDays < 1)
      return false;
   MqlRates d[];
   ArraySetAsSeries(d, false);
   int n = CopyRates(_Symbol, PERIOD_D1, 1, InpAtrDays + 1, d);
   if(n < InpAtrDays + 1)
      return false;
   double sum = 0.0;
   for(int i = 1; i < n; i++)
     {
      double tr = d[i].high - d[i].low;
      double a = MathAbs(d[i].high - d[i - 1].close);
      double b = MathAbs(d[i].low - d[i - 1].close);
      if(a > tr)
         tr = a;
      if(b > tr)
         tr = b;
      sum += tr;
     }
   atr = sum / (double)(n - 1);
   return (atr > 0.0);
  }

//+------------------------------------------------------------------+
//| window scan: spikes, direction, stop references (completed bars)|
//+------------------------------------------------------------------+
void ResetScan()
  {
   g_sc_nwin = 0;
   g_sc_base = 0.0;
   g_sc_nspk = 0;
   g_sc_maxrel = 0.0;
   g_sc_net = 0;
   g_sc_bigsign = 0;
   g_sc_move = 0.0;
   g_sc_movesign = 0;
   g_sc_win_low = 0.0;
   g_sc_win_high = 0.0;
   g_sc_ses_low = 0.0;
   g_sc_ses_high = 0.0;
   for(int i = 0; i < 4; i++)
     {
      g_cd_time[i] = 0;
      g_cd_vol[i] = 0;
      g_cd_low[i] = 0.0;
      g_cd_high[i] = 0.0;
      g_cd_ref[i] = 0.0;
      g_cd_sign[i] = 0;
     }
  }

void SetCand(const int slot, const MqlRates &b, const double ref, const int sign)
  {
   g_cd_time[slot] = b.time;
   g_cd_vol[slot] = (long)b.tick_volume;
   g_cd_low[slot] = b.low;
   g_cd_high[slot] = b.high;
   g_cd_ref[slot] = ref;
   g_cd_sign[slot] = sign;
  }

// Optional extra condition of a spike candle: body >= InpMinBodyFraction x range.
bool BodyOk(const MqlRates &b)
  {
   if(InpMinBodyFraction <= 0.0)
      return true;
   double range = b.high - b.low;
   if(range <= 0.0)
      return false;
   return (MathAbs(b.close - b.open) >= InpMinBodyFraction * range);
  }

// Scans the M1 bars with open time from ws (and from ss, the session start, when ss > 0) up to last_bar,
// which must be the open time of the last COMPLETED bar. Fills the g_sc_* and g_cd_* globals.
// Returns false only for data problems (why = "skipped_<reason>"); no spike is a normal result.
bool ScanWindow(const datetime ws, const datetime last_bar, const datetime ss, string &why)
  {
   ResetScan();
   why = "no_signal";
   long need = 0;
   if(InpSpikeRule == SPIKE_MULT_OF_NORMAL)
      need = (long)InpBaselineBars;
   if(InpSpikeRule == SPIKE_HIGHEST_OF_LOOKBACK)
      need = (long)InpSpikeLookbackBars;
   // history copied: need x 8 minutes before the window start, and back to the session start when it is known
   datetime t_from = (datetime)((long)ws - need * 480);
   if(ss > 0 && ss < t_from)
      t_from = ss;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   ResetLastError();
   int n = CopyRates(_Symbol, PERIOD_M1, t_from, last_bar, r);
   if(n <= 0)
     {
      why = "skipped_no_m1_history";
      return false;
     }
   int last = n - 1;
   if(r[last].time != last_bar)
     {
      why = "skipped_last_bar_missing";
      return false;
     }
   datetime wlo = ws;
   if(ss > 0 && ss > wlo)
      wlo = ss;
   int first = n;
   for(int i = 0; i < n; i++)
     {
      if(r[i].time >= wlo)
        {
         first = i;
         break;
        }
     }
   if(first >= n)
      return true;
   int sidx = first;
   if(ss > 0)
     {
      sidx = n;
      for(int i = 0; i < n; i++)
        {
         if(r[i].time >= ss)
           {
            sidx = i;
            break;
           }
        }
      if(sidx > first)
         sidx = first;
     }
   g_sc_nwin = last - first + 1;

   // baseline for SPIKE_MULT_OF_NORMAL: the InpBaselineBars bars immediately before the window
   double base = 0.0;
   if(InpSpikeRule == SPIKE_MULT_OF_NORMAL)
     {
      double v[];
      ArrayResize(v, InpBaselineBars);
      int cnt = 0;
      int j = first - 1;
      while(j >= 0 && cnt < InpBaselineBars)
        {
         if(InpBaselineSameSession && ss > 0 && r[j].time < ss)
            break;
         v[cnt] = (double)r[j].tick_volume;
         cnt++;
         j--;
        }
      if((double)cnt < (double)InpBaselineBars / 2.0)
        {
         why = "skipped_baseline_too_short";
         return false;
        }
      ArrayResize(v, cnt);
      ArraySort(v);
      if((cnt % 2) == 1)
         base = v[cnt / 2];
      else
         base = (v[cnt / 2 - 1] + v[cnt / 2]) / 2.0;
      g_sc_base = base;
     }
   if(_Point > 0.0)
      g_sc_move = (r[last].close - r[first].open) / _Point;
   g_sc_movesign = Sgn(r[last].close - r[first].open);

   // running maximum of the session volume before the window (SPIKE_HIGHEST_OF_SESSION)
   double runmax = 0.0;
   bool have_run = false;
   if(InpSpikeRule == SPIKE_HIGHEST_OF_SESSION)
     {
      for(int j = sidx; j < first; j++)
        {
         double vv = (double)r[j].tick_volume;
         if(!have_run || vv > runmax)
            runmax = vv;
         have_run = true;
        }
     }

   long big_any = 0;
   long big_up = 0;
   long big_dn = 0;
   g_sc_win_low = r[first].low;
   g_sc_win_high = r[first].high;
   for(int k = first; k <= last; k++)
     {
      if(r[k].low < g_sc_win_low)
         g_sc_win_low = r[k].low;
      if(r[k].high > g_sc_win_high)
         g_sc_win_high = r[k].high;
      long vol = (long)r[k].tick_volume;
      bool spike = false;
      double refv = 0.0;
      if(InpSpikeRule == SPIKE_MULT_OF_NORMAL)
        {
         refv = base;
         if(base > 0.0)
            spike = ((double)vol >= InpSpikeMult * base);
        }
      if(InpSpikeRule == SPIKE_HIGHEST_OF_LOOKBACK)
        {
         if(k >= InpSpikeLookbackBars)
           {
            double mx = 0.0;
            for(int j = k - InpSpikeLookbackBars; j < k; j++)
              {
               if((double)r[j].tick_volume > mx)
                  mx = (double)r[j].tick_volume;
              }
            refv = mx;
            spike = ((double)vol > mx);
           }
        }
      if(InpSpikeRule == SPIKE_HIGHEST_OF_SESSION)
        {
         if(have_run)
           {
            refv = runmax;
            spike = ((double)vol > runmax);
           }
         if(!have_run || (double)vol > runmax)
            runmax = (double)vol;
         have_run = true;
        }
      if(refv > 0.0)
        {
         double rel = (double)vol / refv;
         if(rel > g_sc_maxrel)
            g_sc_maxrel = rel;
        }
      if(spike && !BodyOk(r[k]))
         spike = false;
      if(!spike)
         continue;
      int s = Sgn(r[k].close - r[k].open);
      g_sc_nspk++;
      g_sc_net += vol * (long)s;
      if(s != 0 && g_cd_time[0] == 0)
         SetCand(0, r[k], refv, s);
      if(vol > big_any)
        {
         big_any = vol;
         SetCand(1, r[k], refv, s);
         g_sc_bigsign = s;
        }
      if(s > 0 && vol > big_up)
        {
         big_up = vol;
         SetCand(2, r[k], refv, s);
        }
      if(s < 0 && vol > big_dn)
        {
         big_dn = vol;
         SetCand(3, r[k], refv, s);
        }
     }

   // session so far (the window when the session start is unknown)
   g_sc_ses_low = r[sidx].low;
   g_sc_ses_high = r[sidx].high;
   for(int k = sidx; k <= last; k++)
     {
      if(r[k].low < g_sc_ses_low)
         g_sc_ses_low = r[k].low;
      if(r[k].high > g_sc_ses_high)
         g_sc_ses_high = r[k].high;
     }
   return true;
  }

// Direction by InpDirectionRule over the scan (ENTRY_AT_WINDOW_END and ENTRY_NEXT_OPEN).
// slot = the deciding spike candle (highest volume with the direction of the signal, else the highest volume).
int DirectionFromScan(int &slot)
  {
   slot = -1;
   if(g_sc_nspk < InpMinSpikes)
      return 0;
   int dir = 0;
   if(InpDirectionRule == DIR_SPIKE_NET)
      dir = Sgn((double)g_sc_net);
   if(InpDirectionRule == DIR_BIGGEST_SPIKE)
      dir = g_sc_bigsign;
   if(InpDirectionRule == DIR_WINDOW_MOVE)
      dir = g_sc_movesign;
   if(dir == 0)
      return 0;
   slot = 1;
   if(dir > 0 && g_cd_time[2] > 0)
      slot = 2;
   if(dir < 0 && g_cd_time[3] > 0)
      slot = 3;
   return dir;
  }

//+------------------------------------------------------------------+
//| ENTRY_AT_SESSION_END: the spike bar P before the close           |
//+------------------------------------------------------------------+
// Finds the spike bar P (highest tick volume among the completed bars of the current session that open from
// close - InpSpikeSearchFromMin to close - InpSpikeSearchToMin, the earliest if tied), its volume ratio, the
// direction by InpDirectionRule and the swing highs / lows of the session. last_bar = open time of the last
// COMPLETED bar. Returns true when there is a direction (dir_raw = +1 / -1, g_cd_*[0] = bar P, g_sc_win_* =
// bars from the start of the search to the last bar, g_sc_ses_* = the session so far, swing arrays filled).
// Returns false with why = "no_signal" or "skipped_<reason>" otherwise; the logged values are filled as far
// as they are known. The session is the run of bars after the last pause of at least InpBreakMinutes.
bool ScanSpikePeak(const datetime close_time, const datetime last_bar, string &why, int &dir_raw)
  {
   ResetScan();
   dir_raw = 0;
   why = "no_signal";
   g_nswh = 0;
   g_nswl = 0;
   long brk = (long)InpBreakMinutes * 60;
   datetime t_from = (datetime)((long)close_time - 30 * 3600);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   ResetLastError();
   int n = CopyRates(_Symbol, PERIOD_M1, t_from, last_bar, r);
   if(n <= 0)
     {
      why = "skipped_no_m1_history";
      return false;
     }
   int last = n - 1;
   if(r[last].time != last_bar)
     {
      why = "skipped_last_bar_missing";
      return false;
     }
   if((long)close_time - (long)last_bar > brk)
     {
      why = "skipped_no_bars_near_close";
      return false;
     }
   int sidx = last;
   while(sidx > 0)
     {
      if((long)(r[sidx].time - r[sidx - 1].time) >= brk)
         break;
      sidx--;
     }
   // the session so far
   g_sc_ses_low = r[sidx].low;
   g_sc_ses_high = r[sidx].high;
   for(int k = sidx; k <= last; k++)
     {
      if(r[k].low < g_sc_ses_low)
         g_sc_ses_low = r[k].low;
      if(r[k].high > g_sc_ses_high)
         g_sc_ses_high = r[k].high;
     }
   g_row_ses_low = g_sc_ses_low;
   g_row_ses_high = g_sc_ses_high;
   // the search window and the spike bar P
   datetime tlo = (datetime)((long)close_time - (long)InpSpikeSearchFromMin * 60);
   datetime thi = (datetime)((long)close_time - (long)InpSpikeSearchToMin * 60);
   int p = -1;
   long pv = -1;
   int nwin = 0;
   bool have_win = false;
   for(int i = sidx; i <= last; i++)
     {
      if(r[i].time < tlo)
         continue;
      if(!have_win)
        {
         g_sc_win_low = r[i].low;
         g_sc_win_high = r[i].high;
         have_win = true;
        }
      if(r[i].low < g_sc_win_low)
         g_sc_win_low = r[i].low;
      if(r[i].high > g_sc_win_high)
         g_sc_win_high = r[i].high;
      if(r[i].time > thi)
         continue;
      nwin++;
      if((long)r[i].tick_volume > pv)
        {
         pv = (long)r[i].tick_volume;
         p = i;
        }
     }
   g_sc_nwin = nwin;
   if(p < 0)
     {
      why = "skipped_no_bars_in_search_window";
      return false;
     }
   // the volume ratio: P / median of the InpSpikeLookbackBars bars before P (same session)
   double med = 0.0;
   double v[];
   ArrayResize(v, InpSpikeLookbackBars);
   int cnt = 0;
   for(int j = p - 1; j >= sidx && cnt < InpSpikeLookbackBars; j--)
     {
      v[cnt] = (double)r[j].tick_volume;
      cnt++;
     }
   g_row_ratio = 0.0;
   g_row_ratio_ok = false;
   if(cnt >= InpSpikeLookbackBars)
     {
      ArraySort(v);
      if((cnt % 2) == 1)
         med = v[cnt / 2];
      else
         med = (v[cnt / 2 - 1] + v[cnt / 2]) / 2.0;
      if(med > 0.0)
        {
         g_row_ratio = (double)pv / med;
         g_row_ratio_ok = true;
        }
     }
   g_sc_base = med;
   g_sc_maxrel = g_row_ratio;
   SetCand(0, r[p], med, Sgn(r[p].close - r[p].open));
   g_row_spk_time = r[p].time;
   g_row_spk_vol = pv;
   g_row_spk_ref = med;
   // the cluster around P
   int ia = p - InpClusterMinutes;
   int ib = p + InpClusterMinutes;
   bool a_ok = (ia >= sidx);
   bool b_ok = (ib <= last);
   g_row_cluster_ok = false;
   if(a_ok && b_ok)
     {
      g_row_cluster_ok = true;
      if(_Point > 0.0)
         g_row_cluster = (r[ib].close - r[ia].open) / _Point;
     }
   if(InpSpikeMinRatio > 0.0)
     {
      if(!g_row_ratio_ok)
        {
         why = "skipped_ratio_unknown";
         return false;
        }
      if(g_row_ratio < InpSpikeMinRatio)
        {
         why = "skipped_ratio_below_min";
         return false;
        }
     }
   // direction of the spike
   double diff = 0.0;
   if(InpDirectionRule == DIR_SPIKE_CLUSTER)
     {
      if(!a_ok || !b_ok)
        {
         why = "skipped_cluster_outside_session";
         return false;
        }
      diff = r[ib].close - r[ia].open;
     }
   else
     {
      if(InpDirectionRule == DIR_SPIKE_CANDLE)
         diff = r[p].close - r[p].open;
      else
        {
         if(InpDirectionRule != DIR_SPIKE_HELD)
           {
            why = "skipped_direction_rule_needs_other_spike_rule";
            return false;
           }
         if(!a_ok)
           {
            why = "skipped_cluster_outside_session";
            return false;
           }
         datetime tgt = (datetime)((long)close_time - 180);
         int h = -1;
         for(int i = last; i >= sidx; i--)
           {
            if(r[i].time == tgt)
              {
               h = i;
               break;
              }
            if(r[i].time < tgt)
               break;
           }
         if(h < 0)
           {
            why = "skipped_held_bar_missing";
            return false;
           }
         diff = r[h].close - r[ia].open;
        }
     }
   dir_raw = Sgn(diff);
   if(dir_raw == 0)
     {
      why = "no_signal";
      return false;
     }
   // swing highs and lows of the session: higher (lower) than the InpSwingBars bars before and after, completed bars
   for(int i = sidx + InpSwingBars; i <= last - InpSwingBars; i++)
     {
      bool hi_ok = true;
      bool lo_ok = true;
      for(int m = 1; m <= InpSwingBars; m++)
        {
         if(r[i].high <= r[i - m].high || r[i].high <= r[i + m].high)
            hi_ok = false;
         if(r[i].low >= r[i - m].low || r[i].low >= r[i + m].low)
            lo_ok = false;
        }
      if(hi_ok)
        {
         ArrayResize(g_swh_time, g_nswh + 1);
         ArrayResize(g_swh_price, g_nswh + 1);
         g_swh_time[g_nswh] = r[i].time;
         g_swh_price[g_nswh] = r[i].high;
         g_nswh++;
        }
      if(lo_ok)
        {
         ArrayResize(g_swl_time, g_nswl + 1);
         ArrayResize(g_swl_price, g_nswl + 1);
         g_swl_time[g_nswl] = r[i].time;
         g_swl_price[g_nswl] = r[i].low;
         g_nswl++;
        }
     }
   return true;
  }

// STOP_BEHIND_LAST_SWING: the most recent swing low (long) / swing high (short) of the session that lies beyond
// the entry price (below it for a long, above it for a short); when there is none, the session's low / high.
// Fills g_row_swing_time (0 = the session extreme was used) and g_row_swing_price.
double PickSwingLevel(const bool is_buy, const double entry)
  {
   g_row_swing_time = 0;
   g_row_swing_price = 0.0;
   if(is_buy)
     {
      for(int j = g_nswl - 1; j >= 0; j--)
        {
         if(g_swl_price[j] < entry)
           {
            g_row_swing_time = g_swl_time[j];
            g_row_swing_price = g_swl_price[j];
            return g_swl_price[j];
           }
        }
      g_row_swing_price = g_ref_ses_low;
      return g_ref_ses_low;
     }
   for(int j = g_nswh - 1; j >= 0; j--)
     {
      if(g_swh_price[j] > entry)
        {
         g_row_swing_time = g_swh_time[j];
         g_row_swing_price = g_swh_price[j];
         return g_swh_price[j];
        }
     }
   g_row_swing_price = g_ref_ses_high;
   return g_ref_ses_high;
  }

//+------------------------------------------------------------------+
//| logging                                                          |
//+------------------------------------------------------------------+
void InitRow(const datetime t1, const datetime t2, const datetime ws, const datetime close_time)
  {
   ResetScan();
   g_row_t1 = t1;
   g_row_t2 = t2;
   g_row_ws = ws;
   g_row_close = close_time;
   g_row_dir = 0;
   g_row_spk_time = 0;
   g_row_spk_vol = 0;
   g_row_spk_ref = 0.0;
   g_row_ratio = 0.0;
   g_row_ratio_ok = false;
   g_row_cluster = 0.0;
   g_row_cluster_ok = false;
   g_row_swing_time = 0;
   g_row_swing_price = 0.0;
   g_row_ses_high = 0.0;
   g_row_ses_low = 0.0;
   g_r_atr = "";
   g_r_stopdist = "";
   g_r_sizedist = "";
   g_r_spread = "";
   g_r_lots = "";
   g_r_risk = "";
   g_r_etime = "";
   g_r_entry = "";
   g_r_stop = "";
   g_r_ticket = "";
   g_r_stopspr = "";
   g_r_minact = "none";
   g_r_tp = "";
   g_r_be = "";
   g_row_open = true;
  }

void WriteSessionRow(const string action)
  {
   if(g_sess_h == INVALID_HANDLE)
      return;
   string reason = "";
   if(StringSubstr(action, 0, 8) == "skipped_")
      reason = StringSubstr(action, 8);
   string src = "";
   if(InpEntryTiming != ENTRY_NEXT_OPEN)
      src = EnumToString(InpCloseSource);
   string r = "";
   r = r + IntegerToString((long)g_row_t1) + "\t";
   r = r + IntegerToString((long)g_row_t2) + "\t";
   r = r + IntegerToString((long)g_row_close) + "\t";
   r = r + src + "\t";
   r = r + IntegerToString((long)g_row_ws) + "\t";
   r = r + IntegerToString((long)g_sc_nwin) + "\t";
   r = r + DoubleToString(g_sc_base, 4) + "\t";
   r = r + IntegerToString((long)g_sc_nspk) + "\t";
   r = r + DoubleToString(g_sc_maxrel, 4) + "\t";
   r = r + IntegerToString(g_sc_net) + "\t";
   r = r + IntegerToString((long)g_sc_bigsign) + "\t";
   r = r + IntegerToString((long)MathRound(g_sc_move)) + "\t";
   r = r + EnumToString(InpSpikeRule) + "\t";
   r = r + IntegerToString((long)g_row_spk_time) + "\t";
   r = r + IntegerToString(g_row_spk_vol) + "\t";
   r = r + DoubleToString(g_row_spk_ref, 4) + "\t";
   r = r + IntegerToString((long)g_row_dir) + "\t";
   r = r + EnumToString(InpEntryTiming) + "\t";
   r = r + action + "\t";
   r = r + g_r_atr + "\t";
   r = r + EnumToString(InpStopRule) + "\t";
   r = r + g_r_stopdist + "\t";
   r = r + g_r_sizedist + "\t";
   r = r + g_r_spread + "\t";
   r = r + g_r_lots + "\t";
   r = r + g_r_risk + "\t";
   r = r + g_r_etime + "\t";
   r = r + g_r_entry + "\t";
   r = r + g_r_stop + "\t";
   r = r + g_r_ticket + "\t";
   r = r + reason + "\t";
   string s_ratio = "";
   if(g_row_ratio_ok)
      s_ratio = DoubleToString(g_row_ratio, 4);
   string s_cluster = "";
   if(g_row_cluster_ok)
      s_cluster = IntegerToString((long)MathRound(g_row_cluster));
   string s_swt = "";
   if(g_row_swing_time > 0)
      s_swt = IntegerToString((long)g_row_swing_time);
   string s_swp = "";
   if(g_row_swing_price > 0.0)
      s_swp = DoubleToString(g_row_swing_price, _Digits);
   string s_sh = "";
   if(g_row_ses_high > 0.0)
      s_sh = DoubleToString(g_row_ses_high, _Digits);
   string s_sl = "";
   if(g_row_ses_low > 0.0)
      s_sl = DoubleToString(g_row_ses_low, _Digits);
   string s_csym = "";
   if(g_chk_sym > 0)
      s_csym = IntegerToString((long)g_chk_sym);
   string s_clrn = "";
   if(g_chk_learned > 0)
      s_clrn = IntegerToString((long)g_chk_learned);
   r = r + s_ratio + "\t";
   r = r + s_cluster + "\t";
   r = r + EnumToString(InpDirectionRule) + "\t";
   r = r + s_swt + "\t";
   r = r + s_swp + "\t";
   r = r + s_sh + "\t";
   r = r + s_sl + "\t";
   r = r + s_csym + "\t";
   r = r + s_clrn + "\t";
   r = r + g_chk_text + "\t";
   r = r + g_r_stopspr + "\t";
   r = r + g_r_minact + "\t";
   r = r + g_r_tp + "\t";
   r = r + g_r_be + "\n";
   TxtWrite(g_sess_h, r);
   FileFlush(g_sess_h);
  }

// Writes the row (if one is open), ends the pending entry and the current instance.
void ResolveRow(const string action)
  {
   if(g_row_open)
      WriteSessionRow(action);
   g_row_open = false;
   g_pend = false;
   if(g_inst_on)
     {
      if(g_inst_close > g_done_close)
         g_done_close = g_inst_close;
      g_inst_on = false;
     }
  }

// deals of this EA only (symbol and magic); balance operations are not written
int WriteDeals()
  {
   if(!g_files_on)
      return 0;
   if(!HistorySelect(0, D'2100.01.01 00:00'))
     {
      Print("HistorySelect failed, error ", GetLastError());
      return -1;
     }
   int total = HistoryDealsTotal();
   int h = TxtOpenRewrite(g_dir + "\\deals.tsv");
   if(h == INVALID_HANDLE)
     {
      Print("cannot write deals.tsv, error ", GetLastError());
      return -1;
     }
   TxtWrite(h, DEALS_HEADER);
   int written = 0;
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
         continue;
      if(HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol)
         continue;
      if((ulong)HistoryDealGetInteger(tk, DEAL_MAGIC) != InpMagic)
         continue;
      string r = IntegerToString((long)tk) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_ORDER)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_POSITION_ID)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_TIME)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_TIME_MSC)) + "\t" +
                 Clean(HistoryDealGetString(tk, DEAL_SYMBOL)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_TYPE)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_ENTRY)) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_VOLUME), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_PRICE), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_COMMISSION), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_FEE), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_SWAP), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_PROFIT), 8) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_MAGIC)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_REASON)) + "\t" +
                 Clean(HistoryDealGetString(tk, DEAL_COMMENT)) + "\n";
      TxtWrite(h, r);
      written++;
     }
   FileFlush(h);
   FileClose(h);
   return written;
  }

void WriteRunInfo(const string stage)
  {
   if(!g_files_on)
      return;
   string s = "key\tvalue\n";
   s = s + KV("script_version", SCRIPT_VERSION);
   s = s + KV("written_by", stage);
   s = s + KV("symbol", _Symbol);
   s = s + KV("chart_period", EnumToString((ENUM_TIMEFRAMES)_Period));
   s = s + KVI("MQL_TESTER", (long)MQLInfoInteger(MQL_TESTER));
   s = s + KVI("MQL_OPTIMIZATION", (long)MQLInfoInteger(MQL_OPTIMIZATION));
   s = s + KVI("MQL_VISUAL_MODE", (long)MQLInfoInteger(MQL_VISUAL_MODE));
   s = s + KVI("TERMINAL_BUILD", (long)TerminalInfoInteger(TERMINAL_BUILD));
   s = s + KVI("account_trade_mode", AccountInfoInteger(ACCOUNT_TRADE_MODE));
   s = s + KV("account_currency", AccountInfoString(ACCOUNT_CURRENCY));
   s = s + KVI("account_leverage", AccountInfoInteger(ACCOUNT_LEVERAGE));
   long mm = AccountInfoInteger(ACCOUNT_MARGIN_MODE);
   s = s + KVI("account_margin_mode", mm);
   s = s + KV("account_margin_mode_text", EnumToString((ENUM_ACCOUNT_MARGIN_MODE)mm));
   s = s + KVI("symbol_digits", SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
   s = s + KVD("point", SymbolInfoDouble(_Symbol, SYMBOL_POINT));
   s = s + KVD("tick_size", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE));
   s = s + KVD("tick_value", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE));
   s = s + KVD("tick_value_profit", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_PROFIT));
   s = s + KVD("tick_value_loss", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS));
   s = s + KVD("contract_size", SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE));
   s = s + KVD("volume_min", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN));
   s = s + KVD("volume_step", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP));
   s = s + KVD("volume_max", SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   s = s + KVI("stops_level_points", SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL));
   long sm = SymbolInfoInteger(_Symbol, SYMBOL_SWAP_MODE);
   s = s + KVI("swap_mode", sm);
   s = s + KV("swap_mode_text", EnumToString((ENUM_SYMBOL_SWAP_MODE)sm));
   s = s + KVD("swap_long", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG));
   s = s + KVD("swap_short", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT));
   s = s + KVI("swap_rollover3days", SymbolInfoInteger(_Symbol, SYMBOL_SWAP_ROLLOVER3DAYS));
   long cm = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_CALC_MODE);
   s = s + KVI("calc_mode", cm);
   s = s + KV("calc_mode_text", EnumToString((ENUM_SYMBOL_CALC_MODE)cm));
   s = s + KVI("trade_exemode", SymbolInfoInteger(_Symbol, SYMBOL_TRADE_EXEMODE));
   s = s + KVI("filling_mode_flags", SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE));
   s = s + KV("filling_used", EnumToString(FillingMode()));
   s = s + KV("currency_base", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE));
   s = s + KV("currency_profit", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT));
   s = s + KV("currency_margin", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_MARGIN));
   s = s + KVI("sessions_seen", g_sessions_seen);
   s = s + KVI("signals_with_direction", g_signals);
   s = s + KVI("days_without_known_close", g_days_no_close);
   s = s + KVI("orders_sent", g_orders_sent);
   s = s + KVI("orders_failed", g_orders_failed);
   s = s + KVI("positions_opened", g_opened);
   s = s + KVI("positions_closed_by_ea", g_closed);
   s = s + KVI("risk_above_target_count", g_risk_above_target);
   s = s + KVI("risk_above_target_opened", g_risk_above_opened);
   s = s + KVI("skipped_risk_above_limit", g_risk_skipped);
   s = s + KVI("skipped_stop_below_min_spreads", g_tight_skipped);
   s = s + KVI("stops_widened", g_widened);
   s = s + KVI("breakeven_stops_set", g_be_set);
   s = s + KVI("stop_modifications_sent", g_sltp_sent);
   s = s + KVI("stop_modifications_failed", g_sltp_failed);
   s = s + KV("last_error", g_last_error);
   s = s + KVI("open_position_ticket", (long)FindPosition());
   s = s + KV("InpSpikeRule", EnumToString(InpSpikeRule));
   s = s + KVI("InpSpikeSearchFromMin", (long)InpSpikeSearchFromMin);
   s = s + KVI("InpSpikeSearchToMin", (long)InpSpikeSearchToMin);
   s = s + KVD("InpSpikeMinRatio", InpSpikeMinRatio);
   s = s + KVI("InpClusterMinutes", (long)InpClusterMinutes);
   s = s + KVI("InpSwingBars", (long)InpSwingBars);
   s = s + KV("InpEntryTiming", EnumToString(InpEntryTiming));
   s = s + KV("InpStopRule", EnumToString(InpStopRule));
   s = s + KV("InpExitRule", EnumToString(InpExitRule));
   s = s + KV("InpCloseSource", EnumToString(InpCloseSource));
   s = s + KV("InpCloseTimeHHMM", InpCloseTimeHHMM);
   s = s + KVI("InpBreakMinutes", (long)InpBreakMinutes);
   s = s + KVI("InpWindowMinutes", (long)InpWindowMinutes);
   s = s + KVI("InpLastEntryMinutes", (long)InpLastEntryMinutes);
   s = s + KVI("InpBaselineBars", (long)InpBaselineBars);
   s = s + KVD("InpSpikeMult", InpSpikeMult);
   s = s + KVI("InpBaselineSameSession", (long)InpBaselineSameSession);
   s = s + KVI("InpSpikeLookbackBars", (long)InpSpikeLookbackBars);
   s = s + KVD("InpMinBodyFraction", InpMinBodyFraction);
   s = s + KVI("InpMinSpikes", (long)InpMinSpikes);
   s = s + KV("InpDirectionRule", EnumToString(InpDirectionRule));
   s = s + KVI("InpFollow", (long)InpFollow);
   s = s + KVI("InpAllowLong", (long)InpAllowLong);
   s = s + KVI("InpAllowShort", (long)InpAllowShort);
   s = s + KVI("InpTradeOnFridays", (long)InpTradeOnFridays);
   s = s + KVI("InpMaxSpreadPoints", (long)InpMaxSpreadPoints);
   s = s + KVI("InpConfirmMinutes", (long)InpConfirmMinutes);
   s = s + KVI("InpEntryDelayMinutes", (long)InpEntryDelayMinutes);
   s = s + KVI("InpEntryWaitMinutes", (long)InpEntryWaitMinutes);
   s = s + KVI("InpStopBufferPoints", (long)InpStopBufferPoints);
   s = s + KVD("InpStopBufferAtrFrac", InpStopBufferAtrFrac);
   s = s + KVI("InpAtrDays", (long)InpAtrDays);
   s = s + KVD("InpStopAtrMult", InpStopAtrMult);
   s = s + KVI("InpStopPoints", (long)InpStopPoints);
   s = s + KVD("InpTakeProfitR", InpTakeProfitR);
   s = s + KVI("InpAtrStopUsesBuffer", (long)InpAtrStopUsesBuffer);
   s = s + KVD("InpTakeProfitAtrFrac", InpTakeProfitAtrFrac);
   s = s + KVD("InpMinStopSpreads", InpMinStopSpreads);
   s = s + KV("InpTightStopAction", EnumToString(InpTightStopAction));
   s = s + KVD("InpBreakEvenAtrFrac", InpBreakEvenAtrFrac);
   s = s + KVD("InpBreakEvenR", InpBreakEvenR);
   s = s + KVI("InpBreakEvenLockPoints", (long)InpBreakEvenLockPoints);
   s = s + KVI("InpExitMinutesAfterOpen", (long)InpExitMinutesAfterOpen);
   s = s + KVI("InpExitMinutesBeforeClose", (long)InpExitMinutesBeforeClose);
   s = s + KV("InpExitTimeHHMM", InpExitTimeHHMM);
   s = s + KVI("InpMaxHoldSessions", (long)InpMaxHoldSessions);
   s = s + KVD("InpFixedLots", InpFixedLots);
   s = s + KVD("InpRiskPercent", InpRiskPercent);
   s = s + KVD("InpMinRiskDistanceAtrFrac", InpMinRiskDistanceAtrFrac);
   s = s + KVD("InpMaxLots", InpMaxLots);
   s = s + KVD("InpMaxRiskOverrun", InpMaxRiskOverrun);
   s = s + KVI("InpMagic", (long)InpMagic);
   s = s + KVI("InpDeviation", (long)InpDeviation);
   s = s + KVD("start_balance", g_start_balance);
   s = s + KVD("end_balance", AccountInfoDouble(ACCOUNT_BALANCE));
   if(!TxtReplace(g_dir + "\\run_info.tsv", s))
      Print("cannot write run_info.tsv, error ", GetLastError());
  }

//+------------------------------------------------------------------+
//| entry                                                            |
//+------------------------------------------------------------------+
double NormalizeLots(const double want)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double v = want;
   if(vstep > 0.0)
      v = MathFloor(v / vstep + 0.000000001) * vstep;
   if(vmax > 0.0 && v > vmax)
      v = vmax;
   if(InpMaxLots > 0.0 && v > InpMaxLots)
     {
      v = InpMaxLots;
      if(vstep > 0.0)
         v = MathFloor(v / vstep + 0.000000001) * vstep;
     }
   if(v < vmin)
      v = vmin;
   return NormalizeDouble(v, 8);
  }

// the break-even rule as logged in sessions.tsv
string BreakEvenText()
  {
   if(InpBreakEvenAtrFrac <= 0.0 && InpBreakEvenR <= 0.0)
      return "none";
   string t = "";
   if(InpBreakEvenAtrFrac > 0.0)
      t = t + "atr" + DoubleToString(InpBreakEvenAtrFrac, 4);
   if(InpBreakEvenR > 0.0)
     {
      if(t != "")
         t = t + "+";
      t = t + "r" + DoubleToString(InpBreakEvenR, 4);
     }
   return t + ",lock" + IntegerToString((long)InpBreakEvenLockPoints);
  }

void TryEnter()
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return;
   if(tk.bid <= 0.0 || tk.ask <= 0.0)
      return;
   bool is_buy = (g_sess_dir > 0);

   // ENTRY_NEXT_OPEN: price must have moved in the trade direction since the session's first bar opened
   if(InpEntryTiming == ENTRY_NEXT_OPEN && InpConfirmMinutes > 0 && !g_confirm_done)
     {
      g_confirm_done = true;
      if(Sgn(tk.bid - g_sess_open) != g_sess_dir)
        {
         ResolveRow("skipped_not_confirmed");
         return;
        }
     }

   // spread check
   double spp = 0.0;
   if(_Point > 0.0)
      spp = MathRound((tk.ask - tk.bid) / _Point);
   if(InpMaxSpreadPoints > 0 && spp > (double)InpMaxSpreadPoints)
     {
      g_waiting_spread = true;
      return;
     }

   // daily ATR, only when a rule needs it
   double atr = 0.0;
   bool need_atr = (InpStopRule == STOP_ATR || InpStopBufferAtrFrac > 0.0 || InpMinRiskDistanceAtrFrac > 0.0 ||
                    InpBreakEvenAtrFrac > 0.0 || InpTakeProfitAtrFrac > 0.0);
   if(need_atr)
     {
      if(!ComputeAtr(atr))
        {
         Print("Skip: D1 history too short for ATR of ", IntegerToString(InpAtrDays), " days");
         ResolveRow("skipped_d1_history_too_short");
         return;
        }
      g_r_atr = DoubleToString(atr, 8);
     }

   double entry = tk.bid;
   if(is_buy)
      entry = tk.ask;
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0)
      ts = _Point;
   double minlvl = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;

   // stop: the reference level (or the distance from the entry) plus the buffers
   double buf = (double)InpStopBufferPoints * _Point + InpStopBufferAtrFrac * atr;
   double raw = 0.0;
   if(InpStopRule == STOP_ATR || InpStopRule == STOP_POINTS)
     {
      double dist = (double)InpStopPoints * _Point;
      if(InpStopRule == STOP_ATR)
         dist = InpStopAtrMult * atr;
      if(dist <= 0.0)
        {
         Print("Skip: stop distance not positive");
         ResolveRow("skipped_stop_distance_not_positive");
         return;
        }
      if(InpStopRule != STOP_ATR || InpAtrStopUsesBuffer)
         dist += buf;                     // STOP_ATR without the buffers: exactly InpStopAtrMult x ATR
      if(is_buy)
         raw = entry - dist;
      else
         raw = entry + dist;
     }
   else
     {
      double lvl = 0.0;
      if(InpStopRule == STOP_BEHIND_SPIKE_CANDLE)
        {
         if(is_buy)
            lvl = g_ref_spk_low;
         else
            lvl = g_ref_spk_high;
        }
      if(InpStopRule == STOP_BEHIND_WINDOW)
        {
         if(is_buy)
            lvl = g_ref_win_low;
         else
            lvl = g_ref_win_high;
        }
      if(InpStopRule == STOP_BEHIND_SESSION)
        {
         if(is_buy)
            lvl = g_ref_ses_low;
         else
            lvl = g_ref_ses_high;
        }
      if(InpStopRule == STOP_BEHIND_LAST_SWING)
         lvl = PickSwingLevel(is_buy, entry);
      if(lvl <= 0.0)
        {
         Print("Skip: no reference level for the stop");
         ResolveRow("skipped_stop_reference_missing");
         return;
        }
      if(is_buy)
         raw = lvl - buf;
      else
         raw = lvl + buf;
      // a long stop is hit by the bid, a short stop by the ask: the level must still be on the right side
      if((is_buy && raw >= tk.bid) || (!is_buy && raw <= tk.ask))
        {
         Print("Skip: price is already beyond the stop reference level");
         ResolveRow("skipped_stop_on_wrong_side");
         return;
        }
     }
   // stop price rounded away from the entry, widened if closer than the broker's minimum
   double sl = 0.0;
   if(is_buy)
     {
      sl = RoundTick(raw, -1);
      if(tk.bid - sl < minlvl)
         sl = RoundTick(tk.bid - minlvl - ts, -1);
     }
   else
     {
      sl = RoundTick(raw, 1);
      if(sl - tk.ask < minlvl)
         sl = RoundTick(tk.ask + minlvl + ts, 1);
     }
   if(sl <= 0.0)
     {
      Print("Skip: stop price not positive");
      ResolveRow("skipped_stop_distance_not_positive");
      return;
     }
   double eff = MathAbs(entry - sl);
   if(eff <= 0.0)
     {
      ResolveRow("skipped_stop_distance_not_positive");
      return;
     }

   // stop in spreads, and the minimum stop distance (InpMinStopSpreads)
   double spr = tk.ask - tk.bid;
   if(spr > 0.0)
      g_r_stopspr = DoubleToString(eff / spr, 4);
   if(InpMinStopSpreads > 0.0 && spr > 0.0 && eff < InpMinStopSpreads * spr - 0.000000001)
     {
      if(InpTightStopAction == TIGHT_SKIP)
        {
         g_tight_skipped++;
         g_r_minact = "skipped";
         Print("Skip: stop is ", DoubleToString(eff / spr, 2), " spreads from the entry, below the minimum of ",
               DoubleToString(InpMinStopSpreads, 2));
         ResolveRow("skipped_stop_below_min_spreads");
         return;
        }
      double wd = InpMinStopSpreads * spr;
      if(is_buy)
        {
         sl = RoundTick(entry - wd, -1);
         if(tk.bid - sl < minlvl)
            sl = RoundTick(tk.bid - minlvl - ts, -1);
        }
      else
        {
         sl = RoundTick(entry + wd, 1);
         if(sl - tk.ask < minlvl)
            sl = RoundTick(tk.ask + minlvl + ts, 1);
        }
      if(sl <= 0.0)
        {
         Print("Skip: stop price not positive");
         ResolveRow("skipped_stop_distance_not_positive");
         return;
        }
      eff = MathAbs(entry - sl);
      g_widened++;
      g_r_minact = "widened";
      g_r_stopspr = DoubleToString(eff / spr, 4);
     }

   // optional target: InpTakeProfitR x stop distance and / or InpTakeProfitAtrFrac x daily range, the nearer one
   double tp = 0.0;
   double tpd = 0.0;
   if(InpTakeProfitR > 0.0)
      tpd = InpTakeProfitR * eff;
   if(InpTakeProfitAtrFrac > 0.0)
     {
      double tpa = InpTakeProfitAtrFrac * atr;
      if(tpd <= 0.0 || tpa < tpd)
         tpd = tpa;
     }
   if(tpd > 0.0)
     {
      if(is_buy)
        {
         tp = RoundTick(entry + tpd, 1);
         if(tp - tk.bid < minlvl)
            tp = RoundTick(tk.bid + minlvl + ts, 1);
        }
      else
        {
         tp = RoundTick(entry - tpd, -1);
         if(tk.ask - tp < minlvl)
            tp = RoundTick(tk.ask - minlvl - ts, -1);
        }
      if(tp <= 0.0)
         tp = 0.0;
     }

   // sizing distance: the real stop distance, but at least InpMinRiskDistanceAtrFrac x daily ATR
   double sdist = eff;
   if(InpMinRiskDistanceAtrFrac > 0.0)
     {
      double mind = InpMinRiskDistanceAtrFrac * atr;
      if(sdist < mind)
         sdist = mind;
     }
   double sl_size = entry + sdist;
   if(is_buy)
      sl_size = entry - sdist;
   double pr = 0.0;
   bool okp = false;
   if(is_buy)
      okp = OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, entry, sl_size, pr);
   else
      okp = OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, 1.0, entry, sl_size, pr);
   double loss1 = -pr;

   // volume
   double lots = 0.0;
   bool below_min = false;
   if(InpFixedLots > 0.0)
      lots = NormalizeLots(InpFixedLots);
   else
     {
      if(!okp || loss1 <= 0.0)
        {
         Print("Skip: cannot compute the loss per lot, error ", GetLastError());
         ResolveRow("skipped_cannot_size");
         return;
        }
      double risk_money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
      double want = risk_money / loss1;
      double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
      if(InpMaxRiskOverrun > 0.0)
        {
         // loss of the smallest volume at the REAL stop (not at the larger sizing distance)
         double loss_real = loss1;
         if(sdist > eff)
           {
            double pr_real = 0.0;
            bool okr = false;
            if(is_buy)
               okr = OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, entry, sl, pr_real);
            else
               okr = OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, 1.0, entry, sl, pr_real);
            if(okr && -pr_real > 0.0)
               loss_real = -pr_real;
           }
         if(vmin * loss_real > InpMaxRiskOverrun * risk_money)
           {
            g_risk_skipped++;
            Print("Skip: the smallest volume ", DoubleToString(vmin, 8), " risks ", DoubleToString(vmin * loss_real, 2),
                  ", more than ", DoubleToString(InpMaxRiskOverrun, 2), " x the target risk ", DoubleToString(risk_money, 2));
            ResolveRow("skipped_risk_above_limit");
            return;
           }
        }
      lots = NormalizeLots(want);
      if(want < vmin)
        {
         below_min = true;
         g_risk_above_target++;
         Print("risk above target: minimum volume ", DoubleToString(vmin, 8), " risks ",
               DoubleToString(vmin * loss1, 2), " instead of ", DoubleToString(risk_money, 2));
        }
     }
   if(lots <= 0.0)
     {
      ResolveRow("skipped_cannot_size");
      return;
     }
   double planned = 0.0;
   if(okp && loss1 > 0.0)
      planned = lots * loss1;

   // margin
   double margin = 0.0;
   bool okm = false;
   if(is_buy)
      okm = OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, lots, entry, margin);
   else
      okm = OrderCalcMargin(ORDER_TYPE_SELL, _Symbol, lots, entry, margin);
   if(!okm)
     {
      Print("Skip: OrderCalcMargin failed, error ", GetLastError());
      ResolveRow("skipped_margin_calc_failed");
      return;
     }
   if(margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      Print("Skip: insufficient free margin, needed ", DoubleToString(margin, 2));
      ResolveRow("skipped_insufficient_margin");
      return;
     }
   Print("closevol plan: stop distance ", IntegerToString((long)MathRound(eff / _Point)), " points, sizing distance ",
         IntegerToString((long)MathRound(sdist / _Point)), " points, lots ", DoubleToString(lots, 8),
         ", planned risk ", DoubleToString(planned, 2));

   if(!EASend(is_buy, 0, lots, sl, tp, "closevol entry", false))
     {
      g_entry_fail++;
      if(g_entry_fail >= 3)
         ResolveRow("skipped_order_failed");
      return;
     }
   g_opened++;
   if(below_min)
      g_risk_above_opened++;
   g_pos_ticket = FindPosition();
   g_pos_later = 0;
   g_force_close = false;
   datetime et = TimeCurrent();
   if(InpEntryTiming == ENTRY_NEXT_OPEN)
      g_pos_exit_time = ExitTimeFor(et, g_sess_exit_tod);
   else
      g_pos_exit_time = 0;
   double fill = entry;
   if(g_pos_ticket != 0 && PositionSelectByTicket(g_pos_ticket))
      fill = PositionGetDouble(POSITION_PRICE_OPEN);
   g_r_stopdist = IntegerToString((long)MathRound(eff / _Point));
   g_r_sizedist = IntegerToString((long)MathRound(sdist / _Point));
   g_r_spread = IntegerToString((long)spp);
   g_r_lots = DoubleToString(lots, 8);
   g_r_risk = "";
   if(planned > 0.0)
      g_r_risk = DoubleToString(planned, 2);
   g_r_etime = IntegerToString((long)et);
   g_r_entry = DoubleToString(fill, _Digits);
   g_r_stop = DoubleToString(sl, _Digits);
   g_r_ticket = IntegerToString((long)g_pos_ticket);
   if(tp > 0.0)
      g_r_tp = DoubleToString(tp, _Digits);
   g_r_be = BreakEvenText();
   if(g_trk_on)
      FinishTracked(true);
   if(g_pos_ticket != 0)
      TrackStart(is_buy, g_pos_ticket, fill, sl, atr);
   if(is_buy)
      ResolveRow("enter_long");
   else
      ResolveRow("enter_short");
  }

void ProcessEntry()
  {
   if(!g_pend)
      return;
   datetime now = TimeCurrent();
   if(InpEntryTiming == ENTRY_NEXT_OPEN)
     {
      if(now < g_earliest)
         return;
      if(now > g_deadline)
        {
         if(g_waiting_spread)
            ResolveRow("skipped_spread_wait_timeout");
         else
            ResolveRow("skipped_entry_timeout");
         return;
        }
     }
   else
     {
      // never after the entry window: ENTRY_AFTER_FIRST_SPIKE only while the forming minute starts at or before
      // close - InpLastEntryMinutes; no entry at or after the close in any case
      bool late = (now >= g_inst_close);
      if(InpEntryTiming == ENTRY_AFTER_FIRST_SPIKE && g_last_m1 > g_inst_we)
         late = true;
      // ENTRY_AT_SESSION_END: no entry when the first tick came more than a minute after close - InpLastEntryMinutes
      if(InpEntryTiming == ENTRY_AT_SESSION_END && (long)now > (long)g_inst_we + 60)
         late = true;
      if(late)
        {
         if(g_waiting_spread)
            ResolveRow("skipped_spread_wait_timeout");
         else
            ResolveRow("skipped_entry_window_over");
         return;
        }
     }
   if(FindPosition() != 0)
     {
      if(!g_force_close)
         ResolveRow("skipped_position_open");
      return;
     }
   TryEnter();
  }

//+------------------------------------------------------------------+
//| decision: from the scan to a pending entry                       |
//+------------------------------------------------------------------+
// dir_raw = direction of the spike (before InpFollow), slot = the deciding spike candle in g_cd_*.
void ApplyDecision(const int dir_raw, const int slot)
  {
   int dir = dir_raw;
   if(!InpFollow)
      dir = -dir;
   g_sess_dir = dir;
   g_row_dir = dir;
   g_row_spk_time = g_cd_time[slot];
   g_row_spk_vol = g_cd_vol[slot];
   g_row_spk_ref = g_cd_ref[slot];
   g_ref_spk_low = g_cd_low[slot];
   g_ref_spk_high = g_cd_high[slot];
   g_ref_win_low = g_sc_win_low;
   g_ref_win_high = g_sc_win_high;
   g_ref_ses_low = g_sc_ses_low;
   g_ref_ses_high = g_sc_ses_high;
   g_signals++;
   if(dir > 0 && !InpAllowLong)
     {
      ResolveRow("skipped_long_not_allowed");
      return;
     }
   if(dir < 0 && !InpAllowShort)
     {
      ResolveRow("skipped_short_not_allowed");
      return;
     }
   g_pend = true;
   g_waiting_spread = false;
   g_entry_fail = 0;
  }

// ENTRY_AFTER_FIRST_SPIKE: t1 = the completed bar just seen (inside the window)
void EvalFirstSpike(const datetime t1)
  {
   string why = "";
   if(!ScanWindow(g_inst_ws, t1, g_inst_ss, why))
     {
      ResolveRow(why);
      return;
     }
   g_row_t2 = t1;
   if(g_cd_time[0] == 0)
      return;
   ApplyDecision(g_cd_sign[0], 0);
  }

// ENTRY_AT_WINDOW_END: called at the first new bar that opens at or after close - InpLastEntryMinutes
void DecideAtWindowEnd(const datetime t1)
  {
   if(t1 < g_inst_ws)
     {
      ResolveRow("skipped_no_bars_in_window");
      return;
     }
   if(t1 >= g_inst_we)
     {
      ResolveRow("skipped_no_bar_before_window_end");
      return;
     }
   string why = "";
   if(!ScanWindow(g_inst_ws, t1, g_inst_ss, why))
     {
      ResolveRow(why);
      return;
     }
   g_row_t2 = t1;
   int slot = -1;
   int dir = DirectionFromScan(slot);
   if(dir == 0)
     {
      ResolveRow("no_signal");
      return;
     }
   ApplyDecision(dir, slot);
  }

// ENTRY_AT_SESSION_END: called at the first new bar that opens at or after close - InpLastEntryMinutes
// (t1 = open time of the last completed bar). One decision per session close.
void DecideAtSessionEnd(const datetime t1)
  {
   datetime now = TimeCurrent();
   if((long)now > (long)g_inst_we + 60)
     {
      ResolveRow("skipped_no_tick_at_session_end");
      return;
     }
   g_row_t2 = t1;
   string why = "";
   int dir = 0;
   if(!ScanSpikePeak(g_inst_close, t1, why, dir))
     {
      ResolveRow(why);
      return;
     }
   ApplyDecision(dir, 0);
  }

//+------------------------------------------------------------------+
//| one instance per session close                                   |
//+------------------------------------------------------------------+
int NextCloseIndex()
  {
   for(int i = 0; i < g_ncl; i++)
     {
      if(g_cl[i] > g_done_close)
         return i;
     }
   return -1;
  }

void EnsureCloses(const datetime bt)
  {
   datetime ds = DayStart(bt);
   if(ds == g_clday)
      return;
   g_clday = ds;
   string why = "";
   g_ncl = CloseList(ds, g_cl, g_cs, why);
   g_cl_logged = false;
   if(g_ncl == 0 && why != "" && !g_inst_on)
     {
      g_days_no_close++;
      g_cl_logged = true;
      Print("No session close known for ", TimeToString(ds, TIME_DATE), ": ", why, " (no trade that day)");
      InitRow(bt, bt, bt, 0);
      ResolveRow("skipped_" + why);
     }
  }

// start of the watched period before the close c
datetime WindowStartFor(const datetime c)
  {
   if(InpEntryTiming == ENTRY_AT_SESSION_END)
      return (datetime)((long)c - (long)InpSpikeSearchFromMin * 60);
   return (datetime)((long)c - (long)InpWindowMinutes * 60);
  }

// the close i has passed: write what is still open, or a row for a window that never had a bar
void FinishInstance(const int i)
  {
   datetime c = g_cl[i];
   if(g_inst_on && g_inst_close == c)
     {
      string a = "no_signal";
      if(g_pend)
         a = "skipped_no_entry_before_close";
      else
        {
         if(InpEntryTiming == ENTRY_AT_WINDOW_END)
            a = "skipped_no_tick_at_window_end";
         if(InpEntryTiming == ENTRY_AT_SESSION_END)
            a = "skipped_no_tick_at_session_end";
        }
      ResolveRow(a);
     }
   else
     {
      g_inst_close = c;
      datetime ws = WindowStartFor(c);
      InitRow(ws, ws, ws, c);
      g_inst_on = true;
      ResolveRow("skipped_no_bars_in_window");
     }
   if(g_done_close < c)
      g_done_close = c;
  }

void FinishPassed(const datetime bt)
  {
   for(int guard = 0; guard < 16; guard++)
     {
      int i = NextCloseIndex();
      if(i < 0)
         return;
      if(bt < g_cl[i])
         return;
      FinishInstance(i);
     }
  }

void StartInstance(const int i)
  {
   datetime c = g_cl[i];
   g_inst_on = true;
   g_inst_close = c;
   g_inst_ws = WindowStartFor(c);
   g_inst_we = (datetime)((long)c - (long)InpLastEntryMinutes * 60);
   g_inst_ss = g_cs[i];
   g_last_eval = 0;
   g_pend = false;
   g_waiting_spread = false;
   g_entry_fail = 0;
   InitRow(g_inst_ws, g_inst_ws, g_inst_ws, c);
   // no entry at the last close before a weekend (the close at 24:00 of a Friday counts as Friday)
   if(!InpTradeOnFridays && DowOf((datetime)((long)c - 1)) == 5)
     {
      ResolveRow("skipped_friday");
      return;
     }
   bool need_ss = (InpSpikeRule == SPIKE_HIGHEST_OF_SESSION || InpStopRule == STOP_BEHIND_SESSION ||
                   (InpSpikeRule == SPIKE_MULT_OF_NORMAL && InpBaselineSameSession));
   if(InpEntryTiming == ENTRY_AT_SESSION_END)
      need_ss = false;                       // the scan finds the session start from the bars itself
   if(g_inst_ss <= 0 && need_ss)
     {
      datetime sf = 0;
      datetime pl = 0;
      datetime tref = iTime(_Symbol, PERIOD_M1, 1);
      if(tref > 0 && FindSessionAt(tref, sf, pl))
         g_inst_ss = sf;
     }
   if(g_inst_ss <= 0 && need_ss)
      ResolveRow("skipped_session_start_unknown");
  }

// Called on every new M1 bar for the entry timings that trade before the close.
// bt = open time of the forming bar, t1 = open time of the last completed bar (index 1).
void HandleCloseLogic(const datetime bt, const datetime t1)
  {
   FinishPassed(bt);
   EnsureCloses(bt);
   FinishPassed(bt);
   int i = NextCloseIndex();
   if(i < 0)
      return;
   datetime c = g_cl[i];
   datetime ws = WindowStartFor(c);
   datetime we = (datetime)((long)c - (long)InpLastEntryMinutes * 60);
   if(bt < ws)
      return;
   if(!g_inst_on || g_inst_close != c)
     {
      StartInstance(i);
      if(!g_inst_on)
         return;
     }
   if(g_pend)
      return;
   if(InpEntryTiming == ENTRY_AFTER_FIRST_SPIKE)
     {
      if(t1 >= ws && t1 < we && t1 != g_last_eval)
        {
         g_last_eval = t1;
         EvalFirstSpike(t1);
        }
      if(g_inst_on && !g_pend && bt >= we)
         ResolveRow("no_signal");
      return;
     }
   if(bt >= we)
     {
      if(InpEntryTiming == ENTRY_AT_SESSION_END)
         DecideAtSessionEnd(t1);
      else
         DecideAtWindowEnd(t1);
     }
  }

//+------------------------------------------------------------------+
//| ENTRY_NEXT_OPEN (behaviour of 1.0.0)                             |
//+------------------------------------------------------------------+
void StartSessionNextOpen(const datetime bt, const datetime prev)
  {
   // a row of the previous session that never got resolved
   if(g_row_open)
      ResolveRow("skipped_no_entry_before_next_session");
   g_session_no++;
   g_sess_exit_tod = ExitTod(prev);
   g_sess_open = iOpen(_Symbol, PERIOD_M1, 0);
   g_pend = false;
   g_confirm_done = false;
   g_waiting_spread = false;
   g_entry_fail = 0;
   g_sess_dir = 0;
   datetime ws = (datetime)((long)prev - (long)(InpWindowMinutes - 1) * 60);
   InitRow(bt, prev, ws, 0);
   datetime sf = 0;
   datetime pl = 0;
   datetime ss = 0;
   if(FindSessionAt(prev, sf, pl))
      ss = sf;
   string why = "";
   if(!ScanWindow(ws, prev, ss, why))
     {
      ResolveRow(why);
      return;
     }
   int slot = -1;
   int dir = DirectionFromScan(slot);
   if(dir == 0)
     {
      ResolveRow("no_signal");
      return;
     }
   ApplyDecision(dir, slot);
   if(!g_pend)
      return;
   long wait_min = (long)InpEntryDelayMinutes;
   if(InpConfirmMinutes > 0)
      wait_min = (long)InpConfirmMinutes;
   g_earliest = (datetime)((long)bt + wait_min * 60);
   g_deadline = (datetime)((long)g_earliest + (long)InpEntryWaitMinutes * 60);
  }

//+------------------------------------------------------------------+
//| session start (a gap of at least InpBreakMinutes between M1 bars)|
//+------------------------------------------------------------------+
void OnSessionStart(const datetime bt, const datetime prev)
  {
   g_sessions_seen++;
   g_learned_tod = TodOf((datetime)((long)prev + 60));
   CheckPreviousClose(prev);
   if(InpCloseSource == CLOSE_LEARNED)
      g_clday = 0;

   // a position of an earlier session: exit time inside this session, or the last safety exit
   ulong pt = FindPosition();
   if(pt != 0 && pt == g_pos_ticket)
     {
      g_pos_later++;
      if(InpEntryTiming != ENTRY_NEXT_OPEN && g_pos_later == 1)
        {
         datetime ex = ExitTimeForSession(bt, prev);
         if(ex == 0)
           {
            ex = bt;
            g_last_error = "exit time not known (no session close for the day), position closed at the session start";
            Print(g_last_error);
           }
         g_pos_exit_time = ex;
        }
      if(g_pos_later >= InpMaxHoldSessions)
         g_force_close = true;
     }
   if(MQLInfoInteger(MQL_TESTER) == 0)
      WriteDeals();
   if(InpEntryTiming == ENTRY_NEXT_OPEN)
      StartSessionNextOpen(bt, prev);
  }

void HandleNewM1(const datetime bt)
  {
   datetime prev = iTime(_Symbol, PERIOD_M1, 1);
   if(prev == 0)
      return;
   TrackBar();
   long gap = (long)(bt - prev);
   if(gap >= (long)InpBreakMinutes * 60)
      OnSessionStart(bt, prev);
   if(InpEntryTiming != ENTRY_NEXT_OPEN)
      HandleCloseLogic(bt, prev);
  }

//+------------------------------------------------------------------+
//| event handlers                                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(!TradingAllowed())
     {
      Alert("Mt5BotCloseVolume runs only in the Strategy Tester or on a DEMO account. This is not one. Stopping.");
      return INIT_FAILED;
     }
   if(InpBreakMinutes < 1 || InpWindowMinutes < 2 || InpLastEntryMinutes < 1 || InpBaselineBars < 2 ||
      InpSpikeLookbackBars < 2 || InpMinSpikes < 1 || InpAtrDays < 1 || InpEntryWaitMinutes < 1 ||
      InpMaxHoldSessions < 1 || InpConfirmMinutes < 0 || InpEntryDelayMinutes < 0 || InpExitMinutesAfterOpen < 0 ||
      InpExitMinutesBeforeClose < 0 || InpStopPoints < 0 || InpStopBufferPoints < 0)
     {
      Alert("An integer input is out of range (see the Inputs tab). Stopping.");
      return INIT_FAILED;
     }
   if((InpEntryTiming == ENTRY_AFTER_FIRST_SPIKE || InpEntryTiming == ENTRY_AT_WINDOW_END) &&
      InpLastEntryMinutes >= InpWindowMinutes)
     {
      Alert("InpLastEntryMinutes must be smaller than InpWindowMinutes. Stopping.");
      return INIT_FAILED;
     }
   if(InpSpikeSearchToMin < 1 || InpSpikeSearchFromMin <= InpSpikeSearchToMin || InpClusterMinutes < 1 ||
      InpSwingBars < 1 || InpSpikeMinRatio < 0.0)
     {
      Alert("A spike, cluster or swing input is out of range (see the Inputs tab). Stopping.");
      return INIT_FAILED;
     }
   bool peak_rule = (InpSpikeRule == SPIKE_PEAK_BEFORE_CLOSE);
   bool new_timing = (InpEntryTiming == ENTRY_AT_SESSION_END);
   bool new_dir = (InpDirectionRule == DIR_SPIKE_CLUSTER || InpDirectionRule == DIR_SPIKE_CANDLE ||
                   InpDirectionRule == DIR_SPIKE_HELD);
   if(peak_rule != new_timing)
     {
      Alert("SPIKE_PEAK_BEFORE_CLOSE and ENTRY_AT_SESSION_END belong together: use both or neither. Stopping.");
      return INIT_FAILED;
     }
   if(new_dir != new_timing)
     {
      Alert("DIR_SPIKE_CLUSTER, DIR_SPIKE_CANDLE and DIR_SPIKE_HELD go with ENTRY_AT_SESSION_END; the other direction rules go with the other entry timings. Stopping.");
      return INIT_FAILED;
     }
   if(InpStopRule == STOP_BEHIND_LAST_SWING && !new_timing)
     {
      Alert("STOP_BEHIND_LAST_SWING needs ENTRY_AT_SESSION_END. Stopping.");
      return INIT_FAILED;
     }
   if(new_timing && InpSpikeSearchToMin < InpLastEntryMinutes + InpClusterMinutes + 1)
     {
      Alert("InpSpikeSearchToMin must be larger than InpLastEntryMinutes + InpClusterMinutes (the cluster must be complete at the entry). Stopping.");
      return INIT_FAILED;
     }
   if(new_timing && InpDirectionRule == DIR_SPIKE_HELD && InpLastEntryMinutes > 2)
     {
      Alert("DIR_SPIKE_HELD needs InpLastEntryMinutes of 2 or less (the bar 3 minutes before the close must be complete). Stopping.");
      return INIT_FAILED;
     }
   if(InpSpikeMult <= 0.0 || InpTakeProfitR < 0.0 || InpFixedLots < 0.0 || InpRiskPercent < 0.0 || InpStopAtrMult < 0.0 ||
      InpStopBufferAtrFrac < 0.0 || InpMinRiskDistanceAtrFrac < 0.0 || InpMaxLots < 0.0 ||
      InpMinBodyFraction < 0.0 || InpMinBodyFraction > 1.0)
     {
      Alert("A decimal input is out of range (see the Inputs tab). Stopping.");
      return INIT_FAILED;
     }
   if(InpMinStopSpreads < 0.0 || InpBreakEvenAtrFrac < 0.0 || InpBreakEvenR < 0.0 || InpBreakEvenLockPoints < 0 ||
      InpTakeProfitAtrFrac < 0.0 || InpMaxRiskOverrun < 0.0 || (InpMaxRiskOverrun > 0.0 && InpMaxRiskOverrun < 1.0))
     {
      Alert("A 1.3.0 input is out of range: negative values are not allowed, and InpMaxRiskOverrun must be 0 (off) or at least 1. Stopping.");
      return INIT_FAILED;
     }
   if(InpStopRule == STOP_ATR && InpStopAtrMult <= 0.0)
     {
      Alert("STOP_ATR needs InpStopAtrMult > 0. Stopping.");
      return INIT_FAILED;
     }
   if(InpStopRule == STOP_POINTS && InpStopPoints <= 0)
     {
      Alert("STOP_POINTS needs InpStopPoints > 0. Stopping.");
      return INIT_FAILED;
     }
   if(InpEntryTiming == ENTRY_NEXT_OPEN &&
      (InpStopRule == STOP_BEHIND_SPIKE_CANDLE || InpStopRule == STOP_BEHIND_WINDOW || InpStopRule == STOP_BEHIND_SESSION ||
       InpStopRule == STOP_BEHIND_LAST_SWING))
     {
      Alert("ENTRY_NEXT_OPEN needs InpStopRule STOP_ATR or STOP_POINTS (the candles belong to the day before). Stopping.");
      return INIT_FAILED;
     }
   if(InpFixedLots <= 0.0 && InpRiskPercent <= 0.0)
     {
      Alert("Volume is not defined: set InpFixedLots > 0 or InpRiskPercent > 0. Stopping.");
      return INIT_FAILED;
     }
   g_exit_override = -1;
   g_exit_fixed_tod = -1;
   if(StringLen(InpExitTimeHHMM) > 0)
     {
      int tod = 0;
      if(!ParseHHMM(InpExitTimeHHMM, tod))
        {
         Alert("InpExitTimeHHMM must be empty or HH:MM, for example 18:25. Stopping.");
         return INIT_FAILED;
        }
      g_exit_fixed_tod = tod;
      if(InpEntryTiming == ENTRY_NEXT_OPEN)
         g_exit_override = tod;
     }
   if(InpEntryTiming != ENTRY_NEXT_OPEN && InpExitRule == EXIT_FIXED_TIME && g_exit_fixed_tod < 0)
     {
      Alert("EXIT_FIXED_TIME needs InpExitTimeHHMM as HH:MM, for example 16:30. Stopping.");
      return INIT_FAILED;
     }
   g_close_fixed_tod = -1;
   if(InpCloseSource == CLOSE_FIXED_HHMM)
     {
      int ctod = 0;
      if(!ParseHHMM(InpCloseTimeHHMM, ctod))
        {
         Alert("CLOSE_FIXED_HHMM needs InpCloseTimeHHMM as HH:MM, for example 18:30. Stopping.");
         return INIT_FAILED;
        }
      g_close_fixed_tod = ctod;
     }
   if(InpEntryTiming != ENTRY_NEXT_OPEN && InpMaxHoldSessions < 2)
      Print("WARNING: InpMaxHoldSessions = 1 closes the position at the start of the next session, before the exit rule can act.");

   g_start_balance = AccountInfoDouble(ACCOUNT_BALANCE);
   g_files_on = (MQLInfoInteger(MQL_OPTIMIZATION) == 0);
   g_dir = OUT_DIR + "\\" + SafeName(_Symbol);

   if(g_files_on)
     {
      string rel = g_dir + "\\sessions.tsv";
      bool tester = (MQLInfoInteger(MQL_TESTER) != 0);
      if(!tester && FileIsExist(rel, FILE_COMMON))
         g_sess_h = TxtOpenAppend(rel);
      else
        {
         g_sess_h = TxtOpenRewrite(rel);
         if(g_sess_h != INVALID_HANDLE)
           {
            TxtWrite(g_sess_h, SESSIONS_HEADER);
            FileFlush(g_sess_h);
           }
        }
      if(g_sess_h == INVALID_HANDLE)
        {
         Alert("Cannot create ", rel, " in Common\\Files, error ", GetLastError());
         return INIT_FAILED;
        }
      string prel = g_dir + "\\positions.tsv";
      if(!tester && FileIsExist(prel, FILE_COMMON))
         g_pos_h = TxtOpenAppend(prel);
      else
        {
         g_pos_h = TxtOpenRewrite(prel);
         if(g_pos_h != INVALID_HANDLE)
           {
            TxtWrite(g_pos_h, POSITIONS_HEADER);
            FileFlush(g_pos_h);
           }
        }
      if(g_pos_h == INVALID_HANDLE)
        {
         Alert("Cannot create ", prel, " in Common\\Files, error ", GetLastError());
         return INIT_FAILED;
        }
      // placeholders so the files exist even if the test is stopped early
      if(tester && !TxtReplace(g_dir + "\\deals.tsv", DEALS_HEADER))
         Print("cannot create deals.tsv, error ", GetLastError());
      WriteRunInfo("OnInit");
     }

   // restart recovery (demo): an open position of this EA is picked up and its exit is recomputed
   ulong pt = FindPosition();
   if(pt != 0)
      RecoverPosition(pt);

   Print(SCRIPT_VERSION, " started on ", _Symbol, ", output ", g_dir);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   datetime bt = iTime(_Symbol, PERIOD_M1, 0);
   if(bt == 0)
      return;
   if(bt != g_last_m1)
     {
      g_last_m1 = bt;
      HandleNewM1(bt);
     }
   ManagePosition();
   ProcessEntry();
  }

double OnTester()
  {
   if(g_row_open)
      ResolveRow("unresolved_at_end");
   if(g_files_on)
     {
      WriteDeals();
      WriteRunInfo("OnTester");
     }
   double trades = TesterStatistics(STAT_TRADES);
   if(trades < 30.0)
      return 0.0;
   return TesterStatistics(STAT_PROFIT_FACTOR);
  }

void OnDeinit(const int reason)
  {
   if(g_row_open)
      ResolveRow("unresolved_at_end");
   if(g_sess_h != INVALID_HANDLE)
     {
      FileFlush(g_sess_h);
      FileClose(g_sess_h);
      g_sess_h = INVALID_HANDLE;
     }
   if(g_trk_on)
      FinishTracked(true);
   if(g_pos_h != INVALID_HANDLE)
     {
      FileFlush(g_pos_h);
      FileClose(g_pos_h);
      g_pos_h = INVALID_HANDLE;
     }
   if(!g_files_on)
      return;
   WriteDeals();
   WriteRunInfo("OnDeinit");
  }
//+------------------------------------------------------------------+
