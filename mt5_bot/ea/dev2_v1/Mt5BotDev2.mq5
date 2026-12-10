//+------------------------------------------------------------------+
//| Mt5BotDev2.mq5                                                   |
//| DEV-2 V2 (library/exact/DEV2.md): USDJPY H1 buys; Strategy Tester|
//| or demo only unless InpAllowRealAccount                          |
//|                                                                  |
//| Rule (decided once per new H1 bar, on the bar that has just      |
//| closed = shift 1; bar prices are BID prices; server time):       |
//|  1. nw_rqk (Nadaraya-Watson rational quadratic kernel) on closes:|
//|     yhat1 with bandwidth InpBandwidth, yhat2 with bandwidth      |
//|     InpBandwidth - InpLag, 27 weights (i = 0 .. 1 + InpStartBar).|
//|     bullish cross: yhat2 > yhat1 and previous yhat2 <= yhat1.    |
//|     bearish cross: yhat2 < yhat1 and previous yhat2 >= yhat1.    |
//|  2. ATR(14), Wilder (RMA), computed here (never the built-in).   |
//|  3. Entry: no position, bullish cross, entry hour allowed ->     |
//|     buy at market, stop = fill - InpStopMult x ATR, no target.   |
//|  4. Open position: bearish cross -> close; else once the high of |
//|     a bar reached fill + InpTriggerR x dist, move the stop to    |
//|     fill + InpLockR x dist (close at market if too close).       |
//|  5. Sizing InpRiskPercent of the balance at the stop distance.   |
//|                                                                  |
//| Output (Common\Files): InpJournalName (one row per closed trade),|
//| InpJournalName + ".runinfo.txt" (counters, written at deinit).   |
//+------------------------------------------------------------------+
#property copyright   "mt5bot"
#property version     "1.00"
#property description "DEV-2 V2: USDJPY H1 buys. Strategy Tester or demo only unless InpAllowRealAccount."

#define EA_VERSION       "Mt5BotDev2 1.0.0"
#define GV_PREFIX        "DEV2_"
#define MAX_RETRIES      3
#define DEVIATION_POINTS 20
#define LATE_FIRST_SECS  120
#define SEND_OPEN        1
#define SEND_CLOSE       2
#define SEND_MODIFY      3
#define JOURNAL_HEADER   "signal_bar_open_time,entry_time,entry_price,dist,atr,yhat1_k,yhat2_k,stop_moved,stop_moved_bar_open_time,exit_time,exit_price,exit_reason,volume,profit,swap,commission,balance_after"

input group "Indicator nw_rqk and ATR"
input double InpBandwidth      = 16.0;    // Kernel bandwidth h of yhat1
input double InpRelWeight      = 8.0;     // Kernel relative weighting r
input int    InpStartBar       = 25;      // Window is i = 0 .. 1 + InpStartBar (27 terms)
input int    InpLag            = 2;       // yhat2 uses bandwidth InpBandwidth - InpLag
input int    InpAtrLen         = 14;      // Wilder ATR length
input int    InpAtrHistoryBars = 2000;    // Closed bars used for the Wilder ATR (seeded with the SMA at the start)
input group "Stop and stop move"
input double InpStopMult       = 1.5;     // Stop distance = this x ATR at the signal bar
input double InpTriggerR       = 1.0;     // Move the stop when a bar high reached fill + this x dist
input double InpLockR          = 0.5;     // ... to fill + this x dist
input group "Size"
input double InpRiskPercent    = 0.5;     // Risk in percent of the balance at the stop distance
input double InpFixedLots      = 0.0;     // Above 0: fixed volume instead of risk percent
input group "Entry hours (spread rule, close time of the signal bar)"
input bool   InpBlockMidnight  = true;    // No entry when the bar closes at 00:00 Monday..Friday
input bool   InpBlockFriday23  = true;    // No entry when the bar closes at 23:00 Friday
input group "Safety and files"
input long   InpMagic          = 20261210;                  // Magic number
input bool   InpAllowRealAccount = false;                   // Must be set by hand to trade a REAL account
input bool   InpAllowOtherSymbol = false;                   // Must be set by hand for a symbol not starting with USDJPY
input string InpJournalName    = "Mt5BotDev2_trades.csv";   // Trade journal (Common\Files)

//--- state ------------------------------------------------------------
datetime g_last_bar = 0;              // open time of the H1 bar of the last handled new-bar event
bool     g_files_on = false;
double   g_w1[];                      // weights of yhat1
double   g_w2[];                      // weights of yhat2
double   g_w1sum = 0.0;
double   g_w2sum = 0.0;
int      g_top = 0;                   // 1 + InpStartBar

ulong    g_ticket = 0;                // position ticket (0 = no position of this EA)
ulong    g_ident = 0;                 // position identifier (key of the GlobalVariables and of the deals)
double   g_fill = 0.0;
double   g_dist = 0.0;
double   g_atr_entry = 0.0;
double   g_y1_entry = 0.0;
double   g_y2_entry = 0.0;
datetime g_sig_bar = 0;
datetime g_fill_time = 0;
bool     g_moved = false;
datetime g_moved_bar = 0;
string   g_close_reason = "";         // set while this EA closes the position itself
int      g_fin_tries = 0;

//--- counters
long g_bars = 0;
long g_bull_signals = 0;
long g_bear_signals = 0;
long g_entries = 0;
long g_cross_under_closes = 0;
long g_stop_moves = 0;
long g_move_closed_gap = 0;
long g_move_closed_level = 0;
long g_move_failed = 0;
long g_trades_journaled = 0;
long g_skip_volume_below_min = 0;
long g_skip_margin = 0;
long g_skip_blocked_midnight = 0;
long g_skip_blocked_friday23 = 0;
long g_skip_bull_in_position = 0;
long g_skip_no_data = 0;
long g_skip_atr_invalid = 0;
long g_skip_late_start = 0;
long g_skip_stops_level = 0;
long g_send_failed = 0;
long g_recovered = 0;

//+------------------------------------------------------------------+
//| helpers                                                          |
//+------------------------------------------------------------------+
string Tstr(const datetime t)
  {
   if(t == 0)
      return "";
   return TimeToString(t, TIME_DATE | TIME_MINUTES);
  }

string GVName(const ulong ident, const string what)
  {
   return GV_PREFIX + IntegerToString((long)ident) + "_" + what;
  }

void GVStoreAll()
  {
   if(g_ident == 0)
      return;
   GlobalVariableSet(GVName(g_ident, "dist"), g_dist);
   GlobalVariableSet(GVName(g_ident, "fill"), g_fill);
   GlobalVariableSet(GVName(g_ident, "atr"), g_atr_entry);
   GlobalVariableSet(GVName(g_ident, "y1"), g_y1_entry);
   GlobalVariableSet(GVName(g_ident, "y2"), g_y2_entry);
   GlobalVariableSet(GVName(g_ident, "sig"), (double)((long)g_sig_bar));
   GlobalVariableSet(GVName(g_ident, "moved"), g_moved ? 1.0 : 0.0);
   GlobalVariableSet(GVName(g_ident, "movedbar"), (double)((long)g_moved_bar));
  }

void GVDeleteAll(const ulong ident)
  {
   string names[8] = {"dist", "fill", "atr", "y1", "y2", "sig", "moved", "movedbar"};
   for(int i = 0; i < 8; i++)
     {
      string nm = GVName(ident, names[i]);
      if(GlobalVariableCheck(nm))
         GlobalVariableDel(nm);
     }
  }

double GVRead(const ulong ident, const string what, const double dflt)
  {
   string nm = GVName(ident, what);
   if(!GlobalVariableCheck(nm))
      return dflt;
   return GlobalVariableGet(nm);
  }

// Entry hour block on the CLOSE time of the signal bar (= open time + 1 hour), server time.
// Returns 0 = allowed, 1 = blocked at midnight Monday..Friday, 2 = blocked Friday 23:00.
int EntryBlock(const datetime bar_open)
  {
   MqlDateTime dt;
   TimeToStruct((datetime)((long)bar_open + 3600), dt);
   if(InpBlockMidnight && dt.day_of_week >= 1 && dt.day_of_week <= 5 && dt.hour == 0 && dt.min == 0)
      return 1;
   if(InpBlockFriday23 && dt.day_of_week == 5 && dt.hour == 23 && dt.min == 0)
      return 2;
   return 0;
  }

//+------------------------------------------------------------------+
//| nw_rqk and Wilder ATR                                            |
//+------------------------------------------------------------------+
// w_i = (1 + i*i / (h*h*2*r)) ^ (-r), i = 0 .. top; the sum is accumulated in the order i = 0, 1, 2, ...
double BuildWeights(const double bw, const double rw, const int top, double &w[])
  {
   ArrayResize(w, top + 1);
   double sum = 0.0;
   for(int i = 0; i <= top; i++)
     {
      double wi = MathPow(1.0 + ((double)i * (double)i) / (bw * bw * 2.0 * rw), -rw);
      w[i] = wi;
      sum += wi;
     }
   return sum;
  }

// yhat at index t of the oldest-first array c[]; false when fewer than top+1 closes exist or a close is missing.
bool Yhat(const double &c[], const int t, const double &w[], const double wsum, const int top, double &out)
  {
   out = 0.0;
   if(t - top < 0 || t >= ArraySize(c))
      return false;
   double num = 0.0;
   for(int i = 0; i <= top; i++)
     {
      double x = c[t - i];
      if(x <= 0.0 || !MathIsValidNumber(x))
         return false;
      num += x * w[i];
     }
   out = num / wsum;
   return true;
  }

// Wilder ATR at the last element of the oldest-first arrays: TR[0] = h - l; seed = simple mean of TR[0..len-1];
// then ATR = (TR + (len-1) * ATR_prev) / len. The ATR value is the one AT the last bar (its own TR included).
bool WilderAtr(const double &h[], const double &l[], const double &c[], const int n, const int len, double &out)
  {
   out = 0.0;
   if(len < 1 || n < len)
      return false;
   double atr = 0.0;
   double seed = 0.0;
   for(int i = 0; i < n; i++)
     {
      double tr = h[i] - l[i];
      if(i > 0)
        {
         double a = MathAbs(h[i] - c[i - 1]);
         double b = MathAbs(l[i] - c[i - 1]);
         if(a > tr)
            tr = a;
         if(b > tr)
            tr = b;
        }
      if(i < len)
        {
         seed += tr;
         if(i == len - 1)
            atr = seed / (double)len;
        }
      else
         atr = (tr + (double)(len - 1) * atr) / (double)len;
     }
   out = atr;
   return true;
  }

//+------------------------------------------------------------------+
//| safety and the ONLY order function                               |
//+------------------------------------------------------------------+
bool TradingAllowed()
  {
   if(AccountInfoInteger(ACCOUNT_TRADE_MODE) == (long)ACCOUNT_TRADE_MODE_REAL && !InpAllowRealAccount)
      return false;
   return true;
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

// The ONLY function that calls OrderSend. kind: SEND_OPEN (buy at ask; stop = ask - sl_dist), SEND_CLOSE (sell at
// bid, closes the position `ticket` with `volume`), SEND_MODIFY (stop of `ticket` set to sl_price, no target).
// Up to MAX_RETRIES retries on requote / price changed (the price is read again each time).
bool EASend(const int kind, const ulong ticket, const double volume, const double sl_dist, const double sl_price,
            const string cmt)
  {
   if(!TradingAllowed())
     {
      Print("EASend refused: REAL account and InpAllowRealAccount is false");
      return false;
     }
   for(int attempt = 0; attempt <= MAX_RETRIES; attempt++)
     {
      MqlTick tk;
      MqlTradeRequest req;
      MqlTradeResult  res;
      ZeroMemory(req);
      ZeroMemory(res);
      if(kind != SEND_MODIFY)
        {
         if(!SymbolInfoTick(_Symbol, tk))
           {
            Print("SymbolInfoTick failed, error ", GetLastError());
            return false;
           }
        }
      req.symbol = _Symbol;
      req.magic  = (ulong)InpMagic;
      if(kind == SEND_MODIFY)
        {
         req.action   = TRADE_ACTION_SLTP;
         req.position = ticket;
         req.sl       = sl_price;
         req.tp       = 0.0;
        }
      else
        {
         req.action       = TRADE_ACTION_DEAL;
         req.volume       = volume;
         req.deviation    = DEVIATION_POINTS;
         req.type_filling = FillingMode();
         req.comment      = cmt;
         if(kind == SEND_OPEN)
           {
            req.type  = ORDER_TYPE_BUY;
            req.price = tk.ask;
            req.sl    = NormalizeDouble(tk.ask - sl_dist, _Digits);
           }
         else
           {
            req.type     = ORDER_TYPE_SELL;
            req.price    = tk.bid;
            req.position = ticket;
           }
        }
      ResetLastError();
      bool sent = OrderSend(req, res);
      int rc = (int)res.retcode;
      if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL))
        {
         if(rc == TRADE_RETCODE_DONE_PARTIAL)
            Print("WARNING partial fill: volume ", DoubleToString(res.volume, 2), " of ", DoubleToString(volume, 2));
         return true;
        }
      Print("OrderSend kind ", kind, " attempt ", attempt, " failed: sent=", (int)sent, " retcode=", rc,
            " lasterror=", GetLastError(), " comment=", res.comment);
      if(rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED)
         continue;
      break;
     }
   g_send_failed++;
   return false;
  }

//+------------------------------------------------------------------+
//| positions                                                        |
//+------------------------------------------------------------------+
// Selects and returns the ticket of this EA's open position (symbol + magic), 0 when none.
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
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      return tk;
     }
   return 0;
  }

// Takes over an open position: recovers dist, fill and the moved flag (GlobalVariable, else comment, else stop).
void AdoptPosition(const ulong tk)
  {
   if(!PositionSelectByTicket(tk))
      return;
   g_ticket = tk;
   g_ident = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
   g_fill_time = (datetime)PositionGetInteger(POSITION_TIME);
   double sl = PositionGetDouble(POSITION_SL);
   double open_px = PositionGetDouble(POSITION_PRICE_OPEN);
   g_fill = GVRead(g_ident, "fill", open_px);
   g_dist = GVRead(g_ident, "dist", 0.0);
   if(g_dist <= 0.0)
     {
      string cm = PositionGetString(POSITION_COMMENT);
      int p = StringFind(cm, "d=");
      if(p >= 0)
         g_dist = StringToDouble(StringSubstr(cm, p + 2));
     }
   g_atr_entry = GVRead(g_ident, "atr", 0.0);
   g_y1_entry = GVRead(g_ident, "y1", 0.0);
   g_y2_entry = GVRead(g_ident, "y2", 0.0);
   g_sig_bar = (datetime)((long)GVRead(g_ident, "sig", 0.0));
   g_moved_bar = (datetime)((long)GVRead(g_ident, "movedbar", 0.0));
   if(GlobalVariableCheck(GVName(g_ident, "moved")))
      g_moved = (GVRead(g_ident, "moved", 0.0) > 0.5);
   else
      g_moved = (g_dist > 0.0 && sl > g_fill - g_dist + 1.5 * _Point);
   g_close_reason = "";
   g_fin_tries = 0;
   g_recovered++;
   if(g_dist <= 0.0)
      Print("ERROR: position ", (long)tk, " has no recoverable stop distance; the EA will not manage it");
   else
      Print("Adopted position ", (long)tk, ": fill ", DoubleToString(g_fill, _Digits), " dist ",
            DoubleToString(g_dist, 5), " moved ", (int)g_moved);
   GVStoreAll();
  }

void ClearPositionState()
  {
   g_ticket = 0;
   g_ident = 0;
   g_fill = 0.0;
   g_dist = 0.0;
   g_atr_entry = 0.0;
   g_y1_entry = 0.0;
   g_y2_entry = 0.0;
   g_sig_bar = 0;
   g_fill_time = 0;
   g_moved = false;
   g_moved_bar = 0;
   g_close_reason = "";
   g_fin_tries = 0;
  }

//+------------------------------------------------------------------+
//| journal                                                          |
//+------------------------------------------------------------------+
void FileAppendLine(const string name, const string line)
  {
   if(!g_files_on)
      return;
   int h = FileOpen(name, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
     {
      Print("Cannot open ", name, ", error ", GetLastError());
      return;
     }
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, line + "\n");
   FileClose(h);
  }

// Writes the journal row of the position that has closed. force = write with what is known.
bool FinalizeTrade(const bool force)
  {
   datetime in_time = 0;
   datetime out_time = 0;
   double in_px = 0.0;
   double out_px = 0.0;
   double vol = 0.0;
   double profit = 0.0;
   double swap = 0.0;
   double comm = 0.0;
   long reason = -1;
   int n_out = 0;
   if(HistorySelectByPosition(g_ident))
     {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
        {
         ulong dk = HistoryDealGetTicket(i);
         if(dk == 0)
            continue;
         long entry = HistoryDealGetInteger(dk, DEAL_ENTRY);
         profit += HistoryDealGetDouble(dk, DEAL_PROFIT);
         swap += HistoryDealGetDouble(dk, DEAL_SWAP);
         comm += HistoryDealGetDouble(dk, DEAL_COMMISSION) + HistoryDealGetDouble(dk, DEAL_FEE);
         if(entry == (long)DEAL_ENTRY_IN)
           {
            in_time = (datetime)HistoryDealGetInteger(dk, DEAL_TIME);
            in_px = HistoryDealGetDouble(dk, DEAL_PRICE);
            vol = HistoryDealGetDouble(dk, DEAL_VOLUME);
           }
         if(entry == (long)DEAL_ENTRY_OUT || entry == (long)DEAL_ENTRY_OUT_BY)
           {
            out_time = (datetime)HistoryDealGetInteger(dk, DEAL_TIME);
            out_px = HistoryDealGetDouble(dk, DEAL_PRICE);
            reason = HistoryDealGetInteger(dk, DEAL_REASON);
            n_out++;
           }
        }
     }
   if(n_out == 0 && !force)
      return false;
   string why = "other";
   if(n_out > 0)
     {
      if(reason == (long)DEAL_REASON_SL)
        {
         why = "stop";
         if(g_moved)
            why = "moved_stop";
        }
      if(reason == (long)DEAL_REASON_EXPERT && g_close_reason != "")
         why = g_close_reason;
     }
   if(in_time == 0)
      in_time = g_fill_time;
   if(in_px == 0.0)
      in_px = g_fill;
   string line = Tstr(g_sig_bar) + "," + Tstr(in_time) + "," + DoubleToString(in_px, _Digits) + "," +
                 DoubleToString(g_dist, 5) + "," + DoubleToString(g_atr_entry, 6) + "," +
                 DoubleToString(g_y1_entry, 6) + "," + DoubleToString(g_y2_entry, 6) + "," +
                 IntegerToString((long)g_moved) + "," + Tstr(g_moved_bar) + "," + Tstr(out_time) + "," +
                 DoubleToString(out_px, _Digits) + "," + why + "," + DoubleToString(vol, 2) + "," +
                 DoubleToString(profit, 2) + "," + DoubleToString(swap, 2) + "," + DoubleToString(comm, 2) + "," +
                 DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2);
   FileAppendLine(InpJournalName, line);
   g_trades_journaled++;
   Print("Trade closed: ", line);
   GVDeleteAll(g_ident);
   ClearPositionState();
   return true;
  }

// Called at every tick: finishes the journal row when the tracked position is gone, adopts a position found.
void SyncPosition()
  {
   if(g_ticket != 0)
     {
      if(!PositionSelectByTicket(g_ticket))
        {
         g_fin_tries++;
         FinalizeTrade(g_fin_tries >= 20);
        }
      return;
     }
   ulong tk = FindPosition();
   if(tk != 0)
      AdoptPosition(tk);
  }

//+------------------------------------------------------------------+
//| trading actions                                                  |
//+------------------------------------------------------------------+
bool CloseMarket(const string reason)
  {
   if(g_ticket == 0 || !PositionSelectByTicket(g_ticket))
      return false;
   double vol = PositionGetDouble(POSITION_VOLUME);
   g_close_reason = reason;
   if(!EASend(SEND_CLOSE, g_ticket, vol, 0.0, 0.0, "DEV2 close"))
     {
      g_close_reason = "";
      return false;
     }
   SyncPosition();
   return true;
  }

// Step 4b: the first closed bar since the fill whose high reached fill + InpTriggerR x dist moves the stop (once).
void ManageStopMove()
  {
   if(g_ticket == 0 || g_moved || g_dist <= 0.0)
      return;
   if(!PositionSelectByTicket(g_ticket))
      return;
   int shift = iBarShift(_Symbol, PERIOD_H1, g_fill_time, false);
   if(shift < 0)
      return;
   datetime first_bar = iTime(_Symbol, PERIOD_H1, shift);
   datetime last_bar = iTime(_Symbol, PERIOD_H1, 1);
   if(first_bar == 0 || last_bar == 0 || first_bar > last_bar)
      return;
   MqlRates r[];
   ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H1, first_bar, last_bar, r);
   if(n <= 0)
      return;
   double level = g_fill + InpTriggerR * g_dist;
   datetime trig = 0;
   for(int i = 0; i < n; i++)
     {
      if(r[i].high >= level)
        {
         trig = r[i].time;
         break;
        }
     }
   if(trig == 0)
      return;
   double new_sl = NormalizeDouble(g_fill + InpLockR * g_dist, _Digits);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lvl = (double)MathMax(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL),
                                SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL)) * _Point;
   if(bid <= new_sl)
     {
      Print("Stop move: bid ", DoubleToString(bid, _Digits), " is at or below the new stop ",
            DoubleToString(new_sl, _Digits), ": closing at market (gap)");
      if(CloseMarket("gap_close_on_move"))
         g_move_closed_gap++;
      return;
     }
   if(bid - new_sl < lvl)
     {
      Print("Stop move: new stop ", DoubleToString(new_sl, _Digits), " is closer than the broker stops level to bid ",
            DoubleToString(bid, _Digits), ": closing at market (stops_level_close)");
      if(CloseMarket("gap_close_on_move"))
         g_move_closed_level++;
      return;
     }
   if(!EASend(SEND_MODIFY, g_ticket, 0.0, 0.0, new_sl, ""))
     {
      g_move_failed++;
      return;
     }
   g_moved = true;
   g_moved_bar = trig;
   g_stop_moves++;
   GVStoreAll();
  }

double SizeVolume(const double dist)
  {
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(vstep <= 0.0)
      vstep = vmin;
   double vol = 0.0;
   if(InpFixedLots > 0.0)
      vol = InpFixedLots;
   else
     {
      double tsize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
      double tval = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
      if(tsize <= 0.0 || tval <= 0.0 || dist <= 0.0)
         return 0.0;
      double risk_money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
      double loss_per_lot = dist / tsize * tval;
      vol = risk_money / loss_per_lot;
     }
   vol = MathFloor(vol / vstep + 0.000000001) * vstep;
   if(vol > vmax)
      vol = vmax;
   if(vol < vmin - 0.000000001)
      return 0.0;
   return NormalizeDouble(vol, 8);
  }

void TryEnter(const datetime sig_bar, const double atr, const double y1, const double y2)
  {
   double dist = InpStopMult * atr;
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
     {
      g_send_failed++;
      return;
     }
   double lvl = (double)MathMax(SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL),
                                SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL)) * _Point;
   if(dist < lvl)
     {
      g_skip_stops_level++;
      Print("skipped_stops_level: stop distance ", DoubleToString(dist, 5), " < broker stops level");
      return;
     }
   double vol = SizeVolume(dist);
   if(vol <= 0.0)
     {
      g_skip_volume_below_min++;
      Print("skipped_volume_below_min");
      return;
     }
   double margin = 0.0;
   if(!OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, vol, tk.ask, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      g_skip_margin++;
      Print("skipped_margin: needed ", DoubleToString(margin, 2), " free ",
            DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_FREE), 2));
      return;
     }
   string cmt = "DEV2 d=" + DoubleToString(dist, 5);
   if(!EASend(SEND_OPEN, 0, vol, dist, 0.0, cmt))
     {
      Print("entry not done: send failed for this bar");
      return;
     }
   ulong pt = FindPosition();
   if(pt == 0 || !PositionSelectByTicket(pt))
     {
      Print("ERROR: order accepted but no position found");
      return;
     }
   g_ticket = pt;
   g_ident = (ulong)PositionGetInteger(POSITION_IDENTIFIER);
   g_fill = PositionGetDouble(POSITION_PRICE_OPEN);
   g_fill_time = (datetime)PositionGetInteger(POSITION_TIME);
   g_dist = dist;
   g_atr_entry = atr;
   g_y1_entry = y1;
   g_y2_entry = y2;
   g_sig_bar = sig_bar;
   g_moved = false;
   g_moved_bar = 0;
   g_close_reason = "";
   g_fin_tries = 0;
   g_entries++;
   GVStoreAll();
   // the stop is the exact deal price minus dist
   double want_sl = NormalizeDouble(g_fill - g_dist, _Digits);
   double cur_sl = PositionGetDouble(POSITION_SL);
   if(cur_sl <= 0.0 || MathAbs(cur_sl - want_sl) > 0.5 * _Point)
     {
      if(!EASend(SEND_MODIFY, g_ticket, 0.0, 0.0, want_sl, ""))
         Print("WARNING: could not set the stop to deal price - dist; current stop ", DoubleToString(cur_sl, _Digits));
     }
  }

//+------------------------------------------------------------------+
//| the new-bar decision                                             |
//+------------------------------------------------------------------+
void OnNewBar(const datetime bt0, const bool late)
  {
   g_bars++;
   // lead: a position that is gone (stopped out during the bar) must never block this bar's decision, even if its
   // deal has not reached the history yet; its journal row is then written with what is known (reason "other")
   if(g_ticket != 0 && !PositionSelectByTicket(g_ticket))
      FinalizeTrade(true);
   int need = MathMax(g_top + 2, InpAtrLen);
   int want = MathMax(InpAtrHistoryBars, need);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   ArrayResize(r, want);
   int n = CopyRates(_Symbol, PERIOD_H1, 1, want, r);
   bool ok = (n >= need);
   bool bull = false;
   bool bear = false;
   double atr = 0.0;
   double y1k = 0.0;
   double y2k = 0.0;
   datetime k_open = 0;
   if(ok)
     {
      double c[];
      double h[];
      double l[];
      ArrayResize(c, n);
      ArrayResize(h, n);
      ArrayResize(l, n);
      for(int i = 0; i < n; i++)
        {
         c[i] = r[i].close;
         h[i] = r[i].high;
         l[i] = r[i].low;
        }
      k_open = r[n - 1].time;
      double a1 = 0.0;
      double a2 = 0.0;
      double b1 = 0.0;
      double b2 = 0.0;
      bool v = Yhat(c, n - 1, g_w1, g_w1sum, g_top, a1);
      v = v && Yhat(c, n - 1, g_w2, g_w2sum, g_top, a2);
      v = v && Yhat(c, n - 2, g_w1, g_w1sum, g_top, b1);
      v = v && Yhat(c, n - 2, g_w2, g_w2sum, g_top, b2);
      if(v)
        {
         y1k = a1;
         y2k = a2;
         bull = (a2 > a1 && b2 <= b1);
         bear = (a2 < a1 && b2 >= b1);
        }
      else
         ok = false;
      if(ok && !WilderAtr(h, l, c, n, InpAtrLen, atr))
         ok = false;
     }
   if(!ok)
      g_skip_no_data++;
   if(bull)
      g_bull_signals++;
   if(bear)
      g_bear_signals++;
   // step 4: open position
   if(g_ticket != 0)
     {
      if(bear)
        {
         if(CloseMarket("cross_under"))
            g_cross_under_closes++;
        }
      else
         ManageStopMove();
     }
   // step 3: entry
   if(!bull)
      return;
   if(g_ticket != 0)
     {
      g_skip_bull_in_position++;
      return;
     }
   int blk = EntryBlock(k_open);
   if(blk == 1)
     {
      g_skip_blocked_midnight++;
      return;
     }
   if(blk == 2)
     {
      g_skip_blocked_friday23++;
      return;
     }
   if(late)
     {
      g_skip_late_start++;
      return;
     }
   if(!MathIsValidNumber(atr) || atr <= 0.0)
     {
      g_skip_atr_invalid++;
      return;
     }
   TryEnter(k_open, atr, y1k, y2k);
  }

//+------------------------------------------------------------------+
//| run info                                                         |
//+------------------------------------------------------------------+
void WriteRunInfo()
  {
   if(!g_files_on)
      return;
   string nm = InpJournalName + ".runinfo.txt";
   int h = FileOpen(nm, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
   if(h == INVALID_HANDLE)
     {
      Print("Cannot write ", nm, ", error ", GetLastError());
      return;
     }
   string s = "version=" + EA_VERSION + "\n";
   s += "symbol=" + _Symbol + "\n";
   s += "bars_seen=" + IntegerToString(g_bars) + "\n";
   s += "signals_seen_bull=" + IntegerToString(g_bull_signals) + "\n";
   s += "signals_seen_bear=" + IntegerToString(g_bear_signals) + "\n";
   s += "entries=" + IntegerToString(g_entries) + "\n";
   s += "trades_journaled=" + IntegerToString(g_trades_journaled) + "\n";
   s += "cross_under_closes=" + IntegerToString(g_cross_under_closes) + "\n";
   s += "stop_moves=" + IntegerToString(g_stop_moves) + "\n";
   s += "stop_move_closed_gap=" + IntegerToString(g_move_closed_gap) + "\n";
   s += "stop_move_closed_stops_level=" + IntegerToString(g_move_closed_level) + "\n";
   s += "stop_move_failed=" + IntegerToString(g_move_failed) + "\n";
   s += "skipped_volume_below_min=" + IntegerToString(g_skip_volume_below_min) + "\n";
   s += "skipped_margin=" + IntegerToString(g_skip_margin) + "\n";
   s += "skipped_blocked_midnight=" + IntegerToString(g_skip_blocked_midnight) + "\n";
   s += "skipped_blocked_friday23=" + IntegerToString(g_skip_blocked_friday23) + "\n";
   s += "skipped_bull_in_position=" + IntegerToString(g_skip_bull_in_position) + "\n";
   s += "skipped_no_data=" + IntegerToString(g_skip_no_data) + "\n";
   s += "skipped_atr_invalid=" + IntegerToString(g_skip_atr_invalid) + "\n";
   s += "skipped_late_start=" + IntegerToString(g_skip_late_start) + "\n";
   s += "skipped_stops_level=" + IntegerToString(g_skip_stops_level) + "\n";
   s += "send_failed=" + IntegerToString(g_send_failed) + "\n";
   s += "positions_recovered=" + IntegerToString(g_recovered) + "\n";
   FileWriteString(h, s);
   FileClose(h);
  }

//+------------------------------------------------------------------+
//| events                                                           |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(!TradingAllowed())
     {
      Alert("Mt5BotDev2: REAL account and InpAllowRealAccount is false. Stopping.");
      return INIT_FAILED;
     }
   if(StringFind(_Symbol, "USDJPY") != 0 && !InpAllowOtherSymbol)
     {
      Alert("Mt5BotDev2: symbol must start with USDJPY (or set InpAllowOtherSymbol). Stopping.");
      return INIT_FAILED;
     }
   if(_Period != PERIOD_H1)
     {
      Alert("Mt5BotDev2: the chart period must be H1. Stopping.");
      return INIT_FAILED;
     }
   if(InpLockR < 0.0 || InpLockR >= InpTriggerR || InpBandwidth - (double)InpLag <= 0.0 || InpLag < 0 ||
      InpRelWeight <= 0.0 || InpStartBar < 0 || InpAtrLen < 1 || InpAtrHistoryBars < InpAtrLen + 1 ||
      InpStopMult <= 0.0 || InpRiskPercent < 0.0 || InpRiskPercent > 100.0 || InpFixedLots < 0.0 ||
      (InpFixedLots <= 0.0 && InpRiskPercent <= 0.0))
     {
      Alert("Mt5BotDev2: an input is out of range (0 <= LockR < TriggerR, Bandwidth - Lag > 0, ...). Stopping.");
      return INIT_FAILED;
     }
   g_top = 1 + InpStartBar;
   g_w1sum = BuildWeights(InpBandwidth, InpRelWeight, g_top, g_w1);
   g_w2sum = BuildWeights(InpBandwidth - (double)InpLag, InpRelWeight, g_top, g_w2);
   g_files_on = (MQLInfoInteger(MQL_OPTIMIZATION) == 0);
   if(g_files_on)
     {
      if(MQLInfoInteger(MQL_TESTER) != 0)
        {
         // Strategy Tester: every run starts a fresh journal
         int h = FileOpen(InpJournalName, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
         if(h == INVALID_HANDLE)
           {
            Print("Cannot create the journal ", InpJournalName, ", error ", GetLastError());
            g_files_on = false;
           }
         else
           {
            FileWriteString(h, JOURNAL_HEADER + "\n");
            FileClose(h);
           }
        }
      else
        {
         int h2 = FileOpen(InpJournalName, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ);
         if(h2 == INVALID_HANDLE)
           {
            Print("Cannot open the journal ", InpJournalName, ", error ", GetLastError());
            g_files_on = false;
           }
         else
           {
            if(FileSize(h2) == 0)
               FileWriteString(h2, JOURNAL_HEADER + "\n");
            FileClose(h2);
           }
        }
     }
   ClearPositionState();
   ulong tk = FindPosition();
   if(tk != 0)
      AdoptPosition(tk);
   Print(EA_VERSION, " started on ", _Symbol, ", bandwidth ", DoubleToString(InpBandwidth, 2), "/",
         DoubleToString(InpBandwidth - (double)InpLag, 2), ", risk ", DoubleToString(InpRiskPercent, 2), "%");
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason)
  {
   WriteRunInfo();
  }

void OnTick()
  {
   SyncPosition();
   datetime bt0 = iTime(_Symbol, PERIOD_H1, 0);
   if(bt0 == 0 || bt0 == g_last_bar)
      return;
   bool first = (g_last_bar == 0);
   g_last_bar = bt0;
   bool late = (first && (TimeCurrent() - bt0) > LATE_FIRST_SECS);
   OnNewBar(bt0, late);
  }
