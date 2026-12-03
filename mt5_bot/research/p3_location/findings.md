# Location map (programme v1.22 s3q): part A only, descriptive, not counted

Footer of the tables: run P3-0100 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-07-30 (part A only: before the cell boundary, 2013-01-01 for the long track, 2020-01-01 for the recent track; D-046) | cost model cm-mt5-0.1 | 2026-12-03

Run P3-0100. Part A only: every series is cut at its cell's A/B boundary before any feature, signal or statistic; part B is not computed anywhere in this run. Cells: 28 (D1 15, H1 3, H4 10); instruments: 697. No registry row was written and N does not change. Cells in a column `n | mean R zero cost | t | mean R net` are, per timeframe: trades | mean R at zero cost | weekly-sum t at zero cost | mean R net of costs (pooled over the cells of the timeframe).

## Selection rule of s3q applied mechanically

Classes and pairs looked at: 20 single classes + 39 pairs = 59 per base, 9 bases = **531** (of which 529 base x class combinations have trades). Qualifying rows: **0**.

Nothing qualifies: the qualifying table is empty (`tables/loc_selection_qualifying.csv`). Rule: zero-cost part-A mean R > 0 with weekly t >= 2 and >= 300 trades in at least two of the three timeframes, and a positive mean in >= 60% of the cells with >= 50 trades; top 5 per base by t.

## Control: every bar of the cell, no signal (part A)

Mean signed move over the next 32 bars in units of A, by class. `long` = close[i+32] - close[i], `short` = the negative of it, each by the class of its own reading. Bars: class frequency. The bar-level t is optimistic (32-bar windows overlap); it is a size indicator only.

### P

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| P1 | 343,366 | -0.044 (-6.9) | -0.007 (-1.2) | 97,126 | 0.054 (4.3) | -0.183 (-16.5) | 36,232 | 0.020 (1.0) | -0.374 (-20.1) |
| P2 | 316,322 | 0.031 (4.8) | -0.013 (-2.1) | 93,126 | 0.166 (13.7) | -0.208 (-15.8) | 34,613 | -0.030 (-1.5) | -0.415 (-21.9) |
| P3 | 310,722 | 0.044 (7.0) | -0.045 (-7.1) | 94,258 | 0.215 (18.2) | -0.215 (-18.3) | 31,643 | 0.161 (7.9) | -0.161 (-7.9) |
| P4 | 332,324 | 0.013 (2.1) | -0.031 (-4.8) | 103,647 | 0.208 (15.8) | -0.166 (-13.7) | 36,795 | 0.415 (21.9) | 0.030 (1.5) |
| P5 | 415,490 | 0.007 (1.2) | 0.044 (6.9) | 135,763 | 0.184 (16.6) | -0.054 (-4.3) | 46,485 | 0.373 (20.1) | -0.020 (-1.0) |

### T

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| WITH | 560,610 | -0.011 (-2.3) | -0.025 (-5.0) | 175,291 | 0.121 (12.5) | -0.224 (-22.5) | 60,757 | 0.256 (16.3) | -0.074 (-4.6) |
| AGAINST | 510,730 | 0.025 (5.0) | 0.011 (2.3) | 150,899 | 0.224 (22.5) | -0.121 (-12.5) | 53,233 | 0.074 (4.6) | -0.256 (-16.3) |
| RANGE | 646,884 | 0.014 (3.0) | -0.014 (-3.0) | 197,730 | 0.164 (18.8) | -0.164 (-18.8) | 71,778 | 0.250 (17.5) | -0.250 (-17.5) |

### L

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| SWEEP | 370,450 | -0.028 (-4.8) | -0.035 (-6.2) | 207,538 | 0.235 (27.2) | -0.216 (-24.2) | 66,336 | 0.171 (11.8) | -0.225 (-15.5) |
| TOUCH | 257,557 | -0.011 (-1.5) | -0.058 (-8.5) | 148,484 | 0.161 (15.6) | -0.190 (-19.0) | 50,919 | 0.188 (11.1) | -0.208 (-12.3) |
| NONE | 1,090,217 | 0.026 (7.5) | 0.012 (3.5) | 167,898 | 0.088 (9.3) | -0.085 (-9.0) | 68,513 | 0.241 (16.3) | -0.172 (-11.7) |

### CF

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 998,545 | 0.017 (4.6) | -0.008 (-2.2) | 318,591 | 0.153 (22.1) | -0.202 (-28.0) | 149,708 | 0.344 (30.4) | -0.346 (-30.2) |
| C2 | 660,344 | 0.007 (1.5) | -0.001 (-0.2) | 233,566 | 0.243 (28.0) | -0.149 (-17.9) | 106,642 | 0.333 (23.7) | -0.252 (-18.8) |
| C3 | 86,097 | -0.080 (-6.1) | -0.070 (-5.6) | 34,264 | -0.013 (-0.5) | -0.219 (-10.1) | 16,236 | -0.241 (-6.0) | -0.386 (-9.7) |

### CP

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| U1 | 941,114 | 0.028 (7.5) | -0.014 (-3.8) | 319,482 | 0.139 (19.2) | -0.204 (-28.1) | 150,370 | 0.289 (25.0) | -0.311 (-25.0) |
| U2 | 461,747 | -0.013 (-2.4) | -0.017 (-3.3) | 143,070 | 0.228 (20.5) | -0.137 (-12.0) | 68,841 | 0.340 (18.4) | -0.333 (-19.2) |
| U3 | 342,125 | -0.019 (-3.0) | 0.021 (3.4) | 123,758 | 0.231 (21.1) | -0.170 (-16.2) | 53,028 | 0.348 (20.3) | -0.274 (-16.7) |

### H

| class | H1 bars | H1 long | H1 short | H4 bars | H4 long | H4 short | D1 bars | D1 long | D1 short |
|---|---|---|---|---|---|---|---|---|---|
| H1 | 752,762 | 0.039 (9.7) | 0.022 (5.1) | 370,654 | 0.196 (30.3) | -0.190 (-29.0) | 125,570 | 0.211 (19.8) | -0.181 (-16.9) |
| H2 | 630,521 | 0.003 (0.6) | -0.029 (-6.4) | 117,954 | 0.106 (9.2) | -0.073 (-6.6) | 46,283 | 0.174 (9.8) | -0.228 (-13.3) |
| H3 | 334,941 | -0.047 (-7.3) | -0.036 (-5.7) | 35,312 | 0.070 (3.4) | -0.295 (-13.2) | 13,915 | 0.207 (6.0) | -0.306 (-8.1) |

Largest single-class location effects without any signal (long reading, |t| bar-level): D1 CF C1  0.344 A (t 30.4); H4 H H1  0.196 A (t 30.3); H4 CF C2  0.243 A (t 28.0); H4 L SWEEP  0.235 A (t 27.2); D1 CP U1  0.289 A (t 25.0)

Largest single-class location effects without any signal (short reading, |t| bar-level): D1 CF C1  -0.346 A (t -30.2); H4 H H1  -0.190 A (t -29.0); H4 CP U1  -0.204 A (t -28.1); H4 CF C1  -0.202 A (t -28.0); D1 CP U1  -0.311 A (t -25.0)

## Signals on the map: per base, feature and class

### S15-N0-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 5,355 | -0.056 | -2.24 | -0.105 | 2,393 | -0.012 | -0.29 | -0.044 | 805 | -0.068 | -1.03 | -0.095 |
| P2 | 2,852 | -0.003 | -0.11 | -0.043 | 854 | -0.073 | -1.39 | -0.104 | 242 | -0.103 | -1.03 | -0.126 |
| P3 | 2,935 | -0.041 | -1.39 | -0.083 | 886 | 0.143 | 2.57 | 0.106 | 219 | 0.155 | 1.40 | 0.116 |
| P4 | 3,180 | -0.072 | -2.39 | -0.111 | 928 | -0.020 | -0.39 | -0.039 | 303 | 0.045 | 0.48 | 0.015 |
| P5 | 2,339 | -0.002 | -0.05 | -0.050 | 366 | -0.009 | -0.11 | -0.057 | 110 | 0.217 | 1.23 | 0.191 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 5,054 | -0.044 | -1.94 | -0.087 | 1,762 | 0.038 | 0.95 | -0.002 | 549 | -0.046 | -0.60 | -0.074 |
| RANGE | 6,300 | -0.037 | -1.75 | -0.083 | 2,052 | -0.067 | -1.96 | -0.092 | 619 | -0.041 | -0.65 | -0.071 |
| WITH | 5,307 | -0.038 | -1.60 | -0.082 | 1,613 | 0.053 | 1.18 | 0.022 | 511 | 0.082 | 0.95 | 0.054 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 7,428 | 0.005 | 0.22 | -0.044 | 1,457 | 0.043 | 0.90 | 0.016 | 587 | 0.021 | 0.26 | -0.021 |
| SWEEP | 8,090 | -0.077 | -4.26 | -0.117 | 3,797 | -0.011 | -0.39 | -0.045 | 1,041 | -0.031 | -0.55 | -0.052 |
| TOUCH | 1,143 | -0.062 | -1.45 | -0.109 | 173 | -0.020 | -0.18 | -0.067 | 51 | 0.217 | 1.05 | 0.199 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C1 | 107 | -0.080 | -0.61 | -0.105 | 14 | -0.143 | -0.38 | -0.375 | 4 | -0.080 | n/a | -0.083 |
| C2 | 12,598 | -0.039 | -2.55 | -0.086 | 3,944 | -0.016 | -0.59 | -0.053 | 1,486 | -0.082 | -1.71 | -0.117 |
| C3 | 4,177 | -0.043 | -1.53 | -0.080 | 2,395 | 0.016 | 0.32 | -0.017 | 1,265 | -0.129 | -1.38 | -0.163 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 7,794 | -0.048 | -2.47 | -0.092 | 2,329 | -0.046 | -1.18 | -0.085 | 1,058 | -0.165 | -2.19 | -0.204 |
| U2 | 4,803 | -0.053 | -2.30 | -0.095 | 1,853 | 0.021 | 0.51 | -0.007 | 842 | -0.055 | -0.67 | -0.085 |
| U3 | 4,285 | -0.012 | -0.46 | -0.058 | 2,166 | 0.020 | 0.51 | -0.020 | 849 | -0.072 | -1.17 | -0.107 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 2,800 | -0.098 | -3.49 | -0.137 | 2,434 | -0.005 | -0.16 | -0.042 | 601 | 0.001 | 0.01 | -0.026 |
| H2 | 8,284 | -0.041 | -2.26 | -0.089 | 2,772 | -0.004 | -0.11 | -0.032 | 984 | -0.010 | -0.16 | -0.040 |
| H3 | 5,577 | -0.009 | -0.36 | -0.050 | 221 | 0.175 | 1.44 | 0.153 | 94 | 0.009 | 0.05 | -0.015 |

### S15-N0-TM

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 4,199 | -0.015 | -0.68 | -0.061 | 1,973 | -0.010 | -0.30 | -0.037 | 664 | -0.077 | -1.22 | -0.118 |
| P2 | 2,148 | -0.010 | -0.35 | -0.061 | 644 | -0.067 | -1.43 | -0.101 | 200 | -0.001 | -0.01 | -0.045 |
| P3 | 2,244 | -0.040 | -1.57 | -0.091 | 640 | 0.108 | 2.25 | 0.078 | 169 | 0.088 | 0.82 | 0.063 |
| P4 | 2,417 | -0.032 | -1.14 | -0.079 | 654 | 0.012 | 0.23 | -0.017 | 235 | -0.031 | -0.35 | -0.051 |
| P5 | 1,651 | 0.019 | 0.65 | -0.027 | 195 | 0.188 | 1.71 | 0.159 | 73 | -0.027 | -0.19 | -0.066 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 3,765 | -0.023 | -1.10 | -0.072 | 1,330 | 0.028 | 0.75 | 0.000 | 429 | -0.099 | -1.38 | -0.127 |
| RANGE | 4,803 | -0.026 | -1.38 | -0.072 | 1,572 | -0.048 | -1.51 | -0.074 | 493 | 0.007 | 0.11 | -0.036 |
| WITH | 4,091 | -0.002 | -0.10 | -0.051 | 1,204 | 0.073 | 1.81 | 0.038 | 419 | -0.016 | -0.20 | -0.050 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 6,758 | -0.001 | -0.06 | -0.051 | 1,446 | 0.050 | 1.25 | 0.029 | 582 | -0.059 | -0.86 | -0.101 |
| SWEEP | 4,944 | -0.039 | -2.53 | -0.085 | 2,489 | -0.011 | -0.42 | -0.044 | 711 | -0.028 | -0.53 | -0.059 |
| TOUCH | 957 | -0.016 | -0.44 | -0.066 | 171 | 0.028 | 0.32 | -0.003 | 48 | 0.182 | 1.06 | 0.154 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C2 | 8,866 | -0.003 | -0.24 | -0.056 | 2,615 | -0.012 | -0.49 | -0.050 | 1,014 | -0.067 | -1.51 | -0.119 |
| C3 | 3,926 | -0.047 | -1.81 | -0.085 | 2,251 | -0.010 | -0.19 | -0.038 | 1,211 | -0.143 | -1.48 | -0.177 |
| C1 | 44 | -0.065 | -0.46 | -0.106 | 4 | 0.524 | n/a | 0.476 | - |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 5,879 | -0.038 | -2.17 | -0.086 | 1,723 | -0.059 | -1.32 | -0.095 | 832 | -0.139 | -2.05 | -0.184 |
| U2 | 3,619 | -0.021 | -1.02 | -0.069 | 1,452 | 0.003 | 0.07 | -0.025 | 706 | -0.113 | -1.20 | -0.156 |
| U3 | 3,338 | 0.025 | 1.08 | -0.023 | 1,690 | 0.028 | 0.80 | -0.006 | 681 | -0.062 | -0.91 | -0.099 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 1,457 | -0.030 | -1.02 | -0.075 | 1,381 | 0.071 | 1.97 | 0.027 | 337 | -0.069 | -1.07 | -0.102 |
| H2 | 6,172 | -0.033 | -2.22 | -0.084 | 2,535 | -0.033 | -1.24 | -0.058 | 917 | -0.017 | -0.30 | -0.054 |
| H3 | 5,030 | 0.006 | 0.27 | -0.040 | 190 | 0.182 | 1.40 | 0.207 | 87 | -0.086 | -0.41 | -0.109 |

### S15-N2-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 1,770 | -0.002 | -0.06 | -0.034 | 748 | -0.017 | -0.28 | -0.033 | 303 | -0.044 | -0.46 | -0.066 |
| P2 | 907 | 0.018 | 0.41 | -0.009 | 243 | -0.090 | -0.98 | -0.110 | 101 | -0.286 | -2.58 | -0.300 |
| P3 | 955 | -0.070 | -1.52 | -0.098 | 292 | 0.053 | 0.62 | 0.018 | 89 | 0.032 | 0.20 | 0.021 |
| P4 | 1,074 | 0.000 | 0.00 | -0.040 | 285 | -0.078 | -0.92 | -0.109 | 124 | 0.154 | 1.24 | 0.146 |
| P5 | 783 | 0.020 | 0.38 | -0.003 | 139 | -0.149 | -1.30 | -0.174 | 40 | 0.377 | 1.36 | 0.370 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 1,641 | -0.025 | -0.72 | -0.058 | 544 | -0.026 | -0.39 | -0.050 | 215 | 0.062 | 0.60 | 0.033 |
| RANGE | 2,045 | 0.002 | 0.08 | -0.026 | 612 | -0.028 | -0.50 | -0.057 | 232 | -0.112 | -1.25 | -0.120 |
| WITH | 1,803 | -0.001 | -0.03 | -0.033 | 551 | -0.056 | -0.82 | -0.071 | 210 | 0.036 | 0.35 | 0.025 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 2,503 | 0.005 | 0.16 | -0.026 | 414 | -0.193 | -2.65 | -0.214 | 224 | 0.060 | 0.56 | 0.031 |
| SWEEP | 2,618 | -0.017 | -0.58 | -0.047 | 1,240 | 0.021 | 0.46 | -0.003 | 414 | -0.049 | -0.67 | -0.058 |
| TOUCH | 368 | -0.013 | -0.19 | -0.046 | 53 | -0.166 | -0.93 | -0.178 | 19 | 0.088 | 0.28 | 0.085 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C2 | 4,177 | -0.008 | -0.34 | -0.038 | 1,242 | 0.015 | 0.34 | -0.021 | 549 | 0.007 | 0.09 | -0.007 |
| C3 | 1,354 | -0.007 | -0.16 | -0.040 | 793 | -0.067 | -0.85 | -0.087 | 475 | -0.176 | -1.22 | -0.195 |
| C1 | 42 | -0.358 | -2.21 | -0.393 | 3 | -1.000 | n/a | -1.007 | - |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 2,490 | -0.006 | -0.22 | -0.040 | 731 | -0.017 | -0.27 | -0.056 | 398 | -0.101 | -0.76 | -0.120 |
| U2 | 1,601 | -0.007 | -0.21 | -0.042 | 605 | 0.024 | 0.39 | 0.002 | 302 | 0.025 | 0.23 | 0.014 |
| U3 | 1,482 | -0.020 | -0.51 | -0.043 | 699 | -0.061 | -0.97 | -0.088 | 323 | -0.142 | -1.65 | -0.161 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 805 | 0.050 | 1.03 | 0.010 | 781 | -0.035 | -0.64 | -0.058 | 226 | -0.027 | -0.30 | -0.035 |
| H2 | 2,699 | -0.006 | -0.21 | -0.037 | 843 | -0.034 | -0.61 | -0.059 | 395 | 0.061 | 0.74 | 0.039 |
| H3 | 1,985 | -0.032 | -0.93 | -0.058 | 83 | -0.069 | -0.46 | -0.077 | 36 | -0.637 | -3.76 | -0.643 |

### S15-N2-TM

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 301 | -0.019 | -0.36 | -0.058 | 207 | 0.053 | 0.64 | 0.030 | 88 | -0.187 | -1.58 | -0.196 |
| P2 | 124 | -0.131 | -1.75 | -0.149 | 42 | -0.146 | -1.07 | -0.165 | 22 | -0.300 | -1.47 | -0.309 |
| P3 | 138 | -0.099 | -1.23 | -0.138 | 41 | -0.104 | -0.60 | -0.122 | 25 | 0.128 | 0.66 | 0.118 |
| P4 | 175 | -0.062 | -0.86 | -0.094 | 16 | 0.100 | 0.45 | 0.084 | 15 | 0.044 | 0.20 | 0.030 |
| P5 | 69 | 0.036 | 0.32 | 0.005 | 1 | -1.000 | n/a | -1.007 | 1 | -1.000 | n/a | -1.008 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 233 | -0.124 | -1.87 | -0.153 | 103 | 0.008 | 0.08 | -0.007 | 52 | -0.171 | -1.36 | -0.181 |
| RANGE | 287 | -0.063 | -1.23 | -0.101 | 116 | -0.011 | -0.11 | -0.025 | 54 | -0.141 | -1.05 | -0.150 |
| WITH | 287 | 0.010 | 0.18 | -0.023 | 88 | 0.017 | 0.15 | -0.020 | 45 | -0.081 | -0.58 | -0.091 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 569 | -0.044 | -1.14 | -0.075 | 156 | 0.037 | 0.39 | 0.015 | 97 | -0.162 | -1.53 | -0.172 |
| SWEEP | 199 | -0.085 | -1.42 | -0.127 | 137 | -0.020 | -0.23 | -0.039 | 50 | -0.072 | -0.57 | -0.081 |
| TOUCH | 39 | -0.054 | -0.40 | -0.077 | 14 | -0.143 | -0.68 | -0.175 | 4 | -0.229 | n/a | -0.235 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C2 | 212 | -0.060 | -1.03 | -0.090 | 39 | -0.118 | -0.83 | -0.139 | 16 | -0.052 | -0.23 | -0.062 |
| C3 | 606 | -0.055 | -1.36 | -0.090 | 357 | -0.014 | -0.18 | -0.036 | 234 | -0.235 | -1.47 | -0.248 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 323 | -0.130 | -2.45 | -0.160 | 113 | -0.061 | -0.52 | -0.080 | 102 | -0.349 | -1.31 | -0.362 |
| U2 | 244 | -0.028 | -0.51 | -0.073 | 135 | -0.018 | -0.16 | -0.037 | 67 | -0.287 | -2.32 | -0.300 |
| U3 | 251 | 0.011 | 0.18 | -0.016 | 146 | -0.008 | -0.09 | -0.035 | 81 | -0.014 | -0.12 | -0.026 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 47 | 0.198 | 1.51 | 0.172 | 70 | 0.180 | 1.42 | 0.153 | 9 | -0.071 | n/a | -0.084 |
| H2 | 212 | -0.016 | -0.24 | -0.050 | 193 | -0.072 | -0.95 | -0.094 | 112 | -0.071 | -0.77 | -0.081 |
| H3 | 548 | -0.091 | -2.37 | -0.125 | 44 | 0.056 | 0.35 | 0.047 | 30 | -0.386 | -1.85 | -0.395 |

### S15-N3-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 1,489 | 0.036 | 0.83 | -0.002 | 620 | 0.063 | 0.90 | 0.038 | 259 | -0.023 | -0.24 | -0.030 |
| P2 | 721 | 0.039 | 0.75 | -0.007 | 201 | 0.012 | 0.12 | 0.010 | 91 | -0.231 | -1.80 | -0.262 |
| P3 | 790 | -0.072 | -1.40 | -0.093 | 249 | 0.220 | 2.13 | 0.176 | 75 | 0.231 | 1.25 | 0.177 |
| P4 | 850 | 0.032 | 0.59 | -0.004 | 224 | 0.008 | 0.08 | -0.029 | 91 | 0.087 | 0.54 | 0.081 |
| P5 | 678 | 0.064 | 1.04 | 0.017 | 111 | -0.129 | -0.87 | -0.125 | 33 | 0.260 | 0.91 | 0.176 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 1,360 | 0.016 | 0.38 | -0.028 | 458 | 0.104 | 1.42 | 0.073 | 178 | 0.094 | 0.90 | 0.071 |
| RANGE | 1,701 | 0.021 | 0.60 | -0.010 | 513 | -0.011 | -0.17 | -0.044 | 199 | -0.101 | -1.03 | -0.134 |
| WITH | 1,467 | 0.026 | 0.65 | -0.014 | 434 | 0.096 | 1.19 | 0.087 | 172 | 0.060 | 0.49 | 0.048 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 2,002 | 0.014 | 0.41 | -0.007 | 343 | -0.098 | -1.12 | -0.118 | 182 | 0.090 | 0.73 | 0.051 |
| SWEEP | 2,222 | 0.040 | 1.18 | -0.006 | 1,016 | 0.126 | 2.38 | 0.098 | 354 | -0.016 | -0.21 | -0.031 |
| TOUCH | 304 | -0.071 | -0.88 | -0.154 | 46 | -0.227 | -1.18 | -0.224 | 13 | -0.314 | -0.86 | -0.314 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C1 | 33 | -0.532 | -3.20 | -0.640 | 2 | 0.500 | n/a | -1.008 | 1 | -1.000 | n/a | -1.032 |
| C2 | 3,434 | 0.032 | 1.21 | -0.005 | 998 | 0.087 | 1.78 | 0.051 | 441 | -0.038 | -0.51 | -0.067 |
| C3 | 1,131 | -0.016 | -0.33 | -0.053 | 658 | 0.003 | 0.03 | -0.018 | 430 | -0.179 | -1.14 | -0.191 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 2,088 | 0.020 | 0.64 | -0.023 | 588 | 0.018 | 0.26 | -0.001 | 349 | -0.137 | -0.85 | -0.167 |
| U2 | 1,328 | 0.015 | 0.38 | -0.011 | 517 | 0.125 | 1.70 | 0.097 | 261 | -0.077 | -0.76 | -0.099 |
| U3 | 1,182 | 0.009 | 0.20 | -0.029 | 551 | 0.025 | 0.35 | -0.024 | 261 | -0.099 | -0.95 | -0.106 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 676 | 0.028 | 0.49 | -0.020 | 628 | 0.068 | 1.11 | 0.035 | 194 | 0.028 | 0.28 | 0.012 |
| H2 | 2,248 | 0.046 | 1.40 | 0.008 | 709 | 0.046 | 0.72 | 0.027 | 322 | 0.044 | 0.47 | 0.016 |
| H3 | 1,604 | -0.016 | -0.38 | -0.050 | 68 | 0.123 | 0.73 | 0.115 | 33 | -0.388 | -1.73 | -0.395 |

### S15-N3-TM

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 577 | 0.047 | 1.18 | 0.016 | 325 | 0.092 | 1.31 | 0.074 | 157 | -0.073 | -0.71 | -0.111 |
| P2 | 254 | 0.008 | 0.14 | -0.036 | 79 | -0.004 | -0.04 | -0.019 | 41 | -0.206 | -1.33 | -0.214 |
| P3 | 263 | -0.017 | -0.28 | -0.052 | 102 | 0.140 | 1.44 | 0.104 | 36 | 0.238 | 1.37 | 0.222 |
| P4 | 314 | 0.004 | 0.07 | -0.029 | 46 | 0.077 | 0.61 | 0.092 | 39 | 0.139 | 0.86 | 0.163 |
| P5 | 177 | 0.021 | 0.28 | -0.026 | 13 | 0.083 | 0.39 | 0.030 | 7 | -0.102 | n/a | -0.105 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 452 | -0.011 | -0.22 | -0.039 | 191 | 0.070 | 0.83 | 0.058 | 93 | -0.075 | -0.70 | -0.119 |
| RANGE | 594 | 0.047 | 1.30 | 0.001 | 213 | 0.094 | 1.44 | 0.071 | 107 | -0.049 | -0.46 | -0.060 |
| WITH | 539 | 0.012 | 0.30 | -0.020 | 161 | 0.093 | 1.07 | 0.073 | 80 | 0.070 | 0.56 | 0.060 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 1,033 | 0.036 | 1.19 | -0.003 | 236 | 0.081 | 0.97 | 0.070 | 142 | -0.044 | -0.43 | -0.060 |
| SWEEP | 464 | -0.039 | -0.89 | -0.070 | 303 | 0.102 | 1.72 | 0.079 | 127 | 0.006 | 0.07 | -0.027 |
| TOUCH | 88 | 0.121 | 1.32 | 0.092 | 26 | -0.057 | -0.35 | -0.104 | 11 | -0.098 | -0.37 | -0.096 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C2 | 757 | 0.052 | 1.63 | 0.019 | 200 | 0.054 | 0.88 | 0.027 | 122 | 0.072 | 0.62 | 0.045 |
| C3 | 857 | -0.021 | -0.58 | -0.060 | 488 | 0.053 | 0.70 | 0.043 | 346 | -0.224 | -1.38 | -0.256 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 688 | -0.022 | -0.58 | -0.053 | 214 | 0.002 | 0.02 | 0.016 | 187 | -0.264 | -1.14 | -0.306 |
| U2 | 488 | 0.024 | 0.56 | -0.022 | 226 | 0.087 | 1.03 | 0.066 | 140 | -0.054 | -0.52 | -0.057 |
| U3 | 438 | 0.056 | 1.17 | 0.022 | 247 | 0.063 | 0.86 | 0.028 | 141 | -0.086 | -0.85 | -0.132 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 121 | 0.140 | 1.61 | 0.102 | 146 | 0.173 | 1.97 | 0.147 | 38 | 0.144 | 1.00 | 0.091 |
| H2 | 549 | 0.041 | 1.00 | 0.001 | 370 | 0.050 | 0.83 | 0.027 | 212 | -0.017 | -0.21 | -0.036 |
| H3 | 915 | -0.011 | -0.33 | -0.044 | 49 | 0.097 | 0.58 | 0.126 | 30 | -0.282 | -1.18 | -0.291 |

### S14-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 413 | -0.078 | -1.13 | -0.225 | 4 | 0.500 | n/a | 0.255 | 2 | 2.000 | n/a | 1.980 |
| P2 | 1,155 | -0.062 | -1.41 | -0.150 | 110 | 0.082 | 0.56 | 0.029 | 34 | -0.029 | -0.12 | -0.130 |
| P3 | 1,059 | -0.029 | -0.65 | -0.127 | 571 | -0.032 | -0.51 | -0.071 | 164 | -0.043 | -0.35 | -0.079 |
| P4 | 1,159 | -0.024 | -0.57 | -0.118 | 359 | -0.038 | -0.54 | -0.100 | 128 | -0.026 | -0.20 | -0.061 |
| P5 | 785 | -0.062 | -1.19 | -0.269 | 25 | -0.219 | -0.78 | -0.449 | 13 | -0.077 | -0.19 | -0.082 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 1,247 | -0.038 | -0.94 | -0.146 | 314 | -0.038 | -0.49 | -0.100 | 109 | -0.200 | -1.48 | -0.268 |
| RANGE | 1,990 | -0.073 | -2.28 | -0.187 | 492 | -0.036 | -0.62 | -0.093 | 142 | -0.057 | -0.47 | -0.096 |
| WITH | 1,334 | -0.013 | -0.33 | -0.146 | 263 | 0.013 | 0.13 | -0.024 | 90 | 0.240 | 1.49 | 0.228 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 3,190 | -0.038 | -1.52 | -0.162 | 443 | -0.023 | -0.33 | -0.056 | 137 | 0.051 | 0.38 | -0.012 |
| SWEEP | 641 | -0.087 | -1.68 | -0.213 | 300 | -0.122 | -1.56 | -0.176 | 79 | 0.205 | 1.24 | 0.193 |
| TOUCH | 740 | -0.043 | -0.81 | -0.133 | 326 | 0.062 | 0.79 | -0.018 | 125 | -0.251 | -2.07 | -0.288 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C1 | 4,228 | -0.052 | -2.34 | -0.172 | 1,011 | -0.018 | -0.39 | -0.073 | 338 | -0.051 | -0.64 | -0.093 |
| C2 | 371 | 0.005 | 0.06 | -0.082 | 92 | -0.089 | -0.55 | -0.126 | 24 | 0.375 | 1.18 | 0.365 |
| C3 | 4 | 0.500 | n/a | 0.407 | - | 1 | -1.000 | n/a | -1.015 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 2,793 | -0.017 | -0.60 | -0.132 | 657 | -0.048 | -0.87 | -0.110 | 211 | -0.031 | -0.31 | -0.044 |
| U2 | 1,191 | -0.084 | -2.16 | -0.194 | 281 | 0.063 | 0.70 | 0.012 | 87 | 0.070 | 0.45 | -0.021 |
| U3 | 619 | -0.110 | -1.93 | -0.254 | 165 | -0.076 | -0.71 | -0.100 | 65 | -0.137 | -0.78 | -0.195 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 3,634 | -0.043 | -1.79 | -0.173 | 990 | -0.036 | -0.79 | -0.091 | 329 | -0.043 | -0.53 | -0.085 |
| H2 | 809 | -0.077 | -1.54 | -0.151 | 71 | 0.093 | 0.55 | 0.049 | 12 | 0.500 | 1.11 | 0.489 |
| H3 | 128 | 0.075 | 0.57 | 0.005 | 8 | 0.377 | n/a | 0.365 | - |

### S4-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 18,524 | -0.026 | -2.08 | -0.128 | 7,272 | -0.062 | -3.15 | -0.116 | 2,471 | -0.093 | -2.69 | -0.148 |
| P2 | 11,946 | -0.041 | -2.93 | -0.129 | 3,461 | -0.063 | -2.47 | -0.105 | 1,198 | -0.079 | -1.79 | -0.112 |
| P3 | 11,657 | -0.034 | -2.37 | -0.113 | 3,625 | -0.039 | -1.46 | -0.089 | 1,157 | 0.002 | 0.04 | -0.055 |
| P4 | 12,087 | -0.046 | -3.22 | -0.130 | 3,556 | -0.077 | -2.89 | -0.123 | 1,308 | -0.007 | -0.16 | -0.043 |
| P5 | 9,337 | -0.021 | -1.19 | -0.104 | 1,646 | -0.040 | -1.08 | -0.080 | 546 | -0.076 | -1.18 | -0.127 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 19,398 | -0.018 | -1.64 | -0.109 | 5,941 | -0.054 | -2.65 | -0.101 | 2,040 | -0.087 | -2.41 | -0.133 |
| RANGE | 23,863 | -0.048 | -4.66 | -0.140 | 7,419 | -0.063 | -3.68 | -0.114 | 2,574 | -0.056 | -1.80 | -0.099 |
| WITH | 20,290 | -0.030 | -2.54 | -0.115 | 6,200 | -0.058 | -2.73 | -0.105 | 2,066 | -0.025 | -0.70 | -0.079 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 24,704 | -0.019 | -1.98 | -0.114 | 5,087 | -0.025 | -1.20 | -0.078 | 1,897 | -0.068 | -1.90 | -0.117 |
| SWEEP | 32,529 | -0.040 | -4.58 | -0.123 | 13,685 | -0.072 | -5.28 | -0.118 | 4,538 | -0.064 | -2.61 | -0.112 |
| TOUCH | 6,318 | -0.054 | -2.92 | -0.154 | 788 | -0.042 | -0.84 | -0.106 | 245 | 0.194 | 2.02 | 0.160 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C1 | 13,725 | -0.054 | -4.19 | -0.153 | 3,051 | -0.055 | -2.05 | -0.110 | 1,312 | -0.067 | -1.59 | -0.156 |
| C2 | 43,117 | -0.025 | -3.36 | -0.113 | 15,115 | -0.064 | -4.84 | -0.118 | 6,578 | -0.075 | -3.45 | -0.133 |
| C3 | 7,729 | -0.031 | -1.55 | -0.109 | 3,223 | -0.028 | -0.92 | -0.084 | 1,185 | -0.004 | -0.07 | -0.056 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 36,611 | -0.029 | -3.58 | -0.118 | 11,397 | -0.075 | -4.90 | -0.128 | 4,970 | -0.088 | -3.54 | -0.156 |
| U2 | 15,698 | -0.040 | -3.29 | -0.135 | 5,339 | -0.040 | -1.87 | -0.101 | 2,276 | -0.049 | -1.45 | -0.103 |
| U3 | 12,262 | -0.030 | -2.09 | -0.113 | 4,653 | -0.034 | -1.46 | -0.084 | 1,829 | -0.020 | -0.54 | -0.073 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 15,216 | -0.048 | -3.96 | -0.135 | 8,751 | -0.028 | -1.68 | -0.080 | 2,455 | -0.057 | -1.85 | -0.103 |
| H2 | 32,780 | -0.033 | -3.91 | -0.123 | 10,398 | -0.083 | -5.07 | -0.129 | 4,112 | -0.056 | -2.11 | -0.104 |
| H3 | 15,555 | -0.019 | -1.35 | -0.108 | 411 | -0.106 | -1.44 | -0.151 | 113 | -0.042 | -0.28 | -0.071 |

### S11-E1

**P**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| P1 | 12,568 | -0.013 | -0.77 | -0.086 | 2,274 | -0.088 | -1.60 | -0.129 | 694 | -0.019 | -0.32 | -0.064 |
| P2 | 14,962 | -0.022 | -1.53 | -0.087 | 4,920 | 0.014 | 0.61 | -0.022 | 1,810 | -0.056 | -1.43 | -0.081 |
| P3 | 13,331 | -0.041 | -3.07 | -0.100 | 5,321 | -0.018 | -0.85 | -0.044 | 1,841 | 0.009 | 0.25 | -0.028 |
| P4 | 14,623 | -0.026 | -1.89 | -0.088 | 5,645 | -0.023 | -1.13 | -0.057 | 2,121 | 0.032 | 0.90 | -0.001 |
| P5 | 17,479 | 0.001 | 0.09 | -0.058 | 4,793 | -0.022 | -0.89 | -0.055 | 1,666 | 0.019 | 0.48 | -0.023 |

**T**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| AGAINST | 22,308 | -0.014 | -1.08 | -0.078 | 6,661 | -0.004 | -0.20 | -0.040 | 2,265 | -0.045 | -1.33 | -0.076 |
| RANGE | 27,314 | -0.015 | -1.64 | -0.079 | 9,011 | -0.016 | -1.04 | -0.051 | 3,390 | 0.014 | 0.52 | -0.021 |
| WITH | 23,341 | -0.029 | -2.49 | -0.090 | 7,281 | -0.039 | -1.69 | -0.069 | 2,477 | 0.022 | 0.68 | -0.016 |

**L**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| NONE | 36,442 | -0.008 | -0.89 | -0.070 | 6,105 | -0.006 | -0.28 | -0.036 | 2,411 | 0.011 | 0.35 | -0.026 |
| SWEEP | 26,946 | -0.023 | -2.48 | -0.086 | 12,387 | -0.027 | -1.75 | -0.062 | 4,099 | 0.005 | 0.20 | -0.029 |
| TOUCH | 9,575 | -0.052 | -3.52 | -0.119 | 4,461 | -0.019 | -0.84 | -0.052 | 1,622 | -0.029 | -0.76 | -0.062 |

**CF**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| C1 | 36,125 | -0.019 | -2.15 | -0.085 | 11,627 | -0.012 | -0.74 | -0.048 | 4,341 | -0.007 | -0.26 | -0.044 |
| C2 | 35,139 | -0.014 | -1.76 | -0.074 | 11,458 | -0.012 | -0.72 | -0.045 | 3,961 | 0.005 | 0.20 | -0.034 |
| C3 | 2,734 | -0.091 | -2.94 | -0.140 | 1,151 | -0.117 | -2.40 | -0.141 | 361 | 0.075 | 0.78 | 0.049 |

**CP**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| U1 | 40,600 | -0.004 | -0.50 | -0.068 | 13,075 | -0.016 | -0.92 | -0.052 | 4,639 | -0.036 | -1.53 | -0.073 |
| U2 | 20,357 | -0.046 | -4.40 | -0.108 | 6,151 | 0.007 | 0.38 | -0.024 | 2,264 | 0.060 | 1.82 | 0.016 |
| U3 | 13,041 | -0.024 | -1.84 | -0.087 | 5,010 | -0.049 | -2.29 | -0.079 | 1,760 | 0.030 | 0.77 | -0.004 |

**H**

| class | H1: n / mean0 / t0 / net | H4: n / mean0 / t0 / net | D1: n / mean0 / t0 / net |
|---|---|---|---|
| H1 | 34,999 | -0.017 | -1.93 | -0.078 | 15,485 | -0.012 | -0.84 | -0.044 | 5,403 | -0.007 | -0.30 | -0.036 |
| H2 | 26,817 | -0.018 | -2.05 | -0.084 | 5,694 | -0.035 | -1.76 | -0.071 | 2,116 | 0.001 | 0.02 | -0.043 |
| H3 | 11,147 | -0.031 | -2.24 | -0.094 | 1,774 | -0.044 | -1.22 | -0.078 | 613 | 0.060 | 0.93 | 0.007 |

Pairs P x T, P x L, T x L for every base: `tables/loc_class_stats.csv` (columns `n_zero`, `mean_r_zero`, `t_weekly_zero`, `mean_r_net`, `share_cells_positive_zero`).

## S15: the s3p descriptive rates by class (X candles, part A, all timeframes pooled)

Extreme holds 3 bars / holds 32 bars / mean (EMA20 at X) reached before the extreme breaks, per class of the candle's own side. Comparison bars (same stretch and 20-bar extreme, not an exhaustion candle) in `tables/loc_s15_event_rates.csv`.

**P**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| P1 | 9,118 | 0.763 | 0.320 | 0.481 | 0.323 | 0.101 | 0.152 |
| P2 | 4,316 | 0.765 | 0.342 | 0.513 | 0.336 | 0.106 | 0.165 |
| P3 | 4,434 | 0.770 | 0.331 | 0.523 | 0.335 | 0.109 | 0.165 |
| P4 | 4,856 | 0.764 | 0.323 | 0.525 | 0.343 | 0.110 | 0.174 |
| P5 | 3,304 | 0.764 | 0.342 | 0.609 | 0.357 | 0.116 | 0.206 |

**T**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| WITH | 8,159 | 0.761 | 0.333 | 0.526 | 0.337 | 0.107 | 0.167 |
| AGAINST | 7,997 | 0.771 | 0.325 | 0.515 | 0.332 | 0.106 | 0.164 |
| RANGE | 9,872 | 0.763 | 0.329 | 0.514 | 0.332 | 0.105 | 0.163 |

**L**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| SWEEP | 14,600 | 0.800 | 0.343 | 0.586 | 0.462 | 0.151 | 0.256 |
| TOUCH | 1,511 | 0.717 | 0.302 | 0.492 | 0.317 | 0.097 | 0.153 |
| NONE | 9,917 | 0.720 | 0.313 | 0.422 | 0.304 | 0.096 | 0.143 |

**CF**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| C1 | 145 | 0.745 | 0.317 | 0.717 | 0.322 | 0.120 | 0.249 |
| C2 | 19,914 | 0.767 | 0.327 | 0.570 | 0.329 | 0.106 | 0.178 |
| C3 | 8,315 | 0.736 | 0.319 | 0.365 | 0.336 | 0.103 | 0.131 |

**CP**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| U1 | 12,432 | 0.755 | 0.322 | 0.522 | 0.329 | 0.106 | 0.166 |
| U2 | 8,230 | 0.760 | 0.324 | 0.508 | 0.334 | 0.105 | 0.161 |
| U3 | 7,701 | 0.759 | 0.329 | 0.496 | 0.331 | 0.106 | 0.165 |

**H**

| class | X events | holds 3 | holds 32 | mean first | comparison holds 3 | comparison holds 32 | comparison mean first |
|---|---|---|---|---|---|---|---|
| H1 | 6,847 | 0.829 | 0.356 | 0.637 | 0.385 | 0.124 | 0.210 |
| H2 | 13,035 | 0.751 | 0.321 | 0.499 | 0.331 | 0.105 | 0.168 |
| H3 | 6,146 | 0.724 | 0.316 | 0.426 | 0.318 | 0.101 | 0.142 |

## Decisions (numbered; the programme text is not changed)

M-1. Part A only, enforced twice. The cell boundary is the stage-2 calendar rule (fixed date, 2013-01-01 long track / 2020-01-01 recent track, unless the share of
bars before it is outside 40-80%, then the 60% quantile month) and is computed in phase 0 from bar TIMES only. Each instrument is then cut at the boundary right after
loading (bars with time >= boundary are dropped from the signal series, the D1 series, the weekly series), and ``assert_part_a`` checks the bars, the trades, the events
and every file read back for the tables. Consequence: a trade entered in part A whose exit would come after the boundary is not completed ('incomplete at data end') and is
not in the tables; the part-A trade sets are therefore slightly smaller than the ones of s3n and s3p. Descriptive events need 32 bars after the candle inside part A.
M-2. HTF bars used by a signal bar = bars COMPLETED before its open: D1 bar end = start + 1 day, W1 bar end = start + 7 days, completed if end <= open time of the signal bar
(an H1 bar at 00:00 server time sees the D1 bar of the day before; the bar of its own day never). For H1 and H4 the D1 bars come from the instrument's own D1 file (loader,
D-046, discovery cut) cut at the boundary; for D1 signals W1 = the D1 bars of the cell resampled to server weeks (Monday 00:00 .. Sunday, week = (day + 3) // 7 as the
project's week index): open = first existing D1 open, high / low = extremes, close = last existing D1 close; a holiday week has fewer bars, nothing is filled in.
M-3. Every HTF feature (P, T, L, H) is not available (class -1, excluded from its tables) until 60 HTF bars are completed; T also needs two known swing highs and two known
swing lows. A signal with an unavailable feature is left out of that feature's tables only (it stays in the others).
M-4. P: p = (signal close - low60) / (high60 - low60) with the 60 last COMPLETED HTF bars; closes outside the range go to P1 (below) or P5 (above); edges as written (0.2 is
P2, 0.8 is P5). The short reading is the mirror: p' = 1 - p, so a short in the top of the range is P1.
M-5. T: HTF swings are 5-bar (2 each side), ties count as in s3c, known 2 HTF bars after the centre; UP = last known swing high higher than the one before AND last swing low
higher than the one before (strict), DOWN = both lower, RANGE = anything else. WITH / AGAINST relative to the signal side (a short is WITH in DOWN).
M-6. L: the five support levels are those known at the signal bar (previous HTF bar's low, the low before it, the last two known HTF swing lows, low of the 60-bar range) and
are applied to the four bars i-3..i. SWEEP: the lowest low of the four bars is below at least one level and the signal close is above THAT level. TOUCH: not SWEEP and the
lowest low of the four bars is at or above a level and at most 0.5 A above it. A bar that went below a level and closed below it (no sweep) is NONE for that level. A = ATR(20)
of the signal timeframe (the engine's A) at the signal bar.
M-7. C: fall = (highest high of the last 20 signal bars incl. the signal bar - lowest low of the last 4 incl. it) / A; C1 < 3, C2 3 <= x < 6, C3 >= 6. Pushes: signal-timeframe
swing lows of s3c (7-bar, known 3 bars later); the count is the run of strictly lower consecutive known swing lows ending at the latest known one (a single swing low, or a latest
one that is not lower than the one before, is U1); no known swing low: not available.
M-8. H: opposing levels (previous HTF bar's high, the last two known HTF swing highs, high of the 60-bar range) count only if strictly above the signal close; room = nearest
distance / A; H1 < 2, H2 2 <= x < 5, H3 >= 5 or none.
M-9. Bases: S15 (D2, V0, no filter) x entries N0, N2, N3 x exits E1, TM = 6 definitions, plus S14 ungraded, S4, S11 (exit E1, all signals, no filter) = 9 'bases'; each of the 9 is
a base in every table and in the selection rule. For S15 the map bar is the candle X for every entry. Trades are those of the logged s3p kernel (S15) and the s3c kernel (S14, S4,
S11), costs cm-mt5-0.1; zero cost = spread and commission 0 (its own trade set, a second pass of the same signals).
M-10. A trade is placed on the map with the class of its own side at the map bar (a short uses the mirror reading). Features are computed for every bar and both readings; the
trade table keeps the six classes; pairs are formed from them (P x T 15, P x L 15, T x L 9 = 39 pairs; 20 single classes; 59 per base).
M-11. Statistics: weekly-sum t as stage 1 (week of the entry bar, >= 10 weeks) pooled over all cells of a timeframe; win rate, mean R zero cost and net; 'share of cells' = share of
the cells with >= 50 trades in the class whose mean R (zero cost) is positive, over all cells of all three timeframes together for the selection rule (per timeframe in the tables is
available in the cell table).
M-12. Selection rule as written, mechanically: zero-cost part A, per base and class / pair: mean R > 0, weekly t >= 2 and n >= 300 in at least two of the three timeframes, and >= 60% of
the cells (>= 50 trades) positive; the 'highest t' ranking uses the mean of the weekly t over the timeframes in which the class passes; at most five per base.
M-13. Control: every bar of the cell in part A that has 32 bars of part A after it, by class of the bar (long reading and, separately, short reading); move = (close[i+32] -
close[i]) / A[i], the short reading takes the negative; pooled by timeframe; no one-position rule, no costs.
M-14. S15 descriptive rates are those of s3p (extreme holds 3 / 32 bars, mean reached before the extreme breaks) for the D2 / V0 candles X and for the comparison bars, class read at
the candle bar, own side; not counted. M15 is not part of s3q (timeframes H1, H4, D1).

