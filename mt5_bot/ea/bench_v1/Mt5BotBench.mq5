//+------------------------------------------------------------------+
//| Mt5BotBench.mq5                                                  |
//| EXPERT ADVISOR FOR THE STRATEGY TESTER ONLY (phase 2 bench).     |
//|                                                                  |
//| Purpose: measure commission, swap and fill conventions of the    |
//| account in the Strategy Tester, and give the Python replay       |
//| (mt5_bot/tester/bench_replay.py) a trade list it must reproduce. |
//|                                                                  |
//| SAFETY: OnInit refuses to start unless MQLInfoInteger(MQL_TESTER)|
//| is non-zero, and the only function that sends orders (BenchSend) |
//| checks the same flag again. It cannot trade a demo or live       |
//| account. It also refuses optimisation runs and any chart period  |
//| other than H1.                                                   |
//|                                                                  |
//| Rule (depends only on bar open times):                           |
//|   on the first tick of each new H1 bar, h = bar_open_time/3600   |
//|   1. if a bench position is open and                             |
//|      bar_open_time >= entry_bar_time + InpHoldHours*3600         |
//|      close it at market;                                         |
//|   2. then if none is open and h % InpEntryEveryHours == 0 open   |
//|      at market: BUY if (h / InpEntryEveryHours) % 2 == 0,        |
//|      else SELL. No stop loss, no take profit.                    |
//|                                                                  |
//| Output (Common\Files, tab separated, UTF-8):                     |
//|   mt5bot_bench\<symbol>_<period>\bars.tsv, deals.tsv,            |
//|   run_info.tsv                                                   |
//+------------------------------------------------------------------+
#property copyright   "mt5bot"
#property version     "1.00"
#property description "Strategy Tester bench. Refuses to run anywhere else. Never trades a real or demo account."

#define SCRIPT_VERSION  "Mt5BotBench 1.0.0"
#define BENCH_DIR       "mt5bot_bench"
#define RC_PLACED       10008
#define RC_DONE         10009
#define RC_DONE_PARTIAL 10010
#define SP_HIST_N       1001

#define BARS_HEADER  "bar_open_time\tfirst_tick_time_msc\tbid\task\tspread_points\taction\tposition_ticket\tsymbol_spread_prop\n"
#define DEALS_HEADER "ticket\torder\tposition_id\ttime\ttime_msc\tsymbol\ttype\tentry\tvolume\tprice\tcommission\tfee\tswap\tprofit\tmagic\treason\tcomment\n"

//--- inputs --------------------------------------------------------
input int    InpEntryEveryHours = 40;        // Entry every N hours (h % N == 0)
input int    InpHoldHours       = 30;        // Hold at least this many hours
input double InpLots            = 0.0;       // Lots (0 = symbol minimum volume)
input ulong  InpMagic           = 20260303;  // Magic number
input int    InpDeviation       = 20;        // Max deviation in points (ignored by market execution)

//--- global state --------------------------------------------------
string    g_dir = "";
int       g_bars_h = INVALID_HANDLE;
uchar     g_ubuf[];
double    g_lots = 0.0;
datetime  g_last_bar = 0;
datetime  g_entry_bar = 0;
datetime  g_first_bar = 0;
datetime  g_last_bar_seen = 0;
long      g_bars_seen = 0;
long      g_orders_sent = 0;
long      g_orders_failed = 0;
long      g_opened = 0;
long      g_closed = 0;
int       g_deals_written = 0;
string    g_last_error = "";

//--- tick statistics
long      g_n_ticks = 0;
long      g_n_bid_flag = 0;
long      g_n_ask_flag = 0;
long      g_first_tick_msc = 0;
long      g_last_tick_msc = 0;
long      g_sp_min = 0;
long      g_sp_max = 0;
double    g_sp_sum = 0.0;
long      g_sp_hist[SP_HIST_N];

//--- start balances
double    g_start_balance = 0.0;
double    g_start_equity = 0.0;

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

string TwoD(const int v)
  {
   return IntegerToString(v, 2, '0');
  }

string IsoText(const long t)
  {
   if(t <= 0)
      return "";
   MqlDateTime d;
   TimeToStruct((datetime)t, d);
   return IntegerToString(d.year, 4, '0') + "-" + TwoD(d.mon) + "-" + TwoD(d.day) + " " +
          TwoD(d.hour) + ":" + TwoD(d.min) + ":" + TwoD(d.sec);
  }

string PeriodName()
  {
   string s = EnumToString((ENUM_TIMEFRAMES)_Period);
   if(StringLen(s) > 7 && StringSubstr(s, 0, 7) == "PERIOD_")
      return StringSubstr(s, 7);
   return s;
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
//| order sending: the ONLY place that calls OrderSend               |
//+------------------------------------------------------------------+
ENUM_ORDER_TYPE_FILLING FillingMode()
  {
   long fm = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((fm & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return ORDER_FILLING_FOK;
   if((fm & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return ORDER_FILLING_IOC;
   return ORDER_FILLING_RETURN;
  }

// position_ticket = 0: open a new position. Otherwise close that position
// by sending the opposite deal with request.position = ticket (hedging).
bool BenchSend(const bool is_buy, const ulong position_ticket, const double volume, const string cmt)
  {
   if(MQLInfoInteger(MQL_TESTER) == 0)
     {
      Print("BenchSend refused: not running in the Strategy Tester");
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
ulong FindBenchPosition()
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

bool BenchClose(const ulong ticket)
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
   return BenchSend(close_with_buy, ticket, vol, "bench close");
  }

//+------------------------------------------------------------------+
//| logging                                                          |
//+------------------------------------------------------------------+
void LogBar(const datetime bt, const MqlTick &tk, const string action, const ulong ticket)
  {
   if(g_bars_h == INVALID_HANDLE)
      return;
   long sp = 0;
   if(_Point > 0.0)
      sp = (long)MathRound((tk.ask - tk.bid) / _Point);
   string r = IntegerToString((long)bt) + "\t" + IntegerToString(tk.time_msc) + "\t" +
              DoubleToString(tk.bid, _Digits) + "\t" + DoubleToString(tk.ask, _Digits) + "\t" +
              IntegerToString(sp) + "\t" + action + "\t" + IntegerToString((long)ticket) + "\t" +
              IntegerToString(SymbolInfoInteger(_Symbol, SYMBOL_SPREAD)) + "\n";
   TxtWrite(g_bars_h, r);
   FileFlush(g_bars_h);
  }

// writes deals.tsv; returns number of deals, -1 on failure
int WriteDeals()
  {
   if(!HistorySelect(0, D'2100.01.01 00:00'))
     {
      Print("HistorySelect failed, error ", GetLastError());
      return -1;
     }
   int total = HistoryDealsTotal();
   if(total < g_deals_written)
      return total;
   int h = TxtOpenRewrite(g_dir + "\\deals.tsv");
   if(h == INVALID_HANDLE)
     {
      Print("cannot write deals.tsv, error ", GetLastError());
      return -1;
     }
   TxtWrite(h, DEALS_HEADER);
   for(int i = 0; i < total; i++)
     {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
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
     }
   FileFlush(h);
   FileClose(h);
   g_deals_written = total;
   return total;
  }

long SpreadMedian()
  {
   if(g_n_ticks <= 0)
      return 0;
   long half = (g_n_ticks + 1) / 2;
   long cum = 0;
   for(int i = 0; i < SP_HIST_N; i++)
     {
      cum += g_sp_hist[i];
      if(cum >= half)
         return (long)i;
     }
   return (long)(SP_HIST_N - 1);
  }

void WriteRunInfo(const string stage)
  {
   string s = "key\tvalue\n";
   s = s + KV("script_version", SCRIPT_VERSION);
   s = s + KV("written_by", stage);
   s = s + KV("symbol", _Symbol);
   s = s + KV("period", PeriodName());
   s = s + KVI("MQL_TESTER", (long)MQLInfoInteger(MQL_TESTER));
   s = s + KVI("MQL_OPTIMIZATION", (long)MQLInfoInteger(MQL_OPTIMIZATION));
   s = s + KVI("MQL_VISUAL_MODE", (long)MQLInfoInteger(MQL_VISUAL_MODE));
   s = s + KVI("TERMINAL_BUILD", (long)TerminalInfoInteger(TERMINAL_BUILD));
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
   long sm = SymbolInfoInteger(_Symbol, SYMBOL_SWAP_MODE);
   s = s + KVI("swap_mode", sm);
   s = s + KV("swap_mode_text", EnumToString((ENUM_SYMBOL_SWAP_MODE)sm));
   s = s + KVD("swap_long", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_LONG));
   s = s + KVD("swap_short", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SHORT));
   s = s + KVI("swap_rollover3days", SymbolInfoInteger(_Symbol, SYMBOL_SWAP_ROLLOVER3DAYS));
   s = s + KVD("swap_sunday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SUNDAY));
   s = s + KVD("swap_monday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_MONDAY));
   s = s + KVD("swap_tuesday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_TUESDAY));
   s = s + KVD("swap_wednesday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_WEDNESDAY));
   s = s + KVD("swap_thursday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_THURSDAY));
   s = s + KVD("swap_friday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_FRIDAY));
   s = s + KVD("swap_saturday", SymbolInfoDouble(_Symbol, SYMBOL_SWAP_SATURDAY));
   long cm = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_CALC_MODE);
   s = s + KVI("calc_mode", cm);
   s = s + KV("calc_mode_text", EnumToString((ENUM_SYMBOL_CALC_MODE)cm));
   s = s + KVI("trade_exemode", SymbolInfoInteger(_Symbol, SYMBOL_TRADE_EXEMODE));
   s = s + KVI("filling_mode_flags", SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE));
   s = s + KV("filling_used", EnumToString(FillingMode()));
   s = s + KV("currency_base", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_BASE));
   s = s + KV("currency_profit", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT));
   s = s + KV("currency_margin", SymbolInfoString(_Symbol, SYMBOL_CURRENCY_MARGIN));
   s = s + KVI("ticks_received", g_n_ticks);
   s = s + KVI("ticks_with_bid_flag", g_n_bid_flag);
   s = s + KVI("ticks_with_ask_flag", g_n_ask_flag);
   s = s + KVI("first_tick_time_msc", g_first_tick_msc);
   s = s + KV("first_tick_time_text", IsoText(g_first_tick_msc / 1000));
   s = s + KVI("last_tick_time_msc", g_last_tick_msc);
   s = s + KV("last_tick_time_text", IsoText(g_last_tick_msc / 1000));
   s = s + KVI("spread_points_min", g_sp_min);
   s = s + KVI("spread_points_max", g_sp_max);
   double mean = 0.0;
   if(g_n_ticks > 0)
      mean = g_sp_sum / (double)g_n_ticks;
   s = s + KVD("spread_points_mean", mean);
   s = s + KVI("spread_points_median_hist", SpreadMedian());
   s = s + KVI("bars_seen", g_bars_seen);
   s = s + KVI("first_bar_time", (long)g_first_bar);
   s = s + KVI("last_bar_time", (long)g_last_bar_seen);
   s = s + KVI("orders_sent", g_orders_sent);
   s = s + KVI("orders_failed", g_orders_failed);
   s = s + KVI("positions_opened", g_opened);
   s = s + KVI("positions_closed", g_closed);
   s = s + KV("last_error", g_last_error);
   s = s + KVI("open_bench_position_ticket", (long)FindBenchPosition());
   s = s + KVI("InpEntryEveryHours", (long)InpEntryEveryHours);
   s = s + KVI("InpHoldHours", (long)InpHoldHours);
   s = s + KVD("InpLots", InpLots);
   s = s + KVD("lots_used", g_lots);
   s = s + KVI("InpMagic", (long)InpMagic);
   s = s + KVI("InpDeviation", (long)InpDeviation);
   s = s + KVD("start_balance", g_start_balance);
   s = s + KVD("start_equity", g_start_equity);
   s = s + KVD("end_balance", AccountInfoDouble(ACCOUNT_BALANCE));
   s = s + KVD("end_equity", AccountInfoDouble(ACCOUNT_EQUITY));
   if(!TxtReplace(g_dir + "\\run_info.tsv", s))
      Print("cannot write run_info.tsv, error ", GetLastError());
  }

//+------------------------------------------------------------------+
//| new bar logic                                                    |
//+------------------------------------------------------------------+
void OnNewBar(const datetime bt, const MqlTick &tk)
  {
   g_bars_seen++;
   if(g_first_bar == 0)
      g_first_bar = bt;
   g_last_bar_seen = bt;
   long h = (long)bt / 3600;
   bool row_written = false;
   bool close_failed = false;
   ulong pt = FindBenchPosition();

   // 1. time exit
   if(pt != 0 && g_entry_bar > 0 &&
      (long)bt >= (long)g_entry_bar + (long)InpHoldHours * 3600)
     {
      if(BenchClose(pt))
        {
         g_closed++;
         LogBar(bt, tk, "close", pt);
         row_written = true;
         pt = 0;
        }
      else
        {
         close_failed = true;
         LogBar(bt, tk, "close_failed", pt);
         row_written = true;
        }
     }

   // 2. entry
   if(pt == 0 && !close_failed && (h % (long)InpEntryEveryHours) == 0)
     {
      bool buy = (((h / (long)InpEntryEveryHours) % 2) == 0);
      string act = "open_sell";
      if(buy)
         act = "open_buy";
      if(BenchSend(buy, 0, g_lots, "bench open"))
        {
         g_opened++;
         g_entry_bar = bt;
         pt = FindBenchPosition();
         LogBar(bt, tk, act, pt);
         row_written = true;
        }
      else
        {
         LogBar(bt, tk, "open_failed", 0);
         row_written = true;
        }
     }

   // 3. held position, nothing done on this bar
   if(!row_written && pt != 0)
      LogBar(bt, tk, "none", pt);
  }

//+------------------------------------------------------------------+
//| tick statistics                                                  |
//+------------------------------------------------------------------+
void CountTick(const MqlTick &tk)
  {
   g_n_ticks++;
   if(g_first_tick_msc == 0)
      g_first_tick_msc = tk.time_msc;
   g_last_tick_msc = tk.time_msc;
   if((tk.flags & TICK_FLAG_BID) == TICK_FLAG_BID)
      g_n_bid_flag++;
   if((tk.flags & TICK_FLAG_ASK) == TICK_FLAG_ASK)
      g_n_ask_flag++;
   long sp = 0;
   if(_Point > 0.0)
      sp = (long)MathRound((tk.ask - tk.bid) / _Point);
   if(g_n_ticks == 1 || sp < g_sp_min)
      g_sp_min = sp;
   if(g_n_ticks == 1 || sp > g_sp_max)
      g_sp_max = sp;
   g_sp_sum += (double)sp;
   int bk = (int)sp;
   if(sp < 0)
      bk = 0;
   if(sp > (long)(SP_HIST_N - 1))
      bk = SP_HIST_N - 1;
   g_sp_hist[bk]++;
  }

//+------------------------------------------------------------------+
//| event handlers                                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(MQLInfoInteger(MQL_TESTER) == 0)
     {
      Alert("This bench runs only in the Strategy Tester");
      return INIT_FAILED;
     }
   if(MQLInfoInteger(MQL_OPTIMIZATION) != 0)
     {
      Alert("This bench does not run in optimization mode (single test only)");
      return INIT_FAILED;
     }
   if(_Period != PERIOD_H1)
     {
      Alert("This bench is designed for the H1 timeframe only. Select H1 in the Strategy Tester.");
      return INIT_FAILED;
     }
   if(InpEntryEveryHours < 1 || InpHoldHours < 1)
     {
      Alert("InpEntryEveryHours and InpHoldHours must be at least 1");
      return INIT_FAILED;
     }

   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vstep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   g_lots = InpLots;
   if(g_lots <= 0.0)
      g_lots = vmin;
   if(vstep > 0.0)
      g_lots = MathRound(g_lots / vstep) * vstep;
   if(g_lots < vmin)
      g_lots = vmin;
   if(vmax > 0.0 && g_lots > vmax)
      g_lots = vmax;
   g_lots = NormalizeDouble(g_lots, 8);
   if(g_lots <= 0.0)
     {
      Alert("Cannot determine a valid volume for ", _Symbol);
      return INIT_FAILED;
     }

   g_dir = BENCH_DIR + "\\" + SafeName(_Symbol) + "_" + PeriodName();
   g_start_balance = AccountInfoDouble(ACCOUNT_BALANCE);
   g_start_equity = AccountInfoDouble(ACCOUNT_EQUITY);

   g_bars_h = TxtOpenRewrite(g_dir + "\\bars.tsv");
   if(g_bars_h == INVALID_HANDLE)
     {
      Alert("Cannot create ", g_dir, "\\bars.tsv in Common\\Files, error ", GetLastError());
      return INIT_FAILED;
     }
   TxtWrite(g_bars_h, BARS_HEADER);
   FileFlush(g_bars_h);

   // placeholders so the files exist even if the test is stopped early
   if(!TxtReplace(g_dir + "\\deals.tsv", DEALS_HEADER))
      Print("cannot create deals.tsv, error ", GetLastError());
   WriteRunInfo("OnInit");

   Print(SCRIPT_VERSION, " started in the Strategy Tester on ", _Symbol, " ", PeriodName(),
         ", lots ", DoubleToString(g_lots, 8), ", output ", g_dir);
   return INIT_SUCCEEDED;
  }

void OnTick()
  {
   if(MQLInfoInteger(MQL_TESTER) == 0)
      return;
   MqlTick tk;
   if(!SymbolInfoTick(_Symbol, tk))
      return;
   CountTick(tk);
   datetime bt = iTime(_Symbol, _Period, 0);
   if(bt == 0 || bt == g_last_bar)
      return;
   g_last_bar = bt;
   OnNewBar(bt, tk);
  }

double OnTester()
  {
   WriteDeals();
   WriteRunInfo("OnTester");
   return AccountInfoDouble(ACCOUNT_BALANCE);
  }

void OnDeinit(const int reason)
  {
   if(g_bars_h != INVALID_HANDLE)
     {
      FileFlush(g_bars_h);
      FileClose(g_bars_h);
      g_bars_h = INVALID_HANDLE;
     }
   if(g_dir == "")
      return;
   WriteDeals();
   WriteRunInfo("OnDeinit");
  }
//+------------------------------------------------------------------+
