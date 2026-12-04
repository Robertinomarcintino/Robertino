//+------------------------------------------------------------------+
//| Mt5BotExport.mq5                                                 |
//| SCRIPT. Read-only data exporter for the research project.        |
//|                                                                  |
//| It only READS prices, symbol properties and tick history and     |
//| writes files into the terminal "Common\Files" folder, under      |
//|   mt5bot_export  (FULL_EXPORT)  or                               |
//|   mt5bot_export_quicktest  (QUICK_TEST)                          |
//| Sub folders: 1_send_now_small, 2_send_bulk, 3_keep_local,        |
//|              4_SEALED_do_not_send, state                         |
//| Bars at or after the sealed date and every current-price value   |
//| go only into 4_SEALED_do_not_send.                               |
//| Bar file format: see barsbin.py (blocks "M5B1", one per year).   |
//|                                                                  |
//| 1.2.0: mode M1_SHORTLIST (writes 1-minute bars of a short list   |
//|   of symbols into its OWN root folder  mt5bot_export_m1, nothing |
//|   of mt5bot_export is touched) and the input InpOnlySymbols      |
//|   (restricts the bar and cost stages to the listed symbols).     |
//|   Modes QUICK_TEST and FULL_EXPORT behave as in 1.1.1 when       |
//|   InpOnlySymbols is empty.                                       |
//+------------------------------------------------------------------+
#property copyright   "mt5bot"
#property version     "1.20"
#property description "Read-only data exporter. It never trades."
#property script_show_inputs

#define SCRIPT_VERSION  "Mt5BotExport 1.2.0"
#define DIR_SMALL       "1_send_now_small"
#define DIR_BULK        "2_send_bulk"
#define DIR_LOCAL       "3_keep_local"
#define DIR_SEALED      "4_SEALED_do_not_send"
#define DIR_STATE       "state"
#define M1_ROOT         "mt5bot_export_m1"
#define M1_SHORTLIST_DEFAULT "Cocoa,Coffee,Cotton,Sugar,LDSugar,XAUUSD,XAGUSD,SpotCrude,SpotBrent,NatGas,US30,US500,NAS100,GER40,UK100"
#define BARS_MAGIC      0x3142354D
#define HIST_W          5001
#define SPREAD_CAP      5000
#define TIER_CORE       0
#define TIER_BULK       1
#define MIN_MAXBARS     5000000
#define HT_SIZE         65536
#define NUM_TF          5

#define LC_LOADED       0
#define LC_ALREADY      1
#define LC_BUDGET       2
#define LC_STALLED      3
#define LC_MAXBARS      4
#define LC_STOPPED      5
#define LC_NOSERVER     6

#define INV_HEADER "symbol\tfile_name\ttier\ttf\tstatus\tn_total\tn_presealed\tn_sealed\tfirst_time\tfirst_time_text\tlast_presealed_time\tlast_presealed_time_text\tbars_per_year\tlargest_gap_s\tserver_first_date_m1\tload_code\tload_seconds\tn_blocks\tn_float_blocks\tdest_folder\terror"
#define SPREAD_M1_HEADER "symbol\tyear\thour\tn_bars\tspread_min\tspread_median\tspread_mean\tspread_p90\tspread_max"
#define SPREAD_TICK_HEADER "symbol\tweekday\thour\tn_ticks\tn_days\tspread_min\tp25\tmedian\tp75\tp90\tp99\tmax\tmean_tickweighted\tmean_timeweighted\tpoint\tdigits"
#define TICKDAY_HEADER "symbol\tday\tn_ticks\tn_valid\tfirst_time_msc\tlast_time_msc"

//--- inputs --------------------------------------------------------
enum ENUM_EXPORT_MODE
  {
   QUICK_TEST  = 0,
   FULL_EXPORT = 1,
   M1_SHORTLIST = 2
  };

input ENUM_EXPORT_MODE InpMode         = QUICK_TEST;            // Mode
input datetime         InpSealedFrom   = D'2025.12.01 00:00';   // Sealed from (server time)
input bool             InpDoSpecs      = true;                  // Stage: specs
input bool             InpDoCoreBars   = true;                  // Stage: core bars
input bool             InpDoCoreCosts  = true;                  // Stage: core costs
input bool             InpDoBulkBars   = true;                  // Stage: bulk bars
input bool             InpDoBulkCosts  = true;                  // Stage: bulk costs
input bool             InpDoTickDepth  = false;                 // Stage: tick depth
input int              InpTickDaysCore = 40;                    // Tick days, core symbols
input int              InpTickDaysBulk = 10;                    // Tick days, bulk symbols
input int              InpLoadBudgetSec = 1800;                 // Max seconds to wait for history per symbol and timeframe
input int              InpLoadStallSec  = 60;                   // Give up when no progress for this many seconds
input bool             InpIgnoreMaxBars = false;                // Ignore the Max bars in chart check
input bool             InpWriteM1       = false;                // Write M1 bar files (large). Off = M1 statistics only
input string           InpOnlySymbols   = "";                   // Only these symbols (comma-separated). Empty = all

//--- global state --------------------------------------------------
string   g_root = "";
long     g_cut = 0;
long     g_now = 0;
bool     g_quick = true;
bool     g_stop = false;
bool     g_m1 = false;
string   g_only = "";
int      g_m1_files = 0;
long     g_m1_bars = 0;
string   g_m1_text = "";
bool     g_bars_ok = true;
long     g_t0 = 0;
int      g_log_h = INVALID_HANDLE;
string   g_stage_text = "";
string   g_warnings = "";
string   g_stages_run = "";
int      g_tick_days_core = 40;
int      g_tick_days_bulk = 10;

//--- symbols
int      g_nsym = 0;
string   g_sym[];
string   g_grp[];
string   g_file[];
int      g_tier[];
bool     g_custom[];
bool     g_disabled[];
string   g_gname[];
int      g_gcnt[];
int      g_gn = 0;
int      g_core_list[];
int      g_core_n = 0;
int      g_bulk_list[];
int      g_bulk_n = 0;

//--- file name collision table
string   g_lowfile[];
int      g_lf_head[];
int      g_lf_next[];
int      g_lf_n = 0;

//--- inventory (resume state)
string   g_inv_key[];
string   g_inv_status[];
int      g_inv_head[];
int      g_inv_next[];
int      g_inv_n = 0;

//--- cost / tick depth resume lists
string   g_cd_key[];
int      g_cd_n = 0;
string   g_td_sym[];
int      g_td_n = 0;

//--- timeframes
string          g_tf_name[] = {"M1", "M5", "M15", "H1", "D1"};
ENUM_TIMEFRAMES g_tf_val[]  = {PERIOD_M1, PERIOD_M5, PERIOD_M15, PERIOD_H1, PERIOD_D1};
int             g_tf_order[] = {3, 4, 2, 1, 0};

//--- symbol property lists (static table)
ENUM_SYMBOL_INFO_INTEGER g_ip[] =
  {
   SYMBOL_CUSTOM, SYMBOL_SECTOR, SYMBOL_INDUSTRY, SYMBOL_SELECT, SYMBOL_VISIBLE,
   SYMBOL_DIGITS, SYMBOL_SPREAD_FLOAT, SYMBOL_SPREAD, SYMBOL_TICKS_BOOKDEPTH,
   SYMBOL_TRADE_CALC_MODE, SYMBOL_TRADE_MODE, SYMBOL_START_TIME, SYMBOL_EXPIRATION_TIME,
   SYMBOL_TRADE_STOPS_LEVEL, SYMBOL_TRADE_FREEZE_LEVEL, SYMBOL_TRADE_EXEMODE,
   SYMBOL_SWAP_MODE, SYMBOL_SWAP_ROLLOVER3DAYS, SYMBOL_MARGIN_HEDGED_USE_LEG,
   SYMBOL_EXPIRATION_MODE, SYMBOL_FILLING_MODE, SYMBOL_ORDER_MODE, SYMBOL_ORDER_GTC_MODE,
   SYMBOL_CHART_MODE
  };

ENUM_SYMBOL_INFO_DOUBLE g_dp[] =
  {
   SYMBOL_POINT, SYMBOL_TRADE_TICK_SIZE, SYMBOL_TRADE_CONTRACT_SIZE, SYMBOL_VOLUME_MIN,
   SYMBOL_VOLUME_MAX, SYMBOL_VOLUME_STEP, SYMBOL_VOLUME_LIMIT, SYMBOL_SWAP_LONG,
   SYMBOL_SWAP_SHORT, SYMBOL_SWAP_SUNDAY, SYMBOL_SWAP_MONDAY, SYMBOL_SWAP_TUESDAY,
   SYMBOL_SWAP_WEDNESDAY, SYMBOL_SWAP_THURSDAY, SYMBOL_SWAP_FRIDAY, SYMBOL_SWAP_SATURDAY,
   SYMBOL_MARGIN_INITIAL, SYMBOL_MARGIN_MAINTENANCE, SYMBOL_MARGIN_HEDGED,
   SYMBOL_TRADE_LIQUIDITY_RATE, SYMBOL_TRADE_FACE_VALUE, SYMBOL_TRADE_ACCRUED_INTEREST
  };

ENUM_SYMBOL_INFO_STRING g_sp[] =
  {
   SYMBOL_PATH, SYMBOL_DESCRIPTION, SYMBOL_CURRENCY_BASE, SYMBOL_CURRENCY_PROFIT,
   SYMBOL_CURRENCY_MARGIN, SYMBOL_BASIS, SYMBOL_ISIN, SYMBOL_EXCHANGE, SYMBOL_CATEGORY,
   SYMBOL_COUNTRY, SYMBOL_SECTOR_NAME, SYMBOL_INDUSTRY_NAME
  };

//--- scratch buffers and arrays
uchar     g_ubuf[];
MqlRates  g_rates[];
MqlTick   g_ticks[];
long      g_a_time[];
double    g_a_open[];
double    g_a_high[];
double    g_a_low[];
double    g_a_close[];
long      g_a_tv[];
int       g_a_sp[];
long      g_a_rv[];
long      g_b_time[];
int       g_b_o[];
int       g_b_h[];
int       g_b_l[];
int       g_b_c[];
int       g_hist_m1[];
int       g_hist_tick[];

//--- per hour (M1 spread) accumulators
long      g_hs_n[24];
double    g_hs_sum[24];
int       g_hs_min[24];
int       g_hs_max[24];

//--- per weekday x hour (tick spread) accumulators
long      g_tb_n[168];
long      g_tb_days[168];
long      g_tb_lastday[168];
double    g_tb_sum[168];
int       g_tb_max[168];
double    g_tb_sw[168];
double    g_tb_w[168];

//--- per unit (one symbol and timeframe) state
long      g_u_n_total = 0;
long      g_u_n_pre = 0;
long      g_u_n_sealed = 0;
long      g_u_first_time = 0;
long      g_u_last_pre = 0;
long      g_u_prev_pre = -1;
long      g_u_max_gap = 0;
long      g_u_last_t = -1;
int       g_u_blocks = 0;
int       g_u_float_blocks = 0;
string    g_u_bpy = "";
string    g_u_spread_rows = "";
int       g_u_h_pre = INVALID_HANDLE;
int       g_u_h_sea = INVALID_HANDLE;

//+------------------------------------------------------------------+
//| basic helpers                                                    |
//+------------------------------------------------------------------+
long NowMs()
  {
   return (long)GetTickCount64();
  }

string B2S(const bool b)
  {
   if(b)
      return "true";
   return "false";
  }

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

int YearOf(const long t)
  {
   MqlDateTime d;
   TimeToStruct((datetime)t, d);
   return d.year;
  }

datetime YearStart(const int yr)
  {
   MqlDateTime d;
   d.year = yr;
   d.mon = 1;
   d.day = 1;
   d.hour = 0;
   d.min = 0;
   d.sec = 0;
   d.day_of_week = 0;
   d.day_of_year = 0;
   return StructToTime(d);
  }

string ModeText()
  {
   if(g_m1)
      return "M1 SHORT LIST";
   if(g_quick)
      return "QUICK TEST";
   return "FULL EXPORT";
  }

string PSmall(const string name)
  {
   return g_root + "\\" + DIR_SMALL + "\\" + name;
  }

string PSealed(const string name)
  {
   return g_root + "\\" + DIR_SEALED + "\\" + name;
  }

string PState(const string name)
  {
   return g_root + "\\" + DIR_STATE + "\\" + name;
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
   FileClose(h);
   return ok;
  }

bool TxtAppend(const string rel, const string text)
  {
   int h = TxtOpenAppend(rel);
   if(h == INVALID_HANDLE)
      return false;
   bool ok = TxtWrite(h, text);
   FileFlush(h);
   FileClose(h);
   return ok;
  }

bool TxtEnsureHeader(const string rel, const string header)
  {
   if(FileIsExist(rel, FILE_COMMON))
      return true;
   return TxtReplace(rel, header + "\n");
  }

string TxtReadAll(const string rel)
  {
   if(!FileIsExist(rel, FILE_COMMON))
      return "";
   int h = FileOpen(rel, FILE_READ | FILE_BIN | FILE_COMMON | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
      return "";
   ulong sz = FileSize(h);
   string out = "";
   if(sz > 0 && sz < 400000000)
     {
      uchar buf[];
      ArrayResize(buf, (int)sz);
      uint got = FileReadArray(h, buf, 0, (int)sz);
      if(got > 0)
         out = CharArrayToString(buf, 0, (int)got, CP_UTF8);
     }
   FileClose(h);
   return out;
  }

void DeleteQuiet(const string rel)
  {
   if(FileIsExist(rel, FILE_COMMON))
      FileDelete(rel, FILE_COMMON);
   ResetLastError();
  }

string Field(const string line, const int idx)
  {
   int start = 0;
   for(int k = 0; k < idx; k++)
     {
      int p = StringFind(line, "\t", start);
      if(p < 0)
         return "";
      start = p + 1;
     }
   int e = StringFind(line, "\t", start);
   if(e < 0)
      return StringSubstr(line, start);
   return StringSubstr(line, start, e - start);
  }

//+------------------------------------------------------------------+
//| logging and status                                               |
//+------------------------------------------------------------------+
void LogMsg(const string msg)
  {
   Print(msg);
   if(g_log_h != INVALID_HANDLE)
     {
      string line = IsoText((long)TimeLocal()) + "  " + Clean(msg) + "\n";
      TxtWrite(g_log_h, line);
      FileFlush(g_log_h);
     }
  }

void SetStatus(const string s)
  {
   Comment(SCRIPT_VERSION, "  ", ModeText(), "\n", g_stage_text, "\n", s);
  }

void AddWarning(const string msg)
  {
   g_warnings = g_warnings + "- " + Clean(msg) + "\n";
   LogMsg("WARNING: " + msg);
  }

void RefreshNow()
  {
   long t = (long)TimeTradeServer();
   if(t <= 0)
      t = (long)TimeCurrent();
   if(t <= 0)
      t = (long)TimeLocal();
   g_now = t;
  }

//+------------------------------------------------------------------+
//| hashing, file names, string hash tables                          |
//+------------------------------------------------------------------+
ulong Fnv1a32(const string s)
  {
   uchar b[];
   int n = StringToCharArray(s, b, 0, -1, CP_UTF8);
   while(n > 0 && b[n - 1] == 0)
      n--;
   ulong two16 = 65536;
   ulong two32 = two16 * two16;
   ulong h = 33052;
   h = h * two16 + 40389;
   for(int i = 0; i < n; i++)
     {
      h = h ^ (ulong)b[i];
      h = (h * 16777619) % two32;
     }
   return h;
  }

string Hex8(const ulong v)
  {
   string digs = "0123456789abcdef";
   string r = "";
   for(int sh = 28; sh >= 0; sh -= 4)
     {
      int nib = (int)((v >> sh) & 15);
      r = r + StringSubstr(digs, nib, 1);
     }
   return r;
  }

bool IsReservedName(const string base_in)
  {
   string up = base_in;
   StringToUpper(up);
   int dot = StringFind(up, ".");
   if(dot >= 0)
      up = StringSubstr(up, 0, dot);
   if(up == "CON" || up == "PRN" || up == "AUX" || up == "NUL" || up == "")
      return true;
   if(StringLen(up) == 4)
     {
      string p3 = StringSubstr(up, 0, 3);
      ushort c4 = StringGetCharacter(up, 3);
      if((p3 == "COM" || p3 == "LPT") && c4 >= '1' && c4 <= '9')
         return true;
     }
   return false;
  }

string SafeFileName(const string sym, const bool force_hash)
  {
   string out = "";
   bool changed = force_hash;
   int n = StringLen(sym);
   for(int i = 0; i < n; i++)
     {
      ushort c = StringGetCharacter(sym, i);
      bool ok = ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                 c == '.' || c == '_' || c == '-');
      if(ok)
         out = out + StringSubstr(sym, i, 1);
      else
        {
         out = out + "_";
         changed = true;
        }
     }
   if(n == 0)
     {
      out = "_";
      changed = true;
     }
   if(StringGetCharacter(out, StringLen(out) - 1) == '.')
      changed = true;
   if(IsReservedName(out))
      changed = true;
   if(changed)
      out = out + "~" + Hex8(Fnv1a32(sym));
   return out;
  }

int HashFind(string &keys[], int &head[], int &next[], const string key)
  {
   int h = (int)(Fnv1a32(key) % HT_SIZE);
   int j = head[h];
   while(j >= 0)
     {
      if(keys[j] == key)
         return j;
      j = next[j];
     }
   return -1;
  }

void HashAdd(string &keys[], int &head[], int &next[], int &count, const string key)
  {
   ArrayResize(keys, count + 1, 4096);
   ArrayResize(next, count + 1, 4096);
   keys[count] = key;
   int h = (int)(Fnv1a32(key) % HT_SIZE);
   next[count] = head[h];
   head[h] = count;
   count++;
  }

//+------------------------------------------------------------------+
//| inventory (resume state)                                         |
//+------------------------------------------------------------------+
void InvSet(const string sym, const string tfn, const string status)
  {
   string key = sym + "\t" + tfn;
   int j = HashFind(g_inv_key, g_inv_head, g_inv_next, key);
   if(j >= 0)
     {
      g_inv_status[j] = status;
      return;
     }
   HashAdd(g_inv_key, g_inv_head, g_inv_next, g_inv_n, key);
   ArrayResize(g_inv_status, g_inv_n, 4096);
   g_inv_status[g_inv_n - 1] = status;
  }

bool IsDone(const string sym, const string tfn)
  {
   int j = HashFind(g_inv_key, g_inv_head, g_inv_next, Clean(sym) + "\t" + tfn);
   if(j < 0)
      return false;
   return (g_inv_status[j] == "done");
  }

void LoadInventory()
  {
   g_inv_n = 0;
   string txt = TxtReadAll(PSmall("inventory_bars.tsv"));
   if(txt == "")
      return;
   int pos = 0;
   int len = StringLen(txt);
   while(pos < len)
     {
      int nl = StringFind(txt, "\n", pos);
      if(nl < 0)
         break;
      string line = StringSubstr(txt, pos, nl - pos);
      pos = nl + 1;
      string f_sym = Field(line, 0);
      string f_tf = Field(line, 3);
      string f_st = Field(line, 4);
      if(f_sym == "" || f_sym == "symbol" || f_tf == "" || f_st == "")
         continue;
      InvSet(f_sym, f_tf, f_st);
     }
  }

void LoadCostsDone()
  {
   g_cd_n = 0;
   string txt = TxtReadAll(PState("costs_done.tsv"));
   if(txt == "")
      return;
   int pos = 0;
   int len = StringLen(txt);
   while(pos < len)
     {
      int nl = StringFind(txt, "\n", pos);
      if(nl < 0)
         break;
      string line = StringSubstr(txt, pos, nl - pos);
      pos = nl + 1;
      if(Field(line, 0) == "" || Field(line, 1) == "")
         continue;
      ArrayResize(g_cd_key, g_cd_n + 1, 1024);
      g_cd_key[g_cd_n] = Field(line, 0) + "\t" + Field(line, 1);
      g_cd_n++;
     }
  }

bool CostsDone(const string sym, const int days)
  {
   string key = Clean(sym) + "\t" + IntegerToString(days);
   for(int i = 0; i < g_cd_n; i++)
     {
      if(g_cd_key[i] == key)
         return true;
     }
   return false;
  }

void LoadTickDepthDone()
  {
   g_td_n = 0;
   string txt = TxtReadAll(PSmall("tick_depth.tsv"));
   if(txt == "")
      return;
   int pos = 0;
   int len = StringLen(txt);
   while(pos < len)
     {
      int nl = StringFind(txt, "\n", pos);
      if(nl < 0)
         break;
      string line = StringSubstr(txt, pos, nl - pos);
      pos = nl + 1;
      string f_sym = Field(line, 0);
      if(f_sym == "" || f_sym == "symbol")
         continue;
      ArrayResize(g_td_sym, g_td_n + 1, 1024);
      g_td_sym[g_td_n] = f_sym;
      g_td_n++;
     }
  }

bool TickDepthDone(const string sym)
  {
   string key = Clean(sym);
   for(int i = 0; i < g_td_n; i++)
     {
      if(g_td_sym[i] == key)
         return true;
     }
   return false;
  }

//+------------------------------------------------------------------+
//| symbol universe                                                  |
//+------------------------------------------------------------------+
int GroupIndex(const string g)
  {
   for(int i = 0; i < g_gn; i++)
     {
      if(g_gname[i] == g)
         return i;
     }
   return -1;
  }

string TrimSpaces(const string s)
  {
   int a = 0;
   int b = StringLen(s) - 1;
   while(a <= b && StringGetCharacter(s, a) <= ' ')
      a++;
   while(b >= a && StringGetCharacter(s, b) <= ' ')
      b--;
   if(b < a)
      return "";
   return StringSubstr(s, a, b - a + 1);
  }

//--- "A, B,C" -> ",A,B,C," ; an empty list gives ","
string NormList(const string s)
  {
   string res = ",";
   int pos = 0;
   int len = StringLen(s);
   while(pos <= len)
     {
      int c = StringFind(s, ",", pos);
      if(c < 0)
         c = len;
      string tok = "";
      if(c > pos)
         tok = TrimSpaces(StringSubstr(s, pos, c - pos));
      if(tok != "")
         res = res + tok + ",";
      pos = c + 1;
     }
   return res;
  }

bool SymbolWanted(const string name)
  {
   if(g_only == "")
      return true;
   return (StringFind(g_only, "," + name + ",") >= 0);
  }

bool LoadSymbols()
  {
   g_nsym = SymbolsTotal(false);
   if(g_nsym <= 0)
      return false;
   ArrayResize(g_sym, g_nsym);
   ArrayResize(g_grp, g_nsym);
   ArrayResize(g_file, g_nsym);
   ArrayResize(g_tier, g_nsym);
   ArrayResize(g_custom, g_nsym);
   ArrayResize(g_disabled, g_nsym);
   string paths[];
   ArrayResize(paths, g_nsym);
   g_gn = 0;
   for(int i = 0; i < g_nsym; i++)
     {
      string name = SymbolName(i, false);
      string path = SymbolInfoString(name, SYMBOL_PATH);
      g_sym[i] = name;
      paths[i] = path;
      int bs = StringFind(path, "\\");
      string grp = path;
      if(bs >= 0)
         grp = StringSubstr(path, 0, bs);
      g_grp[i] = grp;
      int gi = GroupIndex(grp);
      if(gi < 0)
        {
         ArrayResize(g_gname, g_gn + 1, 64);
         ArrayResize(g_gcnt, g_gn + 1, 64);
         g_gname[g_gn] = grp;
         g_gcnt[g_gn] = 0;
         gi = g_gn;
         g_gn++;
        }
      g_gcnt[gi]++;
     }
   for(int i = 0; i < g_nsym; i++)
     {
      string lp = paths[i];
      StringToLower(lp);
      bool bulk = (StringFind(lp, "share") >= 0 || StringFind(lp, "stock") >= 0 ||
                   StringFind(lp, "equit") >= 0 || StringFind(lp, "etf") >= 0);
      if(bulk)
         g_tier[i] = TIER_BULK;
      else
         g_tier[i] = TIER_CORE;
      g_custom[i] = (SymbolInfoInteger(g_sym[i], SYMBOL_CUSTOM) != 0);
      g_disabled[i] = (SymbolInfoInteger(g_sym[i], SYMBOL_TRADE_MODE) == (long)SYMBOL_TRADE_MODE_DISABLED);
     }
   //--- file names, with a case-insensitive collision check
   ArrayResize(g_lf_head, HT_SIZE);
   ArrayInitialize(g_lf_head, -1);
   g_lf_n = 0;
   for(int i = 0; i < g_nsym; i++)
     {
      string fn = SafeFileName(g_sym[i], false);
      string low = fn;
      StringToLower(low);
      if(HashFind(g_lowfile, g_lf_head, g_lf_next, low) >= 0)
        {
         fn = SafeFileName(g_sym[i], true);
         low = fn;
         StringToLower(low);
        }
      g_file[i] = fn;
      HashAdd(g_lowfile, g_lf_head, g_lf_next, g_lf_n, low);
     }
   //--- eligible lists
   ArrayResize(g_core_list, g_nsym);
   ArrayResize(g_bulk_list, g_nsym);
   g_core_n = 0;
   g_bulk_n = 0;
   for(int i = 0; i < g_nsym; i++)
     {
      if(!SymbolWanted(g_sym[i]))
         continue;
      if(g_custom[i] || g_disabled[i])
         continue;
      if(g_tier[i] == TIER_CORE)
        {
         if(g_quick && g_core_n >= 3)
            continue;
         g_core_list[g_core_n] = i;
         g_core_n++;
        }
      else
        {
         if(g_quick && g_bulk_n >= 2)
            continue;
         g_bulk_list[g_bulk_n] = i;
         g_bulk_n++;
        }
     }
   return true;
  }

//+------------------------------------------------------------------+
//| specs stage                                                      |
//+------------------------------------------------------------------+
string CellI(const string sym, const ENUM_SYMBOL_INFO_INTEGER prop)
  {
   long v = 0;
   if(SymbolInfoInteger(sym, prop, v))
      return IntegerToString(v);
   return "";
  }

string CellD(const string sym, const ENUM_SYMBOL_INFO_DOUBLE prop)
  {
   double v = 0.0;
   if(SymbolInfoDouble(sym, prop, v))
      return DoubleToString(v, 10);
   return "";
  }

string CellS(const string sym, const ENUM_SYMBOL_INFO_STRING prop)
  {
   string v = "";
   if(SymbolInfoString(sym, prop, v))
      return Clean(v);
   return "";
  }

void KV(const int h, const string k, const string v)
  {
   TxtWrite(h, k + "\t" + Clean(v) + "\n");
  }

void WriteAccount()
  {
   int h = TxtOpenRewrite(PSmall("account.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write account.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "key\tvalue\n");
   KV(h, "ACCOUNT_SERVER", AccountInfoString(ACCOUNT_SERVER));
   KV(h, "ACCOUNT_COMPANY", AccountInfoString(ACCOUNT_COMPANY));
   KV(h, "ACCOUNT_CURRENCY", AccountInfoString(ACCOUNT_CURRENCY));
   KV(h, "ACCOUNT_LEVERAGE", IntegerToString(AccountInfoInteger(ACCOUNT_LEVERAGE)));
   KV(h, "ACCOUNT_TRADE_MODE", IntegerToString(AccountInfoInteger(ACCOUNT_TRADE_MODE)));
   KV(h, "ACCOUNT_MARGIN_MODE", IntegerToString(AccountInfoInteger(ACCOUNT_MARGIN_MODE)));
   KV(h, "ACCOUNT_MARGIN_SO_MODE", IntegerToString(AccountInfoInteger(ACCOUNT_MARGIN_SO_MODE)));
   KV(h, "ACCOUNT_MARGIN_SO_CALL", DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_SO_CALL), 4));
   KV(h, "ACCOUNT_MARGIN_SO_SO", DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_SO_SO), 4));
   KV(h, "ACCOUNT_LIMIT_ORDERS", IntegerToString(AccountInfoInteger(ACCOUNT_LIMIT_ORDERS)));
   KV(h, "ACCOUNT_FIFO_CLOSE", IntegerToString(AccountInfoInteger(ACCOUNT_FIFO_CLOSE)));
   KV(h, "ACCOUNT_HEDGE_ALLOWED", IntegerToString(AccountInfoInteger(ACCOUNT_HEDGE_ALLOWED)));
   KV(h, "ACCOUNT_CURRENCY_DIGITS", IntegerToString(AccountInfoInteger(ACCOUNT_CURRENCY_DIGITS)));
   KV(h, "ACCOUNT_TRADE_ALLOWED", IntegerToString(AccountInfoInteger(ACCOUNT_TRADE_ALLOWED)));
   KV(h, "ACCOUNT_TRADE_EXPERT", IntegerToString(AccountInfoInteger(ACCOUNT_TRADE_EXPERT)));
   FileClose(h);
  }

void WriteTerminal()
  {
   int h = TxtOpenRewrite(PSmall("terminal.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write terminal.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "key\tvalue\n");
   KV(h, "TERMINAL_BUILD", IntegerToString(TerminalInfoInteger(TERMINAL_BUILD)));
   KV(h, "TERMINAL_MAXBARS", IntegerToString(TerminalInfoInteger(TERMINAL_MAXBARS)));
   KV(h, "TERMINAL_COMPANY", TerminalInfoString(TERMINAL_COMPANY));
   KV(h, "TERMINAL_NAME", TerminalInfoString(TERMINAL_NAME));
   KV(h, "TERMINAL_CONNECTED", IntegerToString(TerminalInfoInteger(TERMINAL_CONNECTED)));
   KV(h, "TERMINAL_PING_LAST", IntegerToString(TerminalInfoInteger(TERMINAL_PING_LAST)));
   KV(h, "TERMINAL_X64", IntegerToString(TerminalInfoInteger(TERMINAL_X64)));
   KV(h, "TERMINAL_MEMORY_PHYSICAL", IntegerToString(TerminalInfoInteger(TERMINAL_MEMORY_PHYSICAL)));
   KV(h, "TERMINAL_MEMORY_AVAILABLE", IntegerToString(TerminalInfoInteger(TERMINAL_MEMORY_AVAILABLE)));
   KV(h, "TERMINAL_DISK_SPACE", IntegerToString(TerminalInfoInteger(TERMINAL_DISK_SPACE)));
   KV(h, "script_version", SCRIPT_VERSION);
   KV(h, "InpMode", EnumToString(InpMode));
   KV(h, "sealed_from_epoch", IntegerToString(g_cut));
   KV(h, "sealed_from_text", IsoText(g_cut));
   KV(h, "InpSealedFrom", IntegerToString((long)InpSealedFrom));
   KV(h, "InpDoSpecs", B2S(InpDoSpecs));
   KV(h, "InpDoCoreBars", B2S(InpDoCoreBars));
   KV(h, "InpDoCoreCosts", B2S(InpDoCoreCosts));
   KV(h, "InpDoBulkBars", B2S(InpDoBulkBars));
   KV(h, "InpDoBulkCosts", B2S(InpDoBulkCosts));
   KV(h, "InpDoTickDepth", B2S(InpDoTickDepth));
   KV(h, "InpTickDaysCore", IntegerToString(InpTickDaysCore));
   KV(h, "InpTickDaysBulk", IntegerToString(InpTickDaysBulk));
   KV(h, "InpLoadBudgetSec", IntegerToString(InpLoadBudgetSec));
   KV(h, "InpLoadStallSec", IntegerToString(InpLoadStallSec));
   KV(h, "InpIgnoreMaxBars", B2S(InpIgnoreMaxBars));
   KV(h, "InpWriteM1", B2S(InpWriteM1));
   KV(h, "InpOnlySymbols", InpOnlySymbols);
   KV(h, "tick_days_core_used", IntegerToString(g_tick_days_core));
   KV(h, "tick_days_bulk_used", IntegerToString(g_tick_days_bulk));
   FileClose(h);
  }

void WriteServerTime()
  {
   int h = TxtOpenRewrite(PSmall("server_time.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write server_time.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   long ts = (long)TimeTradeServer();
   long tg = (long)TimeGMT();
   TxtWrite(h, "key\tvalue\n");
   KV(h, "TimeTradeServer", IntegerToString(ts));
   KV(h, "TimeGMT", IntegerToString(tg));
   KV(h, "TimeCurrent", IntegerToString((long)TimeCurrent()));
   KV(h, "TimeLocal", IntegerToString((long)TimeLocal()));
   KV(h, "server_minus_gmt_seconds", IntegerToString(ts - tg));
   FileClose(h);
  }

string StaticRow(const int si)
  {
   string sym = g_sym[si];
   string r = Clean(sym) + "\t";
   if(g_tier[si] == TIER_CORE)
      r = r + "core";
   else
      r = r + "bulk";
   r = r + "\t" + Clean(g_grp[si]) + "\t" + g_file[si];
   for(int i = 0; i < ArraySize(g_ip); i++)
      r = r + "\t" + CellI(sym, g_ip[i]);
   for(int i = 0; i < ArraySize(g_dp); i++)
      r = r + "\t" + CellD(sym, g_dp[i]);
   for(int i = 0; i < ArraySize(g_sp); i++)
      r = r + "\t" + CellS(sym, g_sp[i]);
   double mi = 0.0;
   double mm = 0.0;
   if(SymbolInfoMarginRate(sym, ORDER_TYPE_BUY, mi, mm))
      r = r + "\t" + DoubleToString(mi, 10) + "\t" + DoubleToString(mm, 10);
   else
      r = r + "\t\t";
   mi = 0.0;
   mm = 0.0;
   if(SymbolInfoMarginRate(sym, ORDER_TYPE_SELL, mi, mm))
      r = r + "\t" + DoubleToString(mi, 10) + "\t" + DoubleToString(mm, 10);
   else
      r = r + "\t\t";
   return r + "\n";
  }

void WriteSymbolsStatic()
  {
   int h = TxtOpenRewrite(PSmall("symbols_static.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write symbols_static.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   string head = "name\ttier\ttop_group\tfile_name";
   for(int i = 0; i < ArraySize(g_ip); i++)
      head = head + "\t" + EnumToString(g_ip[i]);
   for(int i = 0; i < ArraySize(g_dp); i++)
      head = head + "\t" + EnumToString(g_dp[i]);
   for(int i = 0; i < ArraySize(g_sp); i++)
      head = head + "\t" + EnumToString(g_sp[i]);
   head = head + "\tmargin_rate_initial_buy\tmargin_rate_maintenance_buy";
   head = head + "\tmargin_rate_initial_sell\tmargin_rate_maintenance_sell\n";
   TxtWrite(h, head);
   for(int si = 0; si < g_nsym; si++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      if(!TxtWrite(h, StaticRow(si)))
        {
         AddWarning("write error in symbols_static.tsv");
         break;
        }
      if(si % 500 == 0)
         SetStatus("symbols_static " + IntegerToString(si + 1) + "/" + IntegerToString(g_nsym));
     }
   FileClose(h);
  }

void WriteSessions()
  {
   int h = TxtOpenRewrite(PSmall("sessions.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write sessions.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "symbol\tkind\tday_of_week\tsession_index\tfrom_seconds\tto_seconds\n");
   for(int si = 0; si < g_nsym; si++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      string sym = Clean(g_sym[si]);
      string rows = "";
      for(int d = 0; d < 7; d++)
        {
         for(int kind = 0; kind < 2; kind++)
           {
            for(int idx = 0; idx < 32; idx++)
              {
               datetime t_from = 0;
               datetime t_to = 0;
               bool ok = false;
               if(kind == 0)
                  ok = SymbolInfoSessionQuote(g_sym[si], (ENUM_DAY_OF_WEEK)d, (uint)idx, t_from, t_to);
               else
                  ok = SymbolInfoSessionTrade(g_sym[si], (ENUM_DAY_OF_WEEK)d, (uint)idx, t_from, t_to);
               if(!ok)
                  break;
               string kind_text = "quote";
               if(kind == 1)
                  kind_text = "trade";
               rows = rows + sym + "\t" + kind_text + "\t" + IntegerToString(d) + "\t" +
                      IntegerToString(idx) + "\t" + IntegerToString((long)t_from) + "\t" +
                      IntegerToString((long)t_to) + "\n";
              }
           }
        }
      if(!TxtWrite(h, rows))
        {
         AddWarning("write error in sessions.tsv");
         break;
        }
     }
   FileClose(h);
  }

void WriteSnapshot()
  {
   int h = TxtOpenRewrite(PSealed("specs_snapshot.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write specs_snapshot.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "symbol\tSYMBOL_BID\tSYMBOL_ASK\tSYMBOL_LAST\tSYMBOL_TRADE_TICK_VALUE\tSYMBOL_TRADE_TICK_VALUE_PROFIT\tSYMBOL_TRADE_TICK_VALUE_LOSS\tSYMBOL_SESSION_OPEN\tSYMBOL_SESSION_CLOSE\tSYMBOL_BIDHIGH\tSYMBOL_BIDLOW\tSYMBOL_ASKHIGH\tSYMBOL_ASKLOW\tSYMBOL_TIME\n");
   for(int si = 0; si < g_nsym; si++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      string s = g_sym[si];
      string r = Clean(s) + "\t" + CellD(s, SYMBOL_BID) + "\t" + CellD(s, SYMBOL_ASK) + "\t" +
                 CellD(s, SYMBOL_LAST) + "\t" + CellD(s, SYMBOL_TRADE_TICK_VALUE) + "\t" +
                 CellD(s, SYMBOL_TRADE_TICK_VALUE_PROFIT) + "\t" + CellD(s, SYMBOL_TRADE_TICK_VALUE_LOSS) + "\t" +
                 CellD(s, SYMBOL_SESSION_OPEN) + "\t" + CellD(s, SYMBOL_SESSION_CLOSE) + "\t" +
                 CellD(s, SYMBOL_BIDHIGH) + "\t" + CellD(s, SYMBOL_BIDLOW) + "\t" +
                 CellD(s, SYMBOL_ASKHIGH) + "\t" + CellD(s, SYMBOL_ASKLOW) + "\t" +
                 CellI(s, SYMBOL_TIME) + "\n";
      if(!TxtWrite(h, r))
        {
         AddWarning("write error in specs_snapshot.tsv");
         break;
        }
     }
   FileClose(h);
  }

void WriteCalcChecks()
  {
   int h = TxtOpenRewrite(PSealed("calc_checks.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write calc_checks.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "symbol\tvolume_min\task\ttick_size\tprice_close\tmargin_buy\tprofit_buy_one_tick\n");
   for(int si = 0; si < g_nsym; si++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      if(g_custom[si] || g_disabled[si])
         continue;
      string s = g_sym[si];
      double ask = SymbolInfoDouble(s, SYMBOL_ASK);
      if(!(ask > 0.0))
         continue;
      double vol = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN);
      double tsz = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
      double pc = ask + tsz;
      double mg = 0.0;
      double pf = 0.0;
      string mgs = "";
      string pfs = "";
      if(vol > 0.0 && OrderCalcMargin(ORDER_TYPE_BUY, s, vol, ask, mg))
         mgs = DoubleToString(mg, 6);
      if(vol > 0.0 && tsz > 0.0 && OrderCalcProfit(ORDER_TYPE_BUY, s, vol, ask, pc, pf))
         pfs = DoubleToString(pf, 6);
      string r = Clean(s) + "\t" + DoubleToString(vol, 8) + "\t" + DoubleToString(ask, 10) + "\t" +
                 DoubleToString(tsz, 10) + "\t" + DoubleToString(pc, 10) + "\t" + mgs + "\t" + pfs + "\n";
      if(!TxtWrite(h, r))
        {
         AddWarning("write error in calc_checks.tsv");
         break;
        }
     }
   FileClose(h);
  }

void WriteDeals()
  {
   int h = TxtOpenRewrite(PSmall("deals_costs.tsv"));
   if(h == INVALID_HANDLE)
     {
      AddWarning("cannot write deals_costs.tsv, error " + IntegerToString(GetLastError()));
      return;
     }
   TxtWrite(h, "time\tsymbol\ttype\tentry\tvolume\tcommission\tfee\tswap\tprice\n");
   datetime from_d = D'2015.01.01 00:00';
   datetime to_d = TimeCurrent() + 2 * 86400;
   if(!HistorySelect(from_d, to_d))
     {
      LogMsg("HistorySelect failed, error " + IntegerToString(GetLastError()) + " (deals_costs.tsv has only a header)");
      FileClose(h);
      return;
     }
   int total = HistoryDealsTotal();
   int written = 0;
   for(int i = 0; i < total; i++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0)
         continue;
      string s = HistoryDealGetString(tk, DEAL_SYMBOL);
      if(s == "")
         continue;
      long tm = HistoryDealGetInteger(tk, DEAL_TIME);
      string price_txt = "";
      if(tm < g_cut)
         price_txt = DoubleToString(HistoryDealGetDouble(tk, DEAL_PRICE), 10);
      string r = IntegerToString(tm) + "\t" + Clean(s) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_TYPE)) + "\t" +
                 IntegerToString(HistoryDealGetInteger(tk, DEAL_ENTRY)) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_VOLUME), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_COMMISSION), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_FEE), 8) + "\t" +
                 DoubleToString(HistoryDealGetDouble(tk, DEAL_SWAP), 8) + "\t" + price_txt + "\n";
      TxtWrite(h, r);
      written++;
     }
   FileClose(h);
   LogMsg("deals_costs.tsv: " + IntegerToString(written) + " deals written");
  }

void StageSpecs()
  {
   g_stage_text = "Stage: specs";
   LogMsg("== stage specs ==");
   SetStatus("account, terminal, server time");
   WriteAccount();
   WriteTerminal();
   WriteServerTime();
   WriteSymbolsStatic();
   if(!g_stop)
     {
      SetStatus("sessions");
      WriteSessions();
     }
   if(!g_stop)
     {
      SetStatus("sealed snapshot and calc checks");
      WriteSnapshot();
      WriteCalcChecks();
     }
   if(!g_stop)
     {
      SetStatus("deal history");
      WriteDeals();
     }
   g_stages_run = g_stages_run + "specs ";
  }

//+------------------------------------------------------------------+
//| history loading                                                  |
//+------------------------------------------------------------------+
string LoadCodeText(const int c)
  {
   if(c == LC_LOADED)
      return "loaded";
   if(c == LC_ALREADY)
      return "already_enough";
   if(c == LC_BUDGET)
      return "time_budget";
   if(c == LC_STALLED)
      return "stalled";
   if(c == LC_MAXBARS)
      return "maxbars";
   if(c == LC_STOPPED)
      return "stopped";
   if(c == LC_NOSERVER)
      return "no_server_first_date";
   return "unknown";
  }

long GetServerFirst(const string sym)
  {
   long v = 0;
   long t0 = NowMs();
   while(!IsStopped())
     {
      v = 0;
      if(SeriesInfoInteger(sym, PERIOD_M1, SERIES_SERVER_FIRSTDATE, v) && v > 0)
         return v;
      if(NowMs() - t0 > 30000)
         break;
      Sleep(100);
     }
   return 0;
  }

int LoadHistory(const string sym, const ENUM_TIMEFRAMES tf, const long server_first,
                long &reached_first, double &secs)
  {
   long t0 = NowMs();
   reached_first = 0;
   secs = 0.0;
   long maxbars = (long)TerminalInfoInteger(TERMINAL_MAXBARS);
   long target = server_first + (long)PeriodSeconds(tf);
   if(tf == PERIOD_D1)
      target = target + 86400;
   long first_prev = 0;
   int bars_prev = 0;
   long last_prog = NowMs();
   int iter = 0;
   int code = LC_STALLED;
   datetime times[];
   while(true)
     {
      if(IsStopped())
        {
         code = LC_STOPPED;
         break;
        }
      if(NowMs() - t0 > (long)InpLoadBudgetSec * 1000)
        {
         code = LC_BUDGET;
         break;
        }
      long w0 = NowMs();
      while(SeriesInfoInteger(sym, tf, SERIES_SYNCHRONIZED) == 0 && !IsStopped() && NowMs() - w0 < 15000)
         Sleep(20);
      int bars = Bars(sym, tf);
      long fd = 0;
      if(bars > 0)
        {
         if(SeriesInfoInteger(sym, tf, SERIES_FIRSTDATE, fd) && fd > 0)
            reached_first = fd;
         else
            fd = 0;
         if(fd > 0 && fd <= target)
           {
            if(iter == 0)
               code = LC_ALREADY;
            else
               code = LC_LOADED;
            break;
           }
         if((long)bars >= maxbars)
           {
            code = LC_MAXBARS;
            break;
           }
        }
      bool progressed = false;
      if(fd > 0 && (first_prev == 0 || fd < first_prev))
        {
         first_prev = fd;
         progressed = true;
        }
      if(bars > bars_prev)
        {
         bars_prev = bars;
         progressed = true;
        }
      if(progressed)
         last_prog = NowMs();
      else
         if(NowMs() - last_prog > (long)InpLoadStallSec * 1000)
           {
            code = LC_STALLED;
            break;
           }
      //--- the server's first date can be a non-trading day or earlier than the session open:
      //--- accept a first bar within 5 days of it once nothing has moved for 3 seconds
      if(fd > 0 && fd <= server_first + 432000 && NowMs() - last_prog > 3000)
        {
         code = LC_LOADED;
         break;
        }
      int copied = CopyTime(sym, tf, bars, 100, times);
      if(copied <= 0)
         Sleep(250);
      else
         Sleep(10);
      iter++;
     }
   secs = (double)(NowMs() - t0) / 1000.0;
   return code;
  }

int ForceBuild(const string sym, const ENUM_TIMEFRAMES tf, double &secs)
  {
   long t0 = NowMs();
   datetime tt[];
   CopyTime(sym, tf, 0, 1, tt);
   long w0 = NowMs();
   while(SeriesInfoInteger(sym, tf, SERIES_SYNCHRONIZED) == 0 && !IsStopped() && NowMs() - w0 < 10000)
      Sleep(50);
   secs = (double)(NowMs() - t0) / 1000.0;
   if(IsStopped())
      return LC_STOPPED;
   return LC_NOSERVER;
  }

//+------------------------------------------------------------------+
//| bar block writer                                                 |
//+------------------------------------------------------------------+
bool ToPts(const double price, const double pnt, long &pts)
  {
   double q = price / pnt;
   if(!MathIsValidNumber(q))
      return false;
   if(MathAbs(q) >= 2000000000.0)
      return false;
   double r = MathRound(q);
   if(MathAbs(r) >= 2000000000.0)
      return false;
   pts = (long)r;
   if(MathAbs((double)pts * pnt - price) > pnt * 1e-6 + 1e-12)
      return false;
   return true;
  }

bool Fits32(const long v)
  {
   return (v >= -2147483647 && v <= 2147483647);
  }

bool WriteBlock(const int h, const int start, const int cnt, const double pnt, const int dg)
  {
   if(cnt <= 0)
      return true;
   bool enc1 = (pnt > 0.0 && MathIsValidNumber(pnt));
   if(enc1)
     {
      ArrayResize(g_b_time, cnt);
      ArrayResize(g_b_o, cnt);
      ArrayResize(g_b_h, cnt);
      ArrayResize(g_b_l, cnt);
      ArrayResize(g_b_c, cnt);
      long prev_c = 0;
      for(int i = 0; i < cnt; i++)
        {
         int k = start + i;
         long po = 0;
         long ph = 0;
         long pl = 0;
         long pc = 0;
         if(!ToPts(g_a_open[k], pnt, po) || !ToPts(g_a_high[k], pnt, ph) ||
            !ToPts(g_a_low[k], pnt, pl) || !ToPts(g_a_close[k], pnt, pc))
           {
            enc1 = false;
            break;
           }
         long d_o = po;
         if(i > 0)
            d_o = po - prev_c;
         long d_h = ph - po;
         long d_l = pl - po;
         long d_c = pc - po;
         if(!Fits32(d_o) || !Fits32(d_h) || !Fits32(d_l) || !Fits32(d_c))
           {
            enc1 = false;
            break;
           }
         g_b_o[i] = (int)d_o;
         g_b_h[i] = (int)d_h;
         g_b_l[i] = (int)d_l;
         g_b_c[i] = (int)d_c;
         if(i == 0)
            g_b_time[i] = g_a_time[k];
         else
            g_b_time[i] = g_a_time[k] - g_a_time[k - 1];
         prev_c = pc;
        }
     }
   int enc = 2;
   if(enc1)
      enc = 1;
   if(FileWriteInteger(h, BARS_MAGIC, INT_VALUE) != 4)
      return false;
   if(FileWriteInteger(h, enc, INT_VALUE) != 4)
      return false;
   if(FileWriteInteger(h, cnt, INT_VALUE) != 4)
      return false;
   if(FileWriteInteger(h, dg, INT_VALUE) != 4)
      return false;
   if(FileWriteDouble(h, pnt) != 8)
      return false;
   uint want = (uint)cnt;
   if(enc == 1)
     {
      if(FileWriteArray(h, g_b_time, 0, cnt) != want)
         return false;
      if(FileWriteArray(h, g_b_o, 0, cnt) != want)
         return false;
      if(FileWriteArray(h, g_b_h, 0, cnt) != want)
         return false;
      if(FileWriteArray(h, g_b_l, 0, cnt) != want)
         return false;
      if(FileWriteArray(h, g_b_c, 0, cnt) != want)
         return false;
     }
   else
     {
      if(FileWriteArray(h, g_a_time, start, cnt) != want)
         return false;
      if(FileWriteArray(h, g_a_open, start, cnt) != want)
         return false;
      if(FileWriteArray(h, g_a_high, start, cnt) != want)
         return false;
      if(FileWriteArray(h, g_a_low, start, cnt) != want)
         return false;
      if(FileWriteArray(h, g_a_close, start, cnt) != want)
         return false;
     }
   if(FileWriteArray(h, g_a_tv, start, cnt) != want)
      return false;
   if(FileWriteArray(h, g_a_sp, start, cnt) != want)
      return false;
   if(FileWriteArray(h, g_a_rv, start, cnt) != want)
      return false;
   g_u_blocks++;
   if(enc == 2)
      g_u_float_blocks++;
   return true;
  }

//+------------------------------------------------------------------+
//| spread statistics                                                |
//+------------------------------------------------------------------+
int HistQuantile(int &hist[], const int base, const long n, const int pct)
  {
   long idx = ((long)pct * (n - 1)) / 100;
   long cum = 0;
   for(int v = 0; v < HIST_W; v++)
     {
      cum += hist[base + v];
      if(cum > idx)
         return v;
     }
   return SPREAD_CAP;
  }

void SpreadStatsYear(const string sym, const int yr, const int n)
  {
   ArrayInitialize(g_hist_m1, 0);
   for(int hr = 0; hr < 24; hr++)
     {
      g_hs_n[hr] = 0;
      g_hs_sum[hr] = 0.0;
      g_hs_min[hr] = 2147483647;
      g_hs_max[hr] = 0;
     }
   for(int i = 0; i < n; i++)
     {
      int hr = (int)((g_a_time[i] / 3600) % 24);
      int sp = g_a_sp[i];
      if(sp < 0)
         sp = 0;
      int c = sp;
      if(c > SPREAD_CAP)
         c = SPREAD_CAP;
      g_hist_m1[hr * HIST_W + c]++;
      g_hs_n[hr]++;
      g_hs_sum[hr] += (double)sp;
      if(sp < g_hs_min[hr])
         g_hs_min[hr] = sp;
      if(sp > g_hs_max[hr])
         g_hs_max[hr] = sp;
     }
   for(int hr = 0; hr < 24; hr++)
     {
      if(g_hs_n[hr] <= 0)
         continue;
      int base = hr * HIST_W;
      long cnt = g_hs_n[hr];
      g_u_spread_rows = g_u_spread_rows + Clean(sym) + "\t" + IntegerToString(yr) + "\t" +
                        IntegerToString(hr) + "\t" + IntegerToString(cnt) + "\t" +
                        IntegerToString(g_hs_min[hr]) + "\t" +
                        IntegerToString(HistQuantile(g_hist_m1, base, cnt, 50)) + "\t" +
                        DoubleToString(g_hs_sum[hr] / (double)cnt, 6) + "\t" +
                        IntegerToString(HistQuantile(g_hist_m1, base, cnt, 90)) + "\t" +
                        IntegerToString(g_hs_max[hr]) + "\n";
     }
  }

//+------------------------------------------------------------------+
//| one unit = one symbol and one timeframe                          |
//+------------------------------------------------------------------+
void UnitReset()
  {
   g_u_n_total = 0;
   g_u_n_pre = 0;
   g_u_n_sealed = 0;
   g_u_first_time = 0;
   g_u_last_pre = 0;
   g_u_prev_pre = -1;
   g_u_max_gap = 0;
   g_u_last_t = -1;
   g_u_blocks = 0;
   g_u_float_blocks = 0;
   g_u_bpy = "";
   g_u_spread_rows = "";
   g_u_h_pre = INVALID_HANDLE;
   g_u_h_sea = INVALID_HANDLE;
  }

void CloseUnitHandles()
  {
   if(g_u_h_pre != INVALID_HANDLE)
      FileClose(g_u_h_pre);
   if(g_u_h_sea != INVALID_HANDLE)
      FileClose(g_u_h_sea);
   g_u_h_pre = INVALID_HANDLE;
   g_u_h_sea = INVALID_HANDLE;
  }

void FreeUnitArrays()
  {
   ArrayFree(g_rates);
   ArrayFree(g_a_time);
   ArrayFree(g_a_open);
   ArrayFree(g_a_high);
   ArrayFree(g_a_low);
   ArrayFree(g_a_close);
   ArrayFree(g_a_tv);
   ArrayFree(g_a_sp);
   ArrayFree(g_a_rv);
   ArrayFree(g_b_time);
   ArrayFree(g_b_o);
   ArrayFree(g_b_h);
   ArrayFree(g_b_l);
   ArrayFree(g_b_c);
  }

void AppendInventory(const int si, const int ti, const bool ok, const string err,
                     const long srv_first, const string lct, const double secs, const string dest)
  {
   string cell[21];
   for(int ci = 0; ci < 21; ci++)
      cell[ci] = "";
   string tier_txt = "bulk";
   if(g_tier[si] == TIER_CORE)
      tier_txt = "core";
   string st = "failed";
   if(ok)
      st = "done";
   cell[0] = Clean(g_sym[si]);
   cell[1] = g_file[si];
   cell[2] = tier_txt;
   cell[3] = g_tf_name[ti];
   cell[4] = st;
   if(ok)
     {
      cell[5] = IntegerToString(g_u_n_total);
      cell[6] = IntegerToString(g_u_n_pre);
      cell[7] = IntegerToString(g_u_n_sealed);
      if(g_u_n_pre > 0)
        {
         cell[8] = IntegerToString(g_u_first_time);
         cell[9] = IsoText(g_u_first_time);
         cell[10] = IntegerToString(g_u_last_pre);
         cell[11] = IsoText(g_u_last_pre);
         cell[12] = g_u_bpy;
         cell[13] = IntegerToString(g_u_max_gap);
        }
      cell[17] = IntegerToString(g_u_blocks);
      cell[18] = IntegerToString(g_u_float_blocks);
     }
   if(srv_first > 0)
      cell[14] = IntegerToString(srv_first);
   cell[15] = lct;
   cell[16] = DoubleToString(secs, 1);
   cell[19] = dest;
   cell[20] = Clean(err);
   string row = "";
   for(int c = 0; c < 21; c++)
     {
      if(c > 0)
         row = row + "\t";
      row = row + cell[c];
     }
   row = row + "\n";
   TxtEnsureHeader(PSmall("inventory_bars.tsv"), INV_HEADER);
   if(!TxtAppend(PSmall("inventory_bars.tsv"), row))
      AddWarning("cannot append to inventory_bars.tsv, error " + IntegerToString(GetLastError()));
   InvSet(cell[0], g_tf_name[ti], st);
  }

string DoYears(const string sym, const ENUM_TIMEFRAMES tf, const bool m1_stats, const bool write_files,
               const string pre_tmp, const string sea_tmp,
               const double pnt, const int dg, const long first_date)
  {
   int y0 = YearOf(first_date);
   int y1 = YearOf(g_now);
   if(y1 < y0)
      y1 = y0;
   long w0 = NowMs();
   while(SeriesInfoInteger(sym, tf, SERIES_SYNCHRONIZED) == 0 && !IsStopped() && NowMs() - w0 < 10000)
      Sleep(20);
   for(int yy = y0; yy <= y1; yy++)
     {
      if(IsStopped())
         return "STOPPED";
      datetime ys = YearStart(yy);
      datetime ye = YearStart(yy + 1) - 1;
      int expected = 0;
      int copied = -1;
      bool got = false;
      bool seen_pos = false;
      for(int attempt = 0; attempt < 4 && !got; attempt++)
        {
         if(attempt > 0)
           {
            Sleep(300);
            if(IsStopped())
               return "STOPPED";
           }
         expected = Bars(sym, tf, ys, ye);
         if(expected <= 0)
            continue;
         seen_pos = true;
         ResetLastError();
         copied = CopyRates(sym, tf, ys, ye, g_rates);
         if(copied == expected)
            got = true;
        }
      if(!got)
        {
         if(!seen_pos)
            continue;
         return "CopyRates year " + IntegerToString(yy) + ": got " + IntegerToString(copied) +
                " expected " + IntegerToString(expected) + " error " + IntegerToString(GetLastError());
        }
      int n = copied;
      if(ArrayResize(g_a_time, n) != n || ArrayResize(g_a_open, n) != n ||
         ArrayResize(g_a_high, n) != n || ArrayResize(g_a_low, n) != n ||
         ArrayResize(g_a_close, n) != n || ArrayResize(g_a_tv, n) != n ||
         ArrayResize(g_a_sp, n) != n || ArrayResize(g_a_rv, n) != n)
         return "out of memory in year " + IntegerToString(yy);
      for(int i = 0; i < n; i++)
        {
         g_a_time[i] = (long)g_rates[i].time;
         g_a_open[i] = g_rates[i].open;
         g_a_high[i] = g_rates[i].high;
         g_a_low[i] = g_rates[i].low;
         g_a_close[i] = g_rates[i].close;
         g_a_tv[i] = g_rates[i].tick_volume;
         g_a_sp[i] = g_rates[i].spread;
         g_a_rv[i] = g_rates[i].real_volume;
        }
      ArrayFree(g_rates);
      //--- strictly increasing time, gaps (pre-sealed only)
      long prev = g_u_last_t;
      for(int i = 0; i < n; i++)
        {
         long t = g_a_time[i];
         if(t <= prev)
           {
            string when = "";
            if(t < g_cut)
               when = " (" + IsoText(t) + ")";
            return "time not strictly increasing in year " + IntegerToString(yy) + " at bar " +
                   IntegerToString(i) + when;
           }
         prev = t;
         if(t < g_cut)
           {
            if(g_u_prev_pre >= 0)
              {
               long gap = t - g_u_prev_pre;
               if(gap > g_u_max_gap)
                  g_u_max_gap = gap;
              }
            g_u_prev_pre = t;
           }
        }
      g_u_last_t = prev;
      //--- first index with time >= cut
      int lo = 0;
      int hi = n;
      while(lo < hi)
        {
         int mid = (lo + hi) / 2;
         if(g_a_time[mid] >= g_cut)
            hi = mid;
         else
            lo = mid + 1;
        }
      int icut = lo;
      int nsea = n - icut;
      if(icut > 0)
        {
         if(write_files)
           {
            if(g_u_h_pre == INVALID_HANDLE)
              {
               ResetLastError();
               g_u_h_pre = FileOpen(pre_tmp, FILE_WRITE | FILE_BIN | FILE_COMMON);
               if(g_u_h_pre == INVALID_HANDLE)
                  return "cannot create pre-sealed file, error " + IntegerToString(GetLastError());
              }
            if(!WriteBlock(g_u_h_pre, 0, icut, pnt, dg))
               return "write error (pre-sealed) in year " + IntegerToString(yy) + ", error " + IntegerToString(GetLastError());
           }
         g_u_n_pre += icut;
         g_u_last_pre = g_a_time[icut - 1];
         if(g_u_bpy != "")
            g_u_bpy = g_u_bpy + ";";
         g_u_bpy = g_u_bpy + IntegerToString(yy) + ":" + IntegerToString(icut);
        }
      if(nsea > 0)
        {
         if(write_files)
           {
            if(g_u_h_sea == INVALID_HANDLE)
              {
               ResetLastError();
               g_u_h_sea = FileOpen(sea_tmp, FILE_WRITE | FILE_BIN | FILE_COMMON);
               if(g_u_h_sea == INVALID_HANDLE)
                  return "cannot create sealed file, error " + IntegerToString(GetLastError());
              }
            if(!WriteBlock(g_u_h_sea, icut, nsea, pnt, dg))
               return "write error (sealed) in year " + IntegerToString(yy) + ", error " + IntegerToString(GetLastError());
           }
         g_u_n_sealed += nsea;
        }
      if(g_u_first_time == 0)
         g_u_first_time = g_a_time[0];
      g_u_n_total += n;
      if(m1_stats)
         SpreadStatsYear(sym, yy, n);
     }
   return "";
  }

bool ExportUnit(const int si, const int ti, const long srv_first, long &eff_first)
  {
   string sym = g_sym[si];
   string tfn = g_tf_name[ti];
   ENUM_TIMEFRAMES tf = g_tf_val[ti];
   string dest = DIR_BULK;
   if(g_tier[si] == TIER_CORE && ti <= 2)
      dest = DIR_LOCAL;
   bool write_files = true;
   if(ti == 0 && !InpWriteM1 && !g_m1)
     {
      write_files = false;
      dest = "stats_only";
     }
   string leaf = "\\bars\\" + tfn + "\\" + g_file[si] + ".bars";
   string pre_final = g_root + "\\" + DIR_BULK + leaf;
   if(g_tier[si] == TIER_CORE && ti <= 2)
      pre_final = g_root + "\\" + DIR_LOCAL + leaf;
   string sea_final = g_root + "\\" + DIR_SEALED + leaf;
   string pre_tmp = pre_final + ".tmp";
   string sea_tmp = sea_final + ".tmp";
   DeleteQuiet(pre_final);
   DeleteQuiet(pre_tmp);
   DeleteQuiet(sea_final);
   DeleteQuiet(sea_tmp);
   UnitReset();
   long reached = 0;
   double secs = 0.0;
   int lc = LC_NOSERVER;
   //--- H1 (index 3) is the anchor: it is loaded first and downloads the whole history.
   //--- Every other timeframe aims at the first hour that H1 actually has.
   long eff = eff_first;
   if(ti != 3)
     {
      long h1_first = 0;
      if(SeriesInfoInteger(sym, PERIOD_H1, SERIES_FIRSTDATE, h1_first) && h1_first > 0)
         eff = h1_first + 3600;
     }
   if(srv_first > 0)
     {
      lc = LoadHistory(sym, tf, eff, reached, secs);
      if(ti == 3 && (lc == LC_STALLED || lc == LC_BUDGET) && reached > eff_first)
         eff_first = reached;
     }
   else
      lc = ForceBuild(sym, tf, secs);
   string lct = LoadCodeText(lc);
   if(lc == LC_STOPPED || IsStopped())
     {
      g_stop = true;
      return false;
     }
   //--- a non-anchor timeframe that is not fully built yet is not exported half-done: retry later
   if(ti != 3 && srv_first > 0 && (lc == LC_STALLED || lc == LC_BUDGET))
     {
      string inc = "history for this timeframe is not fully built yet (load: " + lct + "); run the script again";
      AppendInventory(si, ti, false, inc, srv_first, lct, secs, dest);
      LogMsg("  " + sym + " " + tfn + " FAILED: " + inc);
      FreeUnitArrays();
      return false;
     }
   double pnt = SymbolInfoDouble(sym, SYMBOL_POINT);
   int dg = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
   long first_date = 0;
   string err = "";
   if(!SeriesInfoInteger(sym, tf, SERIES_FIRSTDATE, first_date) || first_date <= 0)
      err = "no bars available (load: " + lct + ")";
   else
      err = DoYears(sym, tf, (g_tier[si] == TIER_CORE && ti == 0), write_files, pre_tmp, sea_tmp, pnt, dg, first_date);
   if(err == "STOPPED")
     {
      CloseUnitHandles();
      DeleteQuiet(pre_tmp);
      DeleteQuiet(sea_tmp);
      FreeUnitArrays();
      g_stop = true;
      return false;
     }
   bool ok = (err == "");
   if(ok && g_u_n_total <= 0)
     {
      ok = false;
      err = "no bars copied (load: " + lct + ")";
     }
   CloseUnitHandles();
   if(ok && write_files && g_u_n_pre > 0)
     {
      ResetLastError();
      if(!FileMove(pre_tmp, FILE_COMMON, pre_final, FILE_COMMON | FILE_REWRITE))
        {
         ok = false;
         err = "FileMove failed (pre-sealed), error " + IntegerToString(GetLastError());
        }
     }
   if(ok && write_files && g_u_n_sealed > 0)
     {
      ResetLastError();
      if(!FileMove(sea_tmp, FILE_COMMON, sea_final, FILE_COMMON | FILE_REWRITE))
        {
         ok = false;
         err = "FileMove failed (sealed), error " + IntegerToString(GetLastError());
        }
     }
   if(!ok)
     {
      DeleteQuiet(pre_tmp);
      DeleteQuiet(sea_tmp);
      DeleteQuiet(pre_final);
      DeleteQuiet(sea_final);
     }
   if(ok && g_u_spread_rows != "")
     {
      TxtEnsureHeader(PSmall("spread_by_year_hour_m1.tsv"), SPREAD_M1_HEADER);
      if(!TxtAppend(PSmall("spread_by_year_hour_m1.tsv"), g_u_spread_rows))
         AddWarning("cannot append to spread_by_year_hour_m1.tsv for " + sym);
     }
   AppendInventory(si, ti, ok, err, srv_first, lct, secs, dest);
   if(ok && ti == 0 && write_files && g_u_n_pre > 0)
     {
      g_m1_files++;
      g_m1_bars += g_u_n_pre;
     }
   if(ok)
      LogMsg("  " + sym + " " + tfn + " done: " + IntegerToString(g_u_n_total) + " bars (" +
             IntegerToString(g_u_n_pre) + " pre-sealed, " + IntegerToString(g_u_n_sealed) +
             " sealed), load " + lct + ", " + DoubleToString(secs, 1) + " s");
   else
      LogMsg("  " + sym + " " + tfn + " FAILED: " + err);
   FreeUnitArrays();
   return ok;
  }

void ProcessSymbolBars(const int si, const int first_ti, const int idx, const int total)
  {
   string sym = g_sym[si];
   bool was_sel = (SymbolInfoInteger(sym, SYMBOL_SELECT) != 0);
   ResetLastError();
   bool sel_ok = SymbolSelect(sym, true);
   int sel_err = GetLastError();
   long srv_first = 0;
   if(sel_ok)
      srv_first = GetServerFirst(sym);
   long eff_first = srv_first;
   //--- M1 short list run: load the H1 history first (not exported), so that M1 aims at the first H1 hour like in the full run
   if(g_m1 && srv_first > 0)
     {
      long h1_reached = 0;
      double h1_secs = 0.0;
      LoadHistory(sym, PERIOD_H1, srv_first, h1_reached, h1_secs);
      LogMsg("  " + sym + " H1 loaded as anchor only (not exported), " + DoubleToString(h1_secs, 1) + " s");
     }
   for(int oi = 0; oi < NUM_TF; oi++)
     {
      int ti = g_tf_order[oi];
      if(ti < first_ti)
         continue;
      if(g_m1 && ti != 0)
         continue;
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      if(IsDone(sym, g_tf_name[ti]))
         continue;
      SetStatus("[" + IntegerToString(idx) + "/" + IntegerToString(total) + "] " + sym + " " + g_tf_name[ti]);
      if(!sel_ok)
        {
         UnitReset();
         AppendInventory(si, ti, false, "SymbolSelect failed, error " + IntegerToString(sel_err), 0, "", 0.0, "");
         LogMsg("  " + sym + " " + g_tf_name[ti] + " FAILED: SymbolSelect failed");
         continue;
        }
      ExportUnit(si, ti, srv_first, eff_first);
      if(g_stop)
         break;
     }
   if(!was_sel)
      SymbolSelect(sym, false);
  }

void StageBars(const int tier)
  {
   string stg = "core bars";
   int cnt = g_core_n;
   int first_ti = 0;
   if(tier == TIER_BULK)
     {
      stg = "bulk bars";
      cnt = g_bulk_n;
      first_ti = 3;
     }
   g_stage_text = "Stage: " + stg;
   LogMsg("== stage " + stg + ": " + IntegerToString(cnt) + " symbols ==");
   if(!g_bars_ok)
     {
      LogMsg("skipped: Max bars in chart is too small (see the warning)");
      return;
     }
   for(int k = 0; k < cnt; k++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      int si = g_core_list[k];
      if(tier == TIER_BULK)
         si = g_bulk_list[k];
      bool pending = false;
      for(int ti = first_ti; ti < NUM_TF; ti++)
        {
         if(g_m1 && ti != 0)
            continue;
         if(!IsDone(g_sym[si], g_tf_name[ti]))
            pending = true;
        }
      if(!pending)
         continue;
      LogMsg("[" + stg + " " + IntegerToString(k + 1) + "/" + IntegerToString(cnt) + "] " + g_sym[si]);
      ProcessSymbolBars(si, first_ti, k + 1, cnt);
      if(g_stop)
         break;
     }
   g_stages_run = g_stages_run + stg + " ";
  }

//+------------------------------------------------------------------+
//| cost stages (tick spread statistics)                             |
//+------------------------------------------------------------------+
bool CostSymbol(const int si, const int ndays, string &err)
  {
   string sym = g_sym[si];
   double pnt = SymbolInfoDouble(sym, SYMBOL_POINT);
   int dg = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
   if(!(pnt > 0.0))
     {
      err = "bad SYMBOL_POINT";
      return false;
     }
   ArrayInitialize(g_hist_tick, 0);
   for(int b = 0; b < 168; b++)
     {
      g_tb_n[b] = 0;
      g_tb_days[b] = 0;
      g_tb_lastday[b] = -1;
      g_tb_sum[b] = 0.0;
      g_tb_max[b] = 0;
      g_tb_sw[b] = 0.0;
      g_tb_w[b] = 0.0;
     }
   string day_rows = "";
   int err_days = 0;
   long neg = 0;
   long total_ticks = 0;
   long today = (g_now / 86400) * 86400;
   for(int d = 0; d < ndays; d++)
     {
      if(IsStopped())
        {
         err = "stopped";
         return false;
        }
      long ds = today - (long)d * 86400;
      long from_ms = ds * 1000;
      long to_ms = from_ms + 86399999;
      int n = -1;
      for(int attempt = 0; attempt < 3; attempt++)
        {
         ResetLastError();
         n = CopyTicksRange(sym, g_ticks, COPY_TICKS_INFO, (ulong)from_ms, (ulong)to_ms);
         if(n >= 0)
            break;
         if(attempt < 2)
            Sleep(500);
         if(IsStopped())
            break;
        }
      if(n < 0)
        {
         err_days++;
         err = "CopyTicksRange failed, error " + IntegerToString(GetLastError());
         ArrayFree(g_ticks);
         continue;
        }
      int nvalid = 0;
      long fmsc = 0;
      long lmsc = 0;
      int prev_b = -1;
      int prev_sp = 0;
      long prev_msc = 0;
      for(int k = 0; k < n; k++)
        {
         long msc = (long)g_ticks[k].time_msc;
         if(k == 0 || msc < fmsc)
            fmsc = msc;
         if(k == 0 || msc > lmsc)
            lmsc = msc;
         double bid = g_ticks[k].bid;
         double ask = g_ticks[k].ask;
         if(!(bid > 0.0 && ask > 0.0))
            continue;
         nvalid++;
         long t = (long)g_ticks[k].time;
         int wd = (int)(((t / 86400) + 3) % 7);
         int hr = (int)((t / 3600) % 24);
         int b = wd * 24 + hr;
         double raw = (ask - bid) / pnt;
         if(raw > 1000000000.0)
            raw = 1000000000.0;
         if(raw < -1000000000.0)
            raw = -1000000000.0;
         int sp = (int)MathRound(raw);
         if(sp < 0)
           {
            neg++;
            sp = 0;
           }
         int c = sp;
         if(c > SPREAD_CAP)
            c = SPREAD_CAP;
         g_hist_tick[b * HIST_W + c]++;
         g_tb_n[b]++;
         g_tb_sum[b] += (double)sp;
         if(sp > g_tb_max[b])
            g_tb_max[b] = sp;
         if(g_tb_lastday[b] != ds)
           {
            g_tb_lastday[b] = ds;
            g_tb_days[b]++;
           }
         if(prev_b >= 0)
           {
            double w = (double)(msc - prev_msc) / 1000.0;
            if(w < 0.0)
               w = 0.0;
            if(w > 60.0)
               w = 60.0;
            g_tb_sw[prev_b] += (double)prev_sp * w;
            g_tb_w[prev_b] += w;
           }
         prev_b = b;
         prev_sp = sp;
         prev_msc = msc;
        }
      total_ticks += n;
      string first_txt = "";
      string last_txt = "";
      if(n > 0)
        {
         first_txt = IntegerToString(fmsc);
         last_txt = IntegerToString(lmsc);
        }
      day_rows = day_rows + Clean(sym) + "\t" + StringSubstr(IsoText(ds), 0, 10) + "\t" +
                 IntegerToString(n) + "\t" + IntegerToString(nvalid) + "\t" + first_txt + "\t" + last_txt + "\n";
      ArrayFree(g_ticks);
     }
   if(err_days > 0)
     {
      err = IntegerToString(err_days) + " day(s) failed; " + err;
      return false;
     }
   string rows = "";
   for(int b = 0; b < 168; b++)
     {
      if(g_tb_n[b] <= 0)
         continue;
      int base = b * HIST_W;
      long cnt = g_tb_n[b];
      string tw = "";
      if(g_tb_w[b] > 0.0)
         tw = DoubleToString(g_tb_sw[b] / g_tb_w[b], 6);
      rows = rows + Clean(sym) + "\t" + IntegerToString(b / 24) + "\t" + IntegerToString(b % 24) + "\t" +
             IntegerToString(cnt) + "\t" + IntegerToString(g_tb_days[b]) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 0)) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 25)) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 50)) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 75)) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 90)) + "\t" +
             IntegerToString(HistQuantile(g_hist_tick, base, cnt, 99)) + "\t" +
             IntegerToString(g_tb_max[b]) + "\t" + DoubleToString(g_tb_sum[b] / (double)cnt, 6) + "\t" +
             tw + "\t" + DoubleToString(pnt, 10) + "\t" + IntegerToString(dg) + "\n";
     }
   TxtEnsureHeader(PSmall("spread_by_hour_ticks.tsv"), SPREAD_TICK_HEADER);
   TxtEnsureHeader(PSmall("ticks_by_day.tsv"), TICKDAY_HEADER);
   if(rows != "" && !TxtAppend(PSmall("spread_by_hour_ticks.tsv"), rows))
     {
      err = "cannot append to spread_by_hour_ticks.tsv, error " + IntegerToString(GetLastError());
      return false;
     }
   if(!TxtAppend(PSmall("ticks_by_day.tsv"), day_rows))
     {
      err = "cannot append to ticks_by_day.tsv, error " + IntegerToString(GetLastError());
      return false;
     }
   if(!TxtAppend(PState("costs_done.tsv"), Clean(sym) + "\t" + IntegerToString(ndays) + "\n"))
     {
      err = "cannot append to costs_done.tsv, error " + IntegerToString(GetLastError());
      return false;
     }
   ArrayResize(g_cd_key, g_cd_n + 1, 1024);
   g_cd_key[g_cd_n] = Clean(sym) + "\t" + IntegerToString(ndays);
   g_cd_n++;
   if(neg > 0)
      LogMsg("  " + sym + ": " + IntegerToString(neg) + " ticks with ask < bid were counted as spread 0");
   err = IntegerToString(total_ticks) + " ticks";
   return true;
  }

void StageCosts(const int tier)
  {
   string stg = "core costs";
   int cnt = g_core_n;
   int ndays = g_tick_days_core;
   if(tier == TIER_BULK)
     {
      stg = "bulk costs";
      cnt = g_bulk_n;
      ndays = g_tick_days_bulk;
     }
   g_stage_text = "Stage: " + stg;
   LogMsg("== stage " + stg + ": " + IntegerToString(cnt) + " symbols, " + IntegerToString(ndays) + " tick days ==");
   TxtEnsureHeader(PSmall("spread_by_hour_ticks.tsv"), SPREAD_TICK_HEADER);
   int nfail = 0;
   for(int k = 0; k < cnt; k++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      int si = g_core_list[k];
      if(tier == TIER_BULK)
         si = g_bulk_list[k];
      string sym = g_sym[si];
      if(CostsDone(sym, ndays))
         continue;
      SetStatus("[" + IntegerToString(k + 1) + "/" + IntegerToString(cnt) + "] " + sym);
      bool was_sel = (SymbolInfoInteger(sym, SYMBOL_SELECT) != 0);
      bool sel_ok = SymbolSelect(sym, true);
      string msg = "";
      bool ok = false;
      if(sel_ok)
         ok = CostSymbol(si, ndays, msg);
      else
         msg = "SymbolSelect failed";
      if(!was_sel)
         SymbolSelect(sym, false);
      if(g_stop || (!ok && msg == "stopped"))
        {
         g_stop = true;
         break;
        }
      if(ok)
         LogMsg("[" + stg + " " + IntegerToString(k + 1) + "/" + IntegerToString(cnt) + "] " + sym + " ok, " + msg);
      else
        {
         nfail++;
         LogMsg("[" + stg + " " + IntegerToString(k + 1) + "/" + IntegerToString(cnt) + "] " + sym + " FAILED: " + msg);
        }
     }
   LogMsg(stg + " finished, " + IntegerToString(nfail) + " symbol(s) failed");
   g_stages_run = g_stages_run + stg + " ";
  }

void StageTickDepth()
  {
   g_stage_text = "Stage: tick depth";
   LogMsg("== stage tick depth: " + IntegerToString(g_core_n) + " core symbols ==");
   TxtEnsureHeader(PSmall("tick_depth.tsv"), "symbol\tfirst_tick_time_msc\tfirst_tick_text\terror");
   ulong from_ms = (ulong)((long)D'2005.01.01 00:00' * 1000);
   int nfail = 0;
   for(int k = 0; k < g_core_n; k++)
     {
      if(IsStopped())
        {
         g_stop = true;
         break;
        }
      int si = g_core_list[k];
      string sym = g_sym[si];
      if(TickDepthDone(sym))
         continue;
      SetStatus("[" + IntegerToString(k + 1) + "/" + IntegerToString(g_core_n) + "] " + sym);
      bool was_sel = (SymbolInfoInteger(sym, SYMBOL_SELECT) != 0);
      bool sel_ok = SymbolSelect(sym, true);
      string row = "";
      bool record = false;
      if(!sel_ok)
        {
         LogMsg("  " + sym + " tick depth: SymbolSelect failed");
         nfail++;
        }
      else
        {
         ResetLastError();
         int n = CopyTicks(sym, g_ticks, COPY_TICKS_ALL, from_ms, 1);
         if(n < 0)
           {
            LogMsg("  " + sym + " tick depth: CopyTicks failed, error " + IntegerToString(GetLastError()) + " (will retry next run)");
            nfail++;
           }
         else
            if(n == 0)
              {
               row = Clean(sym) + "\t\t\tno ticks available\n";
               record = true;
              }
            else
              {
               long first_msc = (long)g_ticks[0].time_msc;
               if(first_msc / 1000 >= g_cut)
                  row = Clean(sym) + "\t\t\tinside sealed period\n";
               else
                  row = Clean(sym) + "\t" + IntegerToString(first_msc) + "\t" + IsoText(first_msc / 1000) + "." +
                        IntegerToString(first_msc % 1000, 3, '0') + "\t\n";
               record = true;
              }
         ArrayFree(g_ticks);
        }
      if(!was_sel)
         SymbolSelect(sym, false);
      if(record)
        {
         if(TxtAppend(PSmall("tick_depth.tsv"), row))
           {
            ArrayResize(g_td_sym, g_td_n + 1, 1024);
            g_td_sym[g_td_n] = Clean(sym);
            g_td_n++;
            LogMsg("  " + sym + " tick depth recorded");
           }
         else
            AddWarning("cannot append to tick_depth.tsv");
        }
     }
   LogMsg("tick depth finished, " + IntegerToString(nfail) + " symbol(s) failed");
   g_stages_run = g_stages_run + "tick depth ";
  }

//+------------------------------------------------------------------+
//| summary and run control                                          |
//+------------------------------------------------------------------+
void CountUnits(int &n_done, int &n_failed)
  {
   n_done = 0;
   n_failed = 0;
   for(int i = 0; i < g_inv_n; i++)
     {
      if(g_inv_status[i] == "done")
         n_done++;
      else
         n_failed++;
     }
  }

void WriteSummary()
  {
   int h = TxtOpenRewrite(PSmall("summary.txt"));
   if(h == INVALID_HANDLE)
     {
      LogMsg("cannot write summary.txt, error " + IntegerToString(GetLastError()));
      return;
     }
   int n_done = 0;
   int n_failed = 0;
   CountUnits(n_done, n_failed);
   long secs = (NowMs() - g_t0) / 1000;
   string s = "";
   s = s + "Mt5BotExport summary\n";
   s = s + "version: " + SCRIPT_VERSION + "\n";
   s = s + "mode: " + ModeText() + "\n";
   s = s + "sealed from (server time): " + IsoText(g_cut) + "\n";
   s = s + "stages run: " + g_stages_run + "\n";
   if(g_m1_text != "")
      s = s + g_m1_text + "\n";
   if(g_stop)
      s = s + "RUN WAS STOPPED EARLY. Start the script again to continue where it stopped.\n";
   s = s + "symbols on server: " + IntegerToString(g_nsym) + "\n";
   s = s + "bar units done: " + IntegerToString(n_done) + "\n";
   s = s + "bar units failed: " + IntegerToString(n_failed) + "\n";
   s = s + "elapsed seconds this run: " + IntegerToString(secs) + "\n";
   s = s + "warnings:\n";
   if(g_warnings == "")
      s = s + "- none\n";
   else
      s = s + g_warnings;
   s = s + "still missing (not done, bar stages):\n";
   int shown = 0;
   int missing = 0;
   for(int part = 0; part < 2; part++)
     {
      bool enabled = InpDoCoreBars;
      int cnt = g_core_n;
      int first_ti = 0;
      if(part == 1)
        {
         enabled = InpDoBulkBars;
         cnt = g_bulk_n;
         first_ti = 3;
        }
      if(!enabled)
         continue;
      for(int k = 0; k < cnt; k++)
        {
         int si = g_core_list[k];
         if(part == 1)
            si = g_bulk_list[k];
         for(int ti = first_ti; ti < NUM_TF; ti++)
           {
            if(g_m1 && ti != 0)
               continue;
            if(IsDone(g_sym[si], g_tf_name[ti]))
               continue;
            missing++;
            if(shown < 40)
              {
               s = s + "- " + Clean(g_sym[si]) + " " + g_tf_name[ti] + "\n";
               shown++;
              }
           }
        }
     }
   if(missing == 0)
      s = s + "- nothing\n";
   if(missing > shown)
      s = s + "- ... and " + IntegerToString(missing - shown) + " more (see inventory_bars.tsv)\n";
   TxtWrite(h, s);
   FileClose(h);
  }

//--- warns about listed names that are not eligible symbols on this server
void CheckOnlyList()
  {
   int pos = 1;
   int len = StringLen(g_only);
   while(pos < len)
     {
      int c = StringFind(g_only, ",", pos);
      if(c < 0)
         break;
      string tok = StringSubstr(g_only, pos, c - pos);
      pos = c + 1;
      bool hit = false;
      for(int k = 0; k < g_core_n; k++)
        {
         if(g_sym[g_core_list[k]] == tok)
            hit = true;
        }
      for(int k = 0; k < g_bulk_n; k++)
        {
         if(g_sym[g_bulk_list[k]] == tok)
            hit = true;
        }
      if(!hit)
         AddWarning("listed symbol not found or not eligible on this server: " + tok);
     }
  }

//--- plain-words result of an M1 short list run
string M1ResultText()
  {
   int n_ok = 0;
   string missing = "";
   for(int k = 0; k < g_core_n; k++)
     {
      string nm = g_sym[g_core_list[k]];
      if(IsDone(nm, "M1"))
         n_ok++;
      else
        {
         if(missing != "")
            missing = missing + ", ";
         missing = missing + Clean(nm);
        }
     }
   string t = "M1 RESULT: " + IntegerToString(n_ok) + " of " + IntegerToString(g_core_n) +
              " symbols have M1 files in the folder. This run wrote " + IntegerToString(g_m1_files) +
              " files with " + IntegerToString(g_m1_bars) + " bars before the sealed date (" + IsoText(g_cut) +
              "). Folder: Common\\Files\\" + g_root + "\\" + DIR_LOCAL + "\\bars\\M1";
   if(missing != "")
      t = t + ". NOT DONE: " + missing + ". Run the script again to retry them";
   return t;
  }

void EndRun(const string alert_text)
  {
   WriteSummary();
   LogMsg(alert_text);
   Comment("");
   if(g_log_h != INVALID_HANDLE)
     {
      FileClose(g_log_h);
      g_log_h = INVALID_HANDLE;
     }
   Alert(alert_text);
  }

//+------------------------------------------------------------------+
//| script entry                                                     |
//+------------------------------------------------------------------+
void OnStart()
  {
   g_t0 = NowMs();
   g_quick = (InpMode == QUICK_TEST);
   g_m1 = (InpMode == M1_SHORTLIST);
   g_only = NormList(InpOnlySymbols);
   if(g_only == ",")
     {
      g_only = "";
      if(g_m1)
         g_only = NormList(M1_SHORTLIST_DEFAULT);
     }
   if(g_quick)
      g_root = "mt5bot_export_quicktest";
   else
     {
      if(g_m1)
         g_root = M1_ROOT;
      else
         g_root = "mt5bot_export";
     }
   g_cut = (long)InpSealedFrom;
   g_tick_days_core = InpTickDaysCore;
   g_tick_days_bulk = InpTickDaysBulk;
   if(g_quick)
     {
      g_tick_days_core = 2;
      g_tick_days_bulk = 2;
     }
   if(g_tick_days_core < 1)
      g_tick_days_core = 1;
   if(g_tick_days_bulk < 1)
      g_tick_days_bulk = 1;
   RefreshNow();

   if(ArrayResize(g_hist_m1, 24 * HIST_W) != 24 * HIST_W || ArrayResize(g_hist_tick, 168 * HIST_W) != 168 * HIST_W)
     {
      Alert("Mt5BotExport: not enough memory to start.");
      return;
     }
   ArrayResize(g_inv_head, HT_SIZE);
   ArrayInitialize(g_inv_head, -1);

   //--- log file
   g_log_h = TxtOpenAppend(PSmall("export_log.txt"));
   if(g_log_h == INVALID_HANDLE)
     {
      Alert("Mt5BotExport: cannot create files in the Common\\Files folder, error " + IntegerToString(GetLastError()));
      return;
     }
   LogMsg("Mt5BotExport started: " + SCRIPT_VERSION + ", " + ModeText() + ", sealed from " + IsoText(g_cut));

   //--- resume state, sealed cut consistency
   LoadInventory();
   string cfg = TxtReadAll(PState("config.tsv"));
   if(cfg != "")
     {
      int pos = 0;
      int len = StringLen(cfg);
      while(pos < len)
        {
         int nl = StringFind(cfg, "\n", pos);
         if(nl < 0)
            break;
         string line = StringSubstr(cfg, pos, nl - pos);
         pos = nl + 1;
         if(Field(line, 0) == "sealed_from_epoch" && g_inv_n > 0)
           {
            long old_cut = StringToInteger(Field(line, 1));
            if(old_cut != g_cut)
              {
               EndRun("STOPPED: the export folder " + g_root + " already holds bar data made with a different sealed date (" +
                      IsoText(old_cut) + "). Use the same date, or move that folder away and start again.");
               return;
              }
           }
        }
     }
   TxtReplace(PState("config.tsv"), "key\tvalue\nsealed_from_epoch\t" + IntegerToString(g_cut) + "\nscript_version\t" +
              SCRIPT_VERSION + "\nmode\t" + EnumToString(InpMode) + "\n");
   TxtReplace(PSealed("README.txt"), "Do not send this folder to anyone. It holds the sealed period.\n");

   if(!LoadSymbols())
     {
      EndRun("STOPPED: the terminal returned no symbols. Open the Market Watch window, wait a minute and run again.");
      return;
     }
   LogMsg("symbols: " + IntegerToString(g_nsym) + ", core eligible " + IntegerToString(g_core_n) +
          ", bulk eligible " + IntegerToString(g_bulk_n));
   if(g_only != "")
     {
      LogMsg("only these symbols: " + g_only);
      CheckOnlyList();
     }
   LoadCostsDone();
   LoadTickDepthDone();

   //--- stage: specs
   if(InpDoSpecs && !g_m1 && !g_stop)
      StageSpecs();

   //--- bar export needs an unlimited chart history
   long maxbars = (long)TerminalInfoInteger(TERMINAL_MAXBARS);
   if(maxbars < MIN_MAXBARS && !InpIgnoreMaxBars)
     {
      g_bars_ok = false;
      AddWarning("Max bars in chart is " + IntegerToString(maxbars) + ": bar stages skipped");
      if(InpDoCoreBars || InpDoBulkBars)
         Alert("Bar export skipped: the setting Max bars in chart is too small. In MetaTrader open Tools > Options > Charts, set Max bars in chart to Unlimited, restart MetaTrader, then run this script again.");
     }
   else
      if(maxbars < MIN_MAXBARS)
         AddWarning("Max bars in chart is " + IntegerToString(maxbars) + " but the check was ignored: old M1 history may be missing");

   if(InpDoCoreBars && !g_stop)
     {
      RefreshNow();
      StageBars(TIER_CORE);
     }
   if(InpDoCoreCosts && !g_m1 && !g_stop)
     {
      RefreshNow();
      StageCosts(TIER_CORE);
     }
   if(InpDoTickDepth && !g_m1 && !g_stop)
      StageTickDepth();
   if(InpDoBulkBars && !g_m1 && !g_stop)
     {
      RefreshNow();
      StageBars(TIER_BULK);
     }
   if(InpDoBulkCosts && !g_m1 && !g_stop)
     {
      RefreshNow();
      StageCosts(TIER_BULK);
     }

   int n_done = 0;
   int n_failed = 0;
   CountUnits(n_done, n_failed);
   string msg = "";
   if(g_stop)
      msg = ModeText() + " STOPPED early: " + IntegerToString(n_done) + " units done, " + IntegerToString(n_failed) +
            " failed. Run the script again to continue.";
   else
      msg = ModeText() + " finished: " + IntegerToString(n_done) + " units done, " + IntegerToString(n_failed) +
            " failed. Now run the collect script.";
   if(g_m1)
     {
      g_m1_text = M1ResultText();
      LogMsg(g_m1_text);
      msg = msg + " " + g_m1_text;
     }
   EndRun(msg);
  }
//+------------------------------------------------------------------+
