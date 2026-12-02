//+------------------------------------------------------------------+
//| ExportSessions.mq5  (SCRIPT, read-only)                          |
//| Writes trading/quote sessions and margin/swap properties of all  |
//| symbols to the COMMON files folder:                              |
//|   mt5bot_sessions.csv      mt5bot_margin_rates.csv               |
//+------------------------------------------------------------------+
#property copyright "mt5bot"
#property version   "1.00"

void OnStart()
  {
   int total = SymbolsTotal(false);

   int hs = FileOpen("mt5bot_sessions.csv", FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON, ',');
   if(hs == INVALID_HANDLE)
     {
      Alert("ExportSessions: cannot open mt5bot_sessions.csv, error ", GetLastError());
      return;
     }
   int hm = FileOpen("mt5bot_margin_rates.csv", FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON, ',');
   if(hm == INVALID_HANDLE)
     {
      Alert("ExportSessions: cannot open mt5bot_margin_rates.csv, error ", GetLastError());
      FileClose(hs);
      return;
     }

   FileWrite(hs, "symbol", "kind", "day_of_week", "session_index", "from_seconds", "to_seconds");
   FileWrite(hm, "symbol",
             "initial_margin_rate_buy", "maintenance_margin_rate_buy",
             "initial_margin_rate_sell", "maintenance_margin_rate_sell",
             "swap_mode", "swap_long", "swap_short", "swap_rollover3days", "trade_calc_mode");

   int written = 0;
   for(int i = 0; i < total; i++)
     {
      string sym = SymbolName(i, false);
      if(sym == "")
         continue;

      // ---- sessions: kind 0 = quote, kind 1 = trade ----
      for(int d = 0; d < 7; d++)
        {
         for(int kind = 0; kind < 2; kind++)
           {
            for(int idx = 0; idx < 50; idx++)
              {
               datetime t_from = 0;
               datetime t_to = 0;
               bool ok = false;
               if(kind == 0)
                  ok = SymbolInfoSessionQuote(sym, (ENUM_DAY_OF_WEEK)d, (uint)idx, t_from, t_to);
               else
                  ok = SymbolInfoSessionTrade(sym, (ENUM_DAY_OF_WEEK)d, (uint)idx, t_from, t_to);
               if(!ok)
                  break;
               string kind_text = "quote";
               if(kind == 1)
                  kind_text = "trade";
               FileWrite(hs, sym, kind_text, d, idx, (long)t_from, (long)t_to);
              }
           }
        }

      // ---- margin rates, swap, calc mode ----
      double rate_i_buy = 0.0, rate_m_buy = 0.0, rate_i_sell = 0.0, rate_m_sell = 0.0;
      if(!SymbolInfoMarginRate(sym, ORDER_TYPE_BUY, rate_i_buy, rate_m_buy))
        {
         rate_i_buy = 0.0;
         rate_m_buy = 0.0;
        }
      if(!SymbolInfoMarginRate(sym, ORDER_TYPE_SELL, rate_i_sell, rate_m_sell))
        {
         rate_i_sell = 0.0;
         rate_m_sell = 0.0;
        }
      long   swap_mode  = SymbolInfoInteger(sym, SYMBOL_SWAP_MODE);
      double swap_long  = SymbolInfoDouble(sym, SYMBOL_SWAP_LONG);
      double swap_short = SymbolInfoDouble(sym, SYMBOL_SWAP_SHORT);
      long   swap_r3    = SymbolInfoInteger(sym, SYMBOL_SWAP_ROLLOVER3DAYS);
      long   calc_mode  = SymbolInfoInteger(sym, SYMBOL_TRADE_CALC_MODE);
      FileWrite(hm, sym,
                DoubleToString(rate_i_buy, 8), DoubleToString(rate_m_buy, 8),
                DoubleToString(rate_i_sell, 8), DoubleToString(rate_m_sell, 8),
                swap_mode, DoubleToString(swap_long, 8), DoubleToString(swap_short, 8),
                swap_r3, calc_mode);
      written++;
     }

   FileClose(hs);
   FileClose(hm);

   string folder = TerminalInfoString(TERMINAL_COMMONDATA_PATH);
   Print("ExportSessions: ", written, " symbols written. Common data folder: ", folder, "\\Files");
   Alert("ExportSessions finished: ", written, " symbols. Files mt5bot_sessions.csv and ",
         "mt5bot_margin_rates.csv were written to the Common\\Files folder. ",
         "Next: run_quick_test.bat.");
  }
