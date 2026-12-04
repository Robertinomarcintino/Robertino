//+------------------------------------------------------------------+
//| Mt5BotCloseVolume.mq5                                            |
//| Expert Advisor: late-session volume spike -> next session trade. |
//|                                                                  |
//| SAFETY (not overridable): OnInit fails unless the program runs  |
//| in the Strategy Tester or on a DEMO / CONTEST account. The only  |
//| function that calls the order function (EASend) checks the same |
//| again. It never trades a real account.                           |
//|                                                                  |
//| All bar logic uses PERIOD_M1 whatever the chart period is.       |
//| Volume = tick volume. Times are server times (raw epoch seconds).|
//|                                                                  |
//| Rule (see README.md in this folder for the full text):           |
//|  1. A new session starts at a new M1 bar whose open time is at   |
//|     least InpBreakMinutes after the previous existing M1 bar     |
//|     (prev). prev is the last bar of the previous session.        |
//|  2. Signal from COMPLETED bars: window = last InpWindowMinutes   |
//|     minutes up to prev; baseline = median tick volume of the     |
//|     InpBaselineBars bars before the window; spike bar = window   |
//|     bar with volume >= InpSpikeMult * baseline; direction by     |
//|     InpDirectionRule; InpFollow false trades against it.         |
//|  3. Entry at market in the new session (optionally delayed /     |
//|     confirmed / spread-checked), one position per symbol+magic.  |
//|  4. Stop = InpStopAtrMult * ATR(InpAtrDays completed D1 bars),   |
//|     or InpStopPoints points. Optional take profit in R.          |
//|  5. Exit at (time of day of prev) - InpExitMinutesBeforeClose,   |
//|     or by stop / target, or at the first tick of a later session |
//|     when InpMaxHoldSessions is reached.                          |
//|                                                                  |
//| Output (Common\Files, tab separated, UTF-8, LF):                 |
//|   mt5bot_closevol\<symbol>\sessions.tsv, deals.tsv, run_info.tsv |
//| No files are written in optimisation passes.                     |
//+------------------------------------------------------------------+
#property copyright   "mt5bot"
#property version     "1.00"
#property description "Close-volume spike EA. Strategy Tester or demo account only. Never trades a real account."

#define SCRIPT_VERSION  "Mt5BotCloseVolume 1.0.0"
#define OUT_DIR         "mt5bot_closevol"
#define RC_DONE         10009
#define RC_DONE_PARTIAL 10010

#define SESSIONS_HEADER "new_session_bar_time\tprev_last_bar_time\tgap_minutes\tn_window_bars\tbaseline_median\tn_spikes\tmax_rel_volume\tspike_net_signed_volume\tbiggest_spike_sign\twindow_move_points\tdirection\taction\td1_atr\tstop_distance_points\tspread_points_at_entry\tlots\tentry_price\tstop_price\tposition_ticket\n"
#define DEALS_HEADER    "ticket\torder\tposition_id\ttime\ttime_msc\tsymbol\ttype\tentry\tvolume\tprice\tcommission\tfee\tswap\tprofit\tmagic\treason\tcomment\n"

enum ENUM_DIR_RULE
  {
   DIR_SPIKE_NET     = 0,   // sign of sum(volume * sign(close-open)) over spike bars
   DIR_BIGGEST_SPIKE = 1,   // sign(close-open) of the highest-volume spike bar
   DIR_WINDOW_MOVE   = 2    // sign(close of last window bar - open of first window bar)
  };

//--- inputs --------------------------------------------------------
input int            InpBreakMinutes           = 45;      // Gap (minutes) between M1 bars that starts a new session
input int            InpWindowMinutes          = 15;      // Signal window: last N minutes of the previous session
input int            InpBaselineBars           = 240;     // Baseline: median tick volume of N M1 bars before the window
input double         InpSpikeMult              = 3.0;     // Spike bar: tick volume >= this x baseline
input int            InpMinSpikes              = 1;       // Minimum number of spike bars
input ENUM_DIR_RULE  InpDirectionRule          = DIR_SPIKE_NET; // How the direction is derived
input bool           InpFollow                 = true;    // true: trade with the signal, false: against it
input bool           InpAllowLong              = true;    // Allow long trades
input bool           InpAllowShort             = true;    // Allow short trades
input bool           InpBaselineSameSession    = true;    // Baseline bars must belong to the same session as the window
input int            InpConfirmMinutes         = 0;       // 0 = enter at once; k>0 = wait k minutes and require price move in trade direction
input int            InpEntryDelayMinutes      = 0;       // Wait this many minutes after the first bar (used only when InpConfirmMinutes = 0)
input int            InpMaxSpreadPoints        = 0;       // 0 = no check; else wait while spread (points) is above this
input int            InpEntryWaitMinutes       = 30;      // Give up entering after this many minutes of waiting
input double         InpStopAtrMult            = 0.5;     // Stop distance = this x ATR of completed D1 bars
input int            InpAtrDays                = 14;      // Number of completed D1 bars for the ATR
input int            InpStopPoints             = 0;       // If > 0: stop distance in points instead of ATR
input double         InpTakeProfitR            = 0.0;     // 0 = no target; else target = this x stop distance
input int            InpExitMinutesBeforeClose = 5;       // Exit this many minutes before the previous session's last-bar time of day
input string         InpExitTimeHHMM           = "";      // "" = automatic; "HH:MM" server time overrides
input int            InpMaxHoldSessions        = 1;       // A position still open when this many later sessions have started is closed
input double         InpFixedLots              = 0.0;     // > 0: fixed volume; 0: risk based
input double         InpRiskPercent            = 0.5;     // Risk in percent of account balance at the stop
input ulong          InpMagic                  = 20261204; // Magic number
input int            InpDeviation              = 20;      // Max deviation in points (ignored by market execution)

//--- global state --------------------------------------------------
string    g_dir = "";
bool      g_files_on = false;
int       g_sess_h = INVALID_HANDLE;
uchar     g_ubuf[];
int       g_exit_override = -1;          // seconds since midnight, -1 = automatic
datetime  g_last_m1 = 0;

//--- current session
datetime  g_sess_start = 0;
datetime  g_sess_prev = 0;
int       g_sess_exit_tod = 0;
int       g_sess_dir = 0;                // trade direction after InpFollow
double    g_sess_open = 0.0;             // open of the session's first M1 bar
long      g_session_no = 0;
bool      g_pend = false;                // entry pending for the current session
bool      g_row_open = false;            // a sessions.tsv row is still unwritten
datetime  g_earliest = 0;
datetime  g_deadline = 0;
bool      g_confirm_done = false;
bool      g_waiting_spread = false;
int       g_entry_fail = 0;

//--- session row (strings are filled when known)
string    g_row_prefix = "";
string    g_r_atr = "";
string    g_r_stopdist = "";
string    g_r_spread = "";
string    g_r_lots = "";
string    g_r_entry = "";
string    g_r_stop = "";
string    g_r_ticket = "";

//--- signal results
int       g_sig_nwin = 0;
double    g_sig_base = 0.0;
int       g_sig_nspk = 0;
double    g_sig_maxrel = 0.0;
long      g_sig_net = 0;
int       g_sig_bigsign = 0;
double    g_sig_move = 0.0;
int       g_sig_dir = 0;                 // direction by InpDirectionRule, before InpFollow

//--- position state
ulong     g_pos_ticket = 0;
datetime  g_pos_exit_time = 0;
int       g_pos_later = 0;
bool      g_force_close = false;
datetime  g_last_close_try = 0;
datetime  g_recover_bar = 0;
int       g_recover_tries = 0;

//--- counters
long      g_sessions_seen = 0;
long      g_signals = 0;
long      g_orders_sent = 0;
long      g_orders_failed = 0;
long      g_opened = 0;
long      g_closed = 0;
long      g_risk_above_target = 0;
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

// next moment after entry_time whose time of day is exit_tod
datetime ExitTimeFor(const datetime entry_time, const int exit_tod)
  {
   long cand = (long)entry_time - ((long)entry_time % 86400) + (long)exit_tod;
   if(cand <= (long)entry_time)
      cand += 86400;
   return (datetime)cand;
  }

// exit time of day (seconds) for a session whose previous session ended with the bar prev_last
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

// position_ticket = 0: open a new position (with stop / target when > 0).
// Otherwise close that position by sending the opposite deal with request.position = ticket.
bool EASend(const bool is_buy, const ulong position_ticket, const double volume,
            const double price_sl, const double price_tp, const string cmt)
  {
   if(!TradingAllowed())
     {
      Print("EASend refused: not in the Strategy Tester and not a demo or contest account");
      return false;
     }
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
     {
      g_orders_failed++;
      g_last_error = "SymbolInfoTick failed, error " + IntegerToString(GetLastError());
      Print(g_last_error);
      return false;
     }
   MqlTradeRequest req = {};
   MqlTradeResult  res = {};
   req.action       = TRADE_ACTION_DEAL;
   req.symbol       = _Symbol;
   req.volume       = volume;
   req.magic        = InpMagic;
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
   ResetLastError();
   bool sent = OrderSend(req, res);
   int rc = (int)res.retcode;
   if(!sent || (rc != RC_DONE && rc != RC_DONE_PARTIAL))
     {
      g_orders_failed++;
      g_last_error = "OrderSend failed: sent=" + IntegerToString((long)sent) + " retcode=" + IntegerToString(rc) +
                     " lasterror=" + IntegerToString(GetLastError()) + " comment=" + res.comment;
      Print(g_last_error);
      return false;
     }
   if(rc == RC_DONE_PARTIAL)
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
   return EASend(close_with_buy, ticket, vol, 0.0, 0.0, "closevol exit");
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

// Restart recovery: entry time comes from the position itself; the exit time of day and the number of
// later sessions are recomputed from the M1 history. One try per M1 bar; after 5 failures a fallback is used.
void RecoverPosition(const ulong pt)
  {
   if(g_recover_bar == g_last_m1 && g_recover_tries > 0)
      return;
   g_recover_bar = g_last_m1;
   g_recover_tries++;
   if(!PositionSelectByTicket(pt))
      return;
   datetime et = (datetime)PositionGetInteger(POSITION_TIME);
   datetime sf = 0;
   datetime pl = 0;
   bool found = FindSessionAt(et, sf, pl);
   if(found)
     {
      int tod = ExitTod(pl);
      g_pos_exit_time = ExitTimeFor(et, tod);
      g_pos_later = CountSessionStarts(et, TimeCurrent());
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

void ManagePosition()
  {
   ulong pt = FindPosition();
   if(pt == 0)
     {
      g_pos_ticket = 0;
      g_force_close = false;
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
//| signal (rules 1 and 2): completed bars only                      |
//+------------------------------------------------------------------+
// Fills the g_sig_* globals. Returns true when a signal with a direction exists.
// why = "no_signal" or "skipped_<reason>" when false.
bool ComputeSignal(const datetime prev, string &why)
  {
   g_sig_nwin = 0;
   g_sig_base = 0.0;
   g_sig_nspk = 0;
   g_sig_maxrel = 0.0;
   g_sig_net = 0;
   g_sig_bigsign = 0;
   g_sig_move = 0.0;
   g_sig_dir = 0;
   why = "no_signal";
   long brk = (long)InpBreakMinutes * 60;
   datetime t_from = (datetime)((long)prev - (long)(InpWindowMinutes + InpBaselineBars) * 480);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   ResetLastError();
   int n = CopyRates(_Symbol, PERIOD_M1, t_from, prev, r);
   if(n <= 0)
     {
      why = "skipped_no_m1_history";
      return false;
     }
   int last = n - 1;
   if(r[last].time != prev)
     {
      why = "skipped_prev_bar_missing";
      return false;
     }

   // window: bars with time > prev - InpWindowMinutes*60, contiguous (no session break) back from prev
   datetime wstart = (datetime)((long)prev - (long)InpWindowMinutes * 60);
   int first = last;
   while(first > 0)
     {
      if(r[first - 1].time <= wstart)
         break;
      if((long)(r[first].time - r[first - 1].time) >= brk)
         break;
      first--;
     }
   g_sig_nwin = last - first + 1;

   // baseline: the InpBaselineBars bars immediately before the window
   double v[];
   ArrayResize(v, InpBaselineBars);
   int cnt = 0;
   int j = first - 1;
   while(j >= 0 && cnt < InpBaselineBars)
     {
      if(InpBaselineSameSession && (long)(r[j + 1].time - r[j].time) >= brk)
         break;
      v[cnt] = (double)r[j].tick_volume;
      cnt++;
      j--;
     }
   if((double)cnt < (double)InpBaselineBars / 2.0)
      return false;
   ArrayResize(v, cnt);
   ArraySort(v);
   double base = 0.0;
   if((cnt % 2) == 1)
      base = v[cnt / 2];
   else
      base = (v[cnt / 2 - 1] + v[cnt / 2]) / 2.0;
   g_sig_base = base;
   if(_Point > 0.0)
      g_sig_move = (r[last].close - r[first].open) / _Point;
   if(base <= 0.0)
      return false;

   long big_vol = 0;
   for(int k = first; k <= last; k++)
     {
      long vol = r[k].tick_volume;
      double rel = (double)vol / base;
      if(rel > g_sig_maxrel)
         g_sig_maxrel = rel;
      if((double)vol >= InpSpikeMult * base)
        {
         int s = Sgn(r[k].close - r[k].open);
         g_sig_nspk++;
         g_sig_net += vol * (long)s;
         if(vol > big_vol)
           {
            big_vol = vol;
            g_sig_bigsign = s;
           }
        }
     }
   if(g_sig_nspk < InpMinSpikes)
      return false;

   int dir = 0;
   if(InpDirectionRule == DIR_SPIKE_NET)
      dir = Sgn((double)g_sig_net);
   if(InpDirectionRule == DIR_BIGGEST_SPIKE)
      dir = g_sig_bigsign;
   if(InpDirectionRule == DIR_WINDOW_MOVE)
      dir = Sgn(r[last].close - r[first].open);
   if(dir == 0)
      return false;
   g_sig_dir = dir;
   return true;
  }

//+------------------------------------------------------------------+
//| logging                                                          |
//+------------------------------------------------------------------+
void WriteSessionRow(const string action)
  {
   if(g_sess_h == INVALID_HANDLE)
      return;
   string r = g_row_prefix + action + "\t" + g_r_atr + "\t" + g_r_stopdist + "\t" + g_r_spread + "\t" +
              g_r_lots + "\t" + g_r_entry + "\t" + g_r_stop + "\t" + g_r_ticket + "\n";
   TxtWrite(g_sess_h, r);
   FileFlush(g_sess_h);
  }

void ResolveRow(const string action)
  {
   if(g_row_open)
      WriteSessionRow(action);
   g_row_open = false;
   g_pend = false;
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
   s = s + KVI("orders_sent", g_orders_sent);
   s = s + KVI("orders_failed", g_orders_failed);
   s = s + KVI("positions_opened", g_opened);
   s = s + KVI("positions_closed_by_ea", g_closed);
   s = s + KVI("risk_above_target_count", g_risk_above_target);
   s = s + KV("last_error", g_last_error);
   s = s + KVI("open_position_ticket", (long)FindPosition());
   s = s + KVI("InpBreakMinutes", (long)InpBreakMinutes);
   s = s + KVI("InpWindowMinutes", (long)InpWindowMinutes);
   s = s + KVI("InpBaselineBars", (long)InpBaselineBars);
   s = s + KVD("InpSpikeMult", InpSpikeMult);
   s = s + KVI("InpMinSpikes", (long)InpMinSpikes);
   s = s + KV("InpDirectionRule", EnumToString(InpDirectionRule));
   s = s + KVI("InpFollow", (long)InpFollow);
   s = s + KVI("InpAllowLong", (long)InpAllowLong);
   s = s + KVI("InpAllowShort", (long)InpAllowShort);
   s = s + KVI("InpBaselineSameSession", (long)InpBaselineSameSession);
   s = s + KVI("InpConfirmMinutes", (long)InpConfirmMinutes);
   s = s + KVI("InpEntryDelayMinutes", (long)InpEntryDelayMinutes);
   s = s + KVI("InpMaxSpreadPoints", (long)InpMaxSpreadPoints);
   s = s + KVI("InpEntryWaitMinutes", (long)InpEntryWaitMinutes);
   s = s + KVD("InpStopAtrMult", InpStopAtrMult);
   s = s + KVI("InpAtrDays", (long)InpAtrDays);
   s = s + KVI("InpStopPoints", (long)InpStopPoints);
   s = s + KVD("InpTakeProfitR", InpTakeProfitR);
   s = s + KVI("InpExitMinutesBeforeClose", (long)InpExitMinutesBeforeClose);
   s = s + KV("InpExitTimeHHMM", InpExitTimeHHMM);
   s = s + KVI("InpMaxHoldSessions", (long)InpMaxHoldSessions);
   s = s + KVD("InpFixedLots", InpFixedLots);
   s = s + KVD("InpRiskPercent", InpRiskPercent);
   s = s + KVI("InpMagic", (long)InpMagic);
   s = s + KVI("InpDeviation", (long)InpDeviation);
   s = s + KVD("start_balance", g_start_balance);
   s = s + KVD("end_balance", AccountInfoDouble(ACCOUNT_BALANCE));
   if(!TxtReplace(g_dir + "\\run_info.tsv", s))
      Print("cannot write run_info.tsv, error ", GetLastError());
  }

//+------------------------------------------------------------------+
//| entry (rules 3 to 7)                                             |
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
   if(v < vmin)
      v = vmin;
   return NormalizeDouble(v, 8);
  }

void TryEnter()
  {
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return;
   if(tk.bid <= 0.0 || tk.ask <= 0.0)
      return;
   bool is_buy = (g_sess_dir > 0);

   // confirmation: price must have moved in the trade direction since the session's first bar opened
   if(InpConfirmMinutes > 0 && !g_confirm_done)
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

   // stop distance
   double atr = 0.0;
   bool have_atr = ComputeAtr(atr);
   if(have_atr)
      g_r_atr = DoubleToString(atr, 8);
   double dist = 0.0;
   if(InpStopPoints > 0)
      dist = (double)InpStopPoints * _Point;
   else
     {
      if(!have_atr)
        {
         Print("Skip: D1 history too short for ATR of ", IntegerToString(InpAtrDays), " days");
         ResolveRow("skipped_d1_history_too_short");
         return;
        }
      dist = InpStopAtrMult * atr;
     }
   if(dist <= 0.0)
     {
      Print("Skip: stop distance not positive");
      ResolveRow("skipped_stop_distance_not_positive");
      return;
     }

   double entry = tk.bid;
   if(is_buy)
      entry = tk.ask;
   double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(ts <= 0.0)
      ts = _Point;
   double minlvl = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;

   // stop price (rounded away from the entry), widened if closer than the broker's minimum
   double sl = 0.0;
   if(is_buy)
     {
      sl = RoundTick(entry - dist, -1);
      if(tk.bid - sl < minlvl)
         sl = RoundTick(tk.bid - minlvl - ts, -1);
     }
   else
     {
      sl = RoundTick(entry + dist, 1);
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

   // optional target
   double tp = 0.0;
   if(InpTakeProfitR > 0.0)
     {
      if(is_buy)
        {
         tp = RoundTick(entry + InpTakeProfitR * eff, 1);
         if(tp - tk.bid < minlvl)
            tp = RoundTick(tk.bid + minlvl + ts, 1);
        }
      else
        {
         tp = RoundTick(entry - InpTakeProfitR * eff, -1);
         if(tk.ask - tp < minlvl)
            tp = RoundTick(tk.ask - minlvl - ts, -1);
        }
      if(tp <= 0.0)
         tp = 0.0;
     }

   // volume
   double lots = 0.0;
   if(InpFixedLots > 0.0)
      lots = NormalizeLots(InpFixedLots);
   else
     {
      double pr = 0.0;
      bool okp = false;
      if(is_buy)
         okp = OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, entry, sl, pr);
      else
         okp = OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, 1.0, entry, sl, pr);
      double loss1 = -pr;
      if(!okp || loss1 <= 0.0)
        {
         Print("Skip: cannot compute the loss per lot, error ", GetLastError());
         ResolveRow("skipped_cannot_size");
         return;
        }
      double risk_money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
      double want = risk_money / loss1;
      lots = NormalizeLots(want);
      double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
      if(want < vmin)
        {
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

   if(!EASend(is_buy, 0, lots, sl, tp, "closevol entry"))
     {
      g_entry_fail++;
      if(g_entry_fail >= 3)
         ResolveRow("skipped_order_failed");
      return;
     }
   g_opened++;
   g_pos_ticket = FindPosition();
   g_pos_later = 0;
   g_force_close = false;
   datetime et = TimeCurrent();
   g_pos_exit_time = ExitTimeFor(et, g_sess_exit_tod);
   double fill = entry;
   if(g_pos_ticket != 0 && PositionSelectByTicket(g_pos_ticket))
      fill = PositionGetDouble(POSITION_PRICE_OPEN);
   g_r_stopdist = IntegerToString((long)MathRound(eff / _Point));
   g_r_spread = IntegerToString((long)spp);
   g_r_lots = DoubleToString(lots, 8);
   g_r_entry = DoubleToString(fill, _Digits);
   g_r_stop = DoubleToString(sl, _Digits);
   g_r_ticket = IntegerToString((long)g_pos_ticket);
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
   if(FindPosition() != 0)
     {
      if(!g_force_close)
         ResolveRow("skipped_position_open");
      return;
     }
   TryEnter();
  }

//+------------------------------------------------------------------+
//| session start (rules 1 and 2)                                    |
//+------------------------------------------------------------------+
void StartSession(const datetime bt, const datetime prev)
  {
   // a row of the previous session that never got resolved
   if(g_row_open)
      ResolveRow("skipped_no_entry_before_next_session");
   g_session_no++;
   g_sessions_seen++;

   // rule 3: a position of an earlier session is closed at this session's first tick
   ulong pt = FindPosition();
   if(pt != 0 && pt == g_pos_ticket)
     {
      g_pos_later++;
      if(g_pos_later >= InpMaxHoldSessions)
         g_force_close = true;
     }

   g_sess_start = bt;
   g_sess_prev = prev;
   g_sess_exit_tod = ExitTod(prev);
   g_sess_open = iOpen(_Symbol, PERIOD_M1, 0);
   g_pend = false;
   g_confirm_done = false;
   g_waiting_spread = false;
   g_entry_fail = 0;
   g_r_atr = "";
   g_r_stopdist = "";
   g_r_spread = "";
   g_r_lots = "";
   g_r_entry = "";
   g_r_stop = "";
   g_r_ticket = "";

   long gap = (long)(bt - prev);
   string why = "no_signal";
   bool sig = ComputeSignal(prev, why);
   int dir = 0;
   if(sig)
     {
      dir = g_sig_dir;
      if(!InpFollow)
         dir = -dir;
      g_signals++;
     }
   g_sess_dir = dir;
   g_row_prefix = IntegerToString((long)bt) + "\t" + IntegerToString((long)prev) + "\t" +
                  IntegerToString(gap / 60) + "\t" + IntegerToString((long)g_sig_nwin) + "\t" +
                  DoubleToString(g_sig_base, 4) + "\t" + IntegerToString((long)g_sig_nspk) + "\t" +
                  DoubleToString(g_sig_maxrel, 4) + "\t" + IntegerToString(g_sig_net) + "\t" +
                  IntegerToString((long)g_sig_bigsign) + "\t" + IntegerToString((long)MathRound(g_sig_move)) + "\t" +
                  IntegerToString((long)dir) + "\t";
   g_row_open = true;
   if(MQLInfoInteger(MQL_TESTER) == 0)
      WriteDeals();

   if(!sig)
     {
      ResolveRow(why);
      return;
     }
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
   long wait_min = (long)InpEntryDelayMinutes;
   if(InpConfirmMinutes > 0)
      wait_min = (long)InpConfirmMinutes;
   g_earliest = (datetime)((long)bt + wait_min * 60);
   g_deadline = (datetime)((long)g_earliest + (long)InpEntryWaitMinutes * 60);
   g_pend = true;
  }

void HandleNewM1(const datetime bt)
  {
   datetime prev = iTime(_Symbol, PERIOD_M1, 1);
   if(prev == 0)
      return;
   long gap = (long)(bt - prev);
   if(gap < (long)InpBreakMinutes * 60)
      return;
   StartSession(bt, prev);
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
   if(InpBreakMinutes < 1 || InpWindowMinutes < 1 || InpBaselineBars < 2 || InpMinSpikes < 1 ||
      InpAtrDays < 1 || InpEntryWaitMinutes < 1 || InpMaxHoldSessions < 1 || InpConfirmMinutes < 0 ||
      InpEntryDelayMinutes < 0 || InpExitMinutesBeforeClose < 0 || InpStopPoints < 0)
     {
      Alert("An integer input is out of range (see the Inputs tab). Stopping.");
      return INIT_FAILED;
     }
   if(InpSpikeMult <= 0.0 || InpTakeProfitR < 0.0 || InpFixedLots < 0.0 || InpRiskPercent < 0.0 || InpStopAtrMult < 0.0)
     {
      Alert("A decimal input is out of range (see the Inputs tab). Stopping.");
      return INIT_FAILED;
     }
   if(InpStopPoints == 0 && InpStopAtrMult <= 0.0)
     {
      Alert("Stop distance is not defined: set InpStopAtrMult > 0 or InpStopPoints > 0. Stopping.");
      return INIT_FAILED;
     }
   if(InpFixedLots <= 0.0 && InpRiskPercent <= 0.0)
     {
      Alert("Volume is not defined: set InpFixedLots > 0 or InpRiskPercent > 0. Stopping.");
      return INIT_FAILED;
     }
   g_exit_override = -1;
   if(StringLen(InpExitTimeHHMM) > 0)
     {
      int tod = 0;
      if(!ParseHHMM(InpExitTimeHHMM, tod))
        {
         Alert("InpExitTimeHHMM must be empty or HH:MM, for example 18:25. Stopping.");
         return INIT_FAILED;
        }
      g_exit_override = tod;
     }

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
   if(!g_files_on)
      return;
   WriteDeals();
   WriteRunInfo("OnDeinit");
  }
//+------------------------------------------------------------------+
