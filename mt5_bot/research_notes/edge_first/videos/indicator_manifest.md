# Indicator library: what is stored (manifest)

Written 2026-12-06 by the lead (O-167: "store all data of this indicators"). This file holds no third-party code. The source files are stored character for character outside this public repository, in the project's private storage, folder `owner_private/indicators/videos/`. The checksum (SHA-256) of each stored file is given so that any later copy can be proven identical. The logic of each script is written in words in the three `indicator_logic_*.md` files next to this one. Settings are the defaults of the code (D-123).

## Held: 22 scripts

| # | Script | Author | Version | How obtained | Lines | Licence line in the source | Complete on its own | Status for testing | Logic in words | SHA-256 of the stored file |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Supertrend | KivancOzbilgic | 3.0 | read through the chart-platform connection | 38 | none | yes | usable | indicator_logic_A section 1 | `0e856ec4b920f2adc6adac2efc69e9d875b0d556cd3fbb1ef245141ec64eee2b` |
| 2 | AlphaTrend | KivancOzbilgic | 3.0 | read through the chart-platform connection | 52 | Mozilla Public License 2.0 | yes | usable | indicator_logic_A section 2 | `04fa48af113037b86212c5e614d4767c63a4b03473c50263f878f9d63c3752cd` |
| 3 | Chandelier Exit | everget | not numbered in the source | pasted by the owner (O-155) | 57 | GPL-3.0 | yes | usable | indicator_logic_A section 3 | `d505921fb4b9b7933b45a443cd3c13c255b30fa6c6216e7061844d3fb62eceda` |
| 4 | CM_Ultimate_MA_MTF_V2 | ChrisMoody | not numbered (2014) | read through the chart-platform connection | 98 | none | yes | usable at the default (chart bar size); its other-bar-size switch is not verified | indicator_logic_A section 4 | `70dfa1242855f9129a2aaf97609982da6b2ad83f073ecde1061611dea67eafdc` |
| 5 | CM Sling Shot System | ChrisMoody | not numbered (2014) | read through the chart-platform connection | 46 | none | yes | usable | indicator_logic_A section 5 | `9d2ebdd8d880536d2eec5976d5ebc262b981682e7581e54412daccdb3cf8e8ad` |
| 6 | Optimized Trend Tracker | KivancOzbilgic | not numbered in the source (search showed 3.0) | pasted by the owner (O-156) | 122 | Mozilla Public License 2.0 | yes | usable | indicator_logic_B section 1 | `71b89d0071a5625b1ff0650fb12aeccbf43f493d852c8842b131f36d1a85c80c` |
| 7 | Hull Suite | InSilico | not numbered in the source | pasted by the owner (O-157) | 52 | none | yes | usable; half-length rounding to be settled by the comparison with the original | indicator_logic_B section 2 | `7d54f854626df9b4d951ca6c5aa3cb1594b46e0e7fb68182c40392c6240ed626` |
| 8 | Nadaraya-Watson: Rational Quadratic Kernel (Non-Repainting) | jdehorty | not numbered in the source | pasted by the owner (O-158) | 68 | Mozilla Public License 2.0 | yes | usable | indicator_logic_B section 3 | `b5b8f79ba25b58d36aa2e23291fa9ba203c312e1320bd213dc904d03f7e88b3f` |
| 9 | Zero-Lag MA Trend Levels | ChartPrime | not numbered in the source | pasted by the owner (O-159) | 79 | Mozilla Public License 2.0 | yes | usable | indicator_logic_B section 5 | `11fe3b96e098f7bc83c159ba37a55109981deb02255332ee2aa318eeb923b26d` |
| 10 | Pro Scalper AI | BullByte | 1.0.1 (change log in the source) | pasted by the owner (O-165) | 470 | Mozilla Public License 2.0 | yes | usable as the version of today; the version the video ran is not known (I-049) | indicator_logic_C section 3 | `161d1aab2a6c9d121c7cbffe189b5c91c8ffbc44b013ec51428cf1aa55513b45` |
| 11 | AI Trend Detector (Adaptive Signals) | Alien_Algorithms | not numbered in the source | pasted by the owner (O-160) | 424 | CC BY-NC-SA 4.0 | NO: imports two libraries not held | blocked (I-048): libraries missing; no fixed history | indicator_logic_C section 4 | `cefe544b0496090c0815ab08bf2693d47d290626d0a66b04e2fa0b73c7bd4b09` |
| 12 | Pattern Scanner AI | AlgoCode | 2.3 (comment line in the source) | pasted by the owner (O-161) | 314 | none | yes | usable | indicator_logic_C section 5 | `463861006713ae75cdbf47a8adb582ef858f9d35314d576ece891e28cab5777e` |
| 13 | AI Neural Trend Predictor | identityKa | not numbered in the source | pasted by the owner (O-164) | 104 | none | yes | usable | indicator_logic_C section 6 | `04192277285e8551fbd24d66e32d97d37e68dda7b70dd896bb7e17e8efbbb07a` |
| 14 | Support and Resistance Logistic Regression | Flux Charts (handle fluxchart) | not numbered in the source | pasted by the owner (O-169) | 258 | Mozilla Public License 2.0 | yes | usable; its score depends on where the chart's history begins | indicator_logic_C section 8 | `73bbc7ff7f832a0e50f866de514c5f4b40467b2cd4c9c7d6e0beb83d0fa01707` |
| 15 | AI-SuperTrend (KNN Machine Learning) | SatohK | not numbered in the source | pasted by the owner (O-170) | 277 | Mozilla Public License 2.0 | yes | usable | indicator_logic_C section 2 | `db93a302ccbe97b8c783fa274f9fe5c36961e1fea742b29cca89186b175e3866` |
| 16 | Machine Learning Neural Network Engine | Julien_Exe | not numbered in the source | pasted by the owner (O-171) | 366 | none in the paste | yes | usable on daily bars only (its own default refuses other bar sizes); its values depend on where the chart's history begins and on the feed's volume | indicator_logic_C section 7 | `d41d99588750a81df89271f9d366ba2ad595a46cb31b44774df0e9ffb9f046f1` |
| 17 | ICT Turtle Soup | Flux Charts (handle fluxchart) | 1.0 (the only version the connection showed on 2026-12-05); not numbered in the source | pasted by the owner (O-172); first read through the chart-platform connection on 2026-12-05 (text not kept then) | 432 | Mozilla Public License 2.0 | yes | usable on a chart smaller than its higher timeframe; the original processes only the last 4,900 bars, so its past trades depend on the loading day (I-050) | `research_notes/edge_first/ICT_three_setups_rules.md` Setup 1 | `47b3cd51e9f4e424f3725683db08703c3aa2514aeac3a9c31f0f3ec743589951` |
| 18 | ICT Unicorn | Flux Charts (handle fluxchart) | 3.0 (as the connection showed it) | read through the chart-platform connection on 2026-12-05; copy kept since, moved into the private storage on 2026-12-06; the owner's paste of 2026-12-06 (O-173) is the same text character for character (line endings aside), so no second file is kept | 1455 | Mozilla Public License 2.0 | yes | usable; the original processes only the last 3,000 bars (I-050); run once as coded in P3-0191 (rebuild checked by reading and a second port, not yet against the platform) | `research_notes/edge_first/ICT_three_setups_rules.md` Setup 3 | `a253199b1015e731ed25c8b84fee0214b2d8a387d890a58a550bf277cefe9bbf` |
| 19 | UT Bot Alerts | QuantNomad as the video gives it; no author line in the pasted source | not numbered in the source | pasted by the owner (O-174) | 42 | none | yes | usable | indicator_logic_A section 6 | `0bebd35937ee061fa849e918c47703b5bf770da468fa8d44e7aae6830346e707` |
| 20 | TMA Overlay | read from a blurred picture in the video as ArtyFXC; no author line in the pasted source | not numbered in the source | pasted by the owner (O-175) | 173 | none | yes | usable as three parts (3 Line Strike mark, engulfing mark, trend-fill side); it has no Buy / Sell signal of its own | indicator_logic_A section 7 | `00ab00f1b5be39b6d6b2df2988f4622e46ae67ff8e3995f630d5a48af9cf363b` |
| 21 | Machine Learning Adaptive SuperTrend | AlgoAlpha | not numbered in the source | pasted by the owner (O-176) | 166 | Mozilla Public License 2.0 | yes as far as read: it imports the platform's own library TradingView/ta version 7 but calls only built-in functions (to be confirmed by the comparison with the original) | usable | indicator_logic_A section 8 | `5ebc97585f9754d3702b66f847b12f90c84232e9c998ae282878dd7b337ed054` |
| 22 | Pivot Point SuperTrend | LonesomeTheBlue | not numbered in the source | pasted by the owner (O-177) | 70 | Mozilla Public License 2.0 | yes | usable | indicator_logic_A section 9 | `219a220b335b99f122d80bf811c86540efdaafd220588fea75759893ded4c46c` |

Usable for testing now: 21. Blocked: 1 (AI Trend Detector).

## Named in the videos, source not held: 5

Correction 2026-12-06 (D-129): the list given to the owner under O-154 wrongly named the three Flux Charts ICT scripts as not held; all three had been read through the connection on 2026-12-05 (C-EDGE-3) and the Unicorn text was still kept. The owner reported on 2026-12-06 (O-166) that these were not uploaded because he did not find them. They are to be looked for through his chart-platform connection, a few per day within its daily allowance. Until a source is held, nothing is taken from the script and no test uses it.

| Script | Author as the video gives it | Video |
|---|---|---|
| Ultimate RSI | LuxAlgo | tSTd_kvNFGw (rank 5) |
| Quantifica Voss | Quantifica | qgFzxaffb04 |
| SuperTrend AI (Clustering) | LuxAlgo | jK1LxA9kJ_U (#2), 7gx3OPJYazQ (tested alone) |
| ICT Silver Bullet | Flux Charts | 6K2lZiXUEto. Its logic was read through the connection on 2026-12-05 (`ICT_three_setups_rules.md` Setup 2, version 1.0); the text was not kept and is to be read again by its known id |
| Turtle Breakout | the channel of the video | H_w4c63UF2c |

Also not held: the two libraries NeuraLib (version 1) and NeuraLib_Models (version 1) by Alien_Algorithms that AI Trend Detector imports (I-048).

## Need no source
The platform's built-in studies named in the videos (Donchian Channels, EMA, RSI, Williams Alligator, ADX, Stochastic, VWAP) are standard formulas. The paid Price Action Toolkit has no open source and is not used.
