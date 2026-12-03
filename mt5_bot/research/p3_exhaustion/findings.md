# Confirmed exhaustion S15 (programme v1.21 s3p)

Footer of the tables: run P3-0090 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 after the M15 history rule; D-046) | cost model cm-mt5-0.1 | 2026-12-03

Run P3-0090. Cells: 31 (D1 15, H1 3, H4 10, M15 3). Each cell tests 128 definitions (stretch D2/D3 x volume V0/V1 x entry N0-N3 x filter none/trend x exit TM/E1/E2/E3), all counted (N of this run: see Counts). Pooled values are trade-weighted over the definitions x cells in the scope; definitions overlap on the same candles (other exits, filters and stretch levels), so pooled rows are descriptive and never used to choose anything. `zero cost` = the same signals and rules with spread and commission 0 (a pass inside the run, not counted). Win rate, average win and average loss are in R net of costs.

## Counts and chance

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 3,968 | 0 | 0 | 5.36 | 0.12 | 247 |
| tf=D1 | 1,920 | 0 | 0 | 2.59 | 0.06 | 196 |
| tf=H1 | 384 | 0 | 0 | 0.52 | 0.01 | 0 |
| tf=H4 | 1,280 | 0 | 0 | 1.73 | 0.04 | 51 |
| tf=M15 | 384 | 0 | 0 | 0.52 | 0.01 | 0 |

## Entry variant (N0 next open, N1 buy stop, N2 confirmation close + next open, N3 limit after confirmation)

All timeframes pooled:

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N0 | 992 | 619,622 | 0.315 | 1.692 | -0.905 | -0.085 | -0.029 | 456,530 | 0.316 | 1.716 | -0.929 | -0.089 | -0.015 | 0 | 0 |
| N1 | 992 | 328,443 | 0.338 | 1.471 | -0.862 | -0.070 | -0.029 | 254,273 | 0.336 | 1.523 | -0.885 | -0.072 | -0.013 | 0 | 0 |
| N2 | 992 | 170,049 | 0.355 | 1.367 | -0.819 | -0.039 | -0.003 | 134,131 | 0.348 | 1.397 | -0.838 | -0.057 | -0.011 | 0 | 0 |
| N3 | 992 | 153,585 | 0.354 | 1.504 | -0.847 | -0.010 | 0.039 | 120,045 | 0.332 | 1.529 | -0.863 | -0.065 | -0.003 | 0 | 0 |

Per timeframe:

**H1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N0 | 96 | 163,007 | 0.319 | 1.685 | -0.893 | -0.066 | -0.021 | 140,238 | 0.315 | 1.659 | -0.910 | -0.096 | -0.036 | 0 | 0 |
| N1 | 96 | 85,140 | 0.348 | 1.441 | -0.844 | -0.044 | -0.010 | 76,246 | 0.330 | 1.485 | -0.870 | -0.088 | -0.040 | 0 | 0 |
| N2 | 96 | 45,393 | 0.363 | 1.315 | -0.803 | -0.029 | 0.001 | 39,878 | 0.344 | 1.370 | -0.826 | -0.068 | -0.042 | 0 | 0 |
| N3 | 96 | 39,000 | 0.356 | 1.489 | -0.831 | -0.000 | 0.037 | 34,302 | 0.332 | 1.504 | -0.831 | -0.052 | -0.008 | 0 | 0 |

**H4**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N0 | 320 | 55,168 | 0.327 | 1.812 | -0.923 | -0.023 | 0.010 | 40,030 | 0.303 | 1.714 | -0.918 | -0.112 | -0.082 | 0 | 0 |
| N1 | 320 | 27,680 | 0.359 | 1.587 | -0.878 | 0.017 | 0.045 | 20,751 | 0.315 | 1.507 | -0.882 | -0.122 | -0.098 | 0 | 0 |
| N2 | 320 | 14,795 | 0.365 | 1.465 | -0.848 | 0.006 | 0.032 | 11,453 | 0.324 | 1.415 | -0.856 | -0.116 | -0.100 | 0 | 0 |
| N3 | 320 | 12,830 | 0.371 | 1.660 | -0.865 | 0.083 | 0.111 | 10,313 | 0.302 | 1.552 | -0.872 | -0.134 | -0.111 | 0 | 0 |

**D1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N0 | 480 | 25,540 | 0.304 | 1.731 | -0.945 | -0.127 | -0.094 | 13,185 | 0.343 | 1.940 | -0.908 | 0.089 | 0.127 | 0 | 0 |
| N1 | 480 | 14,984 | 0.324 | 1.389 | -0.905 | -0.157 | -0.133 | 7,627 | 0.351 | 1.524 | -0.871 | -0.011 | 0.020 | 0 | 0 |
| N2 | 480 | 8,126 | 0.345 | 1.375 | -0.873 | -0.093 | -0.074 | 4,316 | 0.378 | 1.521 | -0.819 | 0.079 | 0.097 | 0 | 0 |
| N3 | 480 | 7,677 | 0.340 | 1.500 | -0.922 | -0.093 | -0.065 | 3,538 | 0.372 | 1.704 | -0.858 | 0.110 | 0.142 | 0 | 0 |

**M15**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N0 | 96 | 375,907 | 0.312 | 1.674 | -0.905 | -0.099 | -0.034 | 263,077 | 0.318 | 1.734 | -0.942 | -0.090 | -0.001 | 0 | 0 |
| N1 | 96 | 200,639 | 0.332 | 1.472 | -0.864 | -0.086 | -0.039 | 149,649 | 0.341 | 1.544 | -0.894 | -0.060 | 0.011 | 0 | 0 |
| N2 | 96 | 101,735 | 0.351 | 1.376 | -0.817 | -0.046 | -0.004 | 78,484 | 0.352 | 1.401 | -0.843 | -0.050 | 0.011 | 0 | 0 |
| N3 | 96 | 94,078 | 0.352 | 1.488 | -0.844 | -0.021 | 0.039 | 71,892 | 0.335 | 1.528 | -0.878 | -0.069 | 0.007 | 0 | 0 |

## Stretch D2 (>= 2 A) against D3 (>= 3 A; D3 is a subset of D2)

All timeframes pooled:

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2 | 1,984 | 887,493 | 0.328 | 1.580 | -0.874 | -0.065 | -0.015 | 651,934 | 0.325 | 1.617 | -0.897 | -0.076 | -0.010 | 0 | 0 |
| D3 | 1,984 | 384,206 | 0.336 | 1.524 | -0.881 | -0.068 | -0.022 | 313,045 | 0.334 | 1.545 | -0.899 | -0.078 | -0.017 | 0 | 0 |

Per timeframe:

**H1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2 | 192 | 236,066 | 0.334 | 1.557 | -0.861 | -0.049 | -0.009 | 201,790 | 0.322 | 1.571 | -0.880 | -0.087 | -0.036 | 0 | 0 |
| D3 | 192 | 96,474 | 0.344 | 1.506 | -0.865 | -0.044 | -0.005 | 88,874 | 0.333 | 1.510 | -0.877 | -0.079 | -0.031 | 0 | 0 |

**H4**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2 | 640 | 76,374 | 0.342 | 1.695 | -0.886 | 0.005 | 0.036 | 57,679 | 0.307 | 1.615 | -0.891 | -0.116 | -0.090 | 0 | 0 |
| D3 | 640 | 34,099 | 0.352 | 1.663 | -0.917 | -0.002 | 0.028 | 24,868 | 0.315 | 1.558 | -0.902 | -0.122 | -0.098 | 0 | 0 |

**D1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2 | 960 | 35,053 | 0.325 | 1.589 | -0.914 | -0.096 | -0.067 | 19,102 | 0.347 | 1.728 | -0.880 | 0.041 | 0.072 | 0 | 0 |
| D3 | 960 | 21,274 | 0.312 | 1.483 | -0.933 | -0.175 | -0.148 | 9,564 | 0.369 | 1.740 | -0.877 | 0.108 | 0.144 | 0 | 0 |

**M15**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2 | 192 | 540,000 | 0.324 | 1.573 | -0.875 | -0.080 | -0.021 | 373,363 | 0.328 | 1.635 | -0.907 | -0.070 | 0.011 | 0 | 0 |
| D3 | 192 | 232,359 | 0.334 | 1.513 | -0.878 | -0.078 | -0.025 | 189,739 | 0.336 | 1.549 | -0.909 | -0.081 | -0.008 | 0 | 0 |

## Volume V0 (none) against V1 (tick volume >= 2 x 20-bar mean)

All timeframes pooled:

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 1,984 | 963,475 | 0.329 | 1.553 | -0.876 | -0.074 | -0.025 | 703,888 | 0.327 | 1.581 | -0.897 | -0.084 | -0.020 | 0 | 0 |
| V1 | 1,984 | 308,224 | 0.336 | 1.593 | -0.876 | -0.040 | 0.009 | 261,091 | 0.332 | 1.625 | -0.898 | -0.057 | 0.007 | 0 | 0 |

Per timeframe:

**H1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 192 | 251,482 | 0.332 | 1.548 | -0.863 | -0.059 | -0.019 | 205,197 | 0.324 | 1.564 | -0.883 | -0.088 | -0.038 | 0 | 0 |
| V1 | 192 | 81,058 | 0.351 | 1.523 | -0.858 | -0.014 | 0.026 | 85,467 | 0.328 | 1.525 | -0.869 | -0.078 | -0.026 | 0 | 0 |

**H4**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 640 | 90,788 | 0.340 | 1.694 | -0.890 | -0.005 | 0.023 | 65,718 | 0.310 | 1.609 | -0.894 | -0.113 | -0.087 | 0 | 0 |
| V1 | 640 | 19,685 | 0.368 | 1.647 | -0.922 | 0.042 | 0.082 | 16,829 | 0.305 | 1.554 | -0.897 | -0.138 | -0.115 | 0 | 0 |

**D1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 960 | 43,633 | 0.318 | 1.587 | -0.923 | -0.119 | -0.092 | 23,581 | 0.347 | 1.702 | -0.880 | 0.032 | 0.065 | 0 | 0 |
| V1 | 960 | 12,694 | 0.326 | 1.427 | -0.916 | -0.147 | -0.117 | 5,085 | 0.389 | 1.855 | -0.875 | 0.210 | 0.241 | 0 | 0 |

**M15**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | 192 | 577,572 | 0.327 | 1.529 | -0.876 | -0.088 | -0.030 | 409,392 | 0.330 | 1.578 | -0.905 | -0.085 | -0.005 | 0 | 0 |
| V1 | 192 | 194,787 | 0.327 | 1.629 | -0.876 | -0.053 | 0.002 | 153,710 | 0.334 | 1.679 | -0.915 | -0.045 | 0.032 | 0 | 0 |

## Filter none against higher-timeframe trend

All timeframes pooled:

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 1,984 | 1,044,488 | 0.330 | 1.555 | -0.878 | -0.072 | -0.022 | 786,186 | 0.330 | 1.585 | -0.898 | -0.075 | -0.010 | 0 | 0 |
| trend | 1,984 | 227,211 | 0.334 | 1.598 | -0.867 | -0.039 | 0.007 | 178,793 | 0.320 | 1.629 | -0.894 | -0.083 | -0.024 | 0 | 0 |

Per timeframe:

**H1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 192 | 237,173 | 0.334 | 1.535 | -0.862 | -0.056 | -0.017 | 210,513 | 0.327 | 1.551 | -0.881 | -0.082 | -0.033 | 0 | 0 |
| trend | 192 | 95,367 | 0.343 | 1.557 | -0.861 | -0.026 | 0.013 | 80,151 | 0.320 | 1.555 | -0.874 | -0.092 | -0.037 | 0 | 0 |

**H4**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 640 | 84,550 | 0.341 | 1.664 | -0.902 | -0.020 | 0.011 | 61,932 | 0.313 | 1.596 | -0.891 | -0.106 | -0.080 | 0 | 0 |
| trend | 640 | 25,923 | 0.359 | 1.751 | -0.874 | 0.079 | 0.108 | 20,615 | 0.297 | 1.603 | -0.904 | -0.154 | -0.130 | 0 | 0 |

**D1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 960 | 47,378 | 0.310 | 1.539 | -0.931 | -0.160 | -0.130 | 21,278 | 0.350 | 1.692 | -0.879 | 0.036 | 0.068 | 0 | 0 |
| trend | 960 | 8,949 | 0.373 | 1.598 | -0.867 | 0.056 | 0.077 | 7,388 | 0.367 | 1.842 | -0.878 | 0.142 | 0.177 | 0 | 0 |

**M15**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 192 | 675,387 | 0.329 | 1.549 | -0.877 | -0.077 | -0.021 | 492,463 | 0.332 | 1.593 | -0.907 | -0.074 | 0.005 | 0 | 0 |
| trend | 192 | 96,972 | 0.314 | 1.596 | -0.870 | -0.091 | -0.032 | 70,639 | 0.321 | 1.695 | -0.914 | -0.075 | 0.001 | 0 | 0 |

## Exit (TM mean target, E1, E2, E3)

All timeframes pooled:

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | 992 | 358,519 | 0.354 | 1.653 | -0.997 | -0.059 | -0.011 | 271,967 | 0.350 | 1.685 | -1.017 | -0.071 | -0.008 | 0 | 0 |
| E2 | 992 | 355,270 | 0.242 | 2.111 | -0.778 | -0.067 | -0.019 | 269,392 | 0.240 | 2.187 | -0.798 | -0.073 | -0.011 | 0 | 0 |
| E3 | 992 | 352,027 | 0.309 | 1.576 | -0.808 | -0.071 | -0.020 | 266,064 | 0.308 | 1.623 | -0.835 | -0.078 | -0.012 | 0 | 0 |
| TM | 992 | 205,883 | 0.480 | 0.955 | -1.013 | -0.068 | -0.017 | 157,556 | 0.476 | 0.932 | -1.020 | -0.091 | -0.024 | 0 | 0 |

Per timeframe:

**H1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | 96 | 93,759 | 0.357 | 1.675 | -0.995 | -0.041 | -0.005 | 82,325 | 0.343 | 1.703 | -1.005 | -0.076 | -0.026 | 0 | 0 |
| E2 | 96 | 93,104 | 0.245 | 2.133 | -0.776 | -0.047 | -0.008 | 81,733 | 0.235 | 2.192 | -0.796 | -0.083 | -0.034 | 0 | 0 |
| E3 | 96 | 93,151 | 0.325 | 1.438 | -0.767 | -0.051 | -0.009 | 81,527 | 0.314 | 1.438 | -0.792 | -0.093 | -0.043 | 0 | 0 |
| TM | 96 | 52,526 | 0.483 | 0.958 | -1.002 | -0.055 | -0.014 | 45,079 | 0.477 | 0.919 | -1.011 | -0.090 | -0.035 | 0 | 0 |

**H4**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | 320 | 30,985 | 0.365 | 1.754 | -1.016 | -0.006 | 0.025 | 23,241 | 0.325 | 1.756 | -1.022 | -0.119 | -0.093 | 0 | 0 |
| E2 | 320 | 30,762 | 0.243 | 2.312 | -0.782 | -0.006 | 0.025 | 23,154 | 0.213 | 2.298 | -0.804 | -0.122 | -0.099 | 0 | 0 |
| E3 | 320 | 30,255 | 0.334 | 1.777 | -0.834 | 0.038 | 0.067 | 23,160 | 0.297 | 1.489 | -0.817 | -0.131 | -0.106 | 0 | 0 |
| TM | 320 | 18,471 | 0.501 | 0.995 | -1.047 | -0.024 | 0.007 | 12,992 | 0.472 | 0.960 | -1.022 | -0.086 | -0.055 | 0 | 0 |

**D1**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | 480 | 15,516 | 0.338 | 1.680 | -1.023 | -0.110 | -0.084 | 7,943 | 0.383 | 1.771 | -0.995 | 0.064 | 0.101 | 0 | 0 |
| E2 | 480 | 15,373 | 0.236 | 2.101 | -0.812 | -0.107 | -0.078 | 7,910 | 0.247 | 2.385 | -0.787 | 0.053 | 0.081 | 0 | 0 |
| E3 | 480 | 15,206 | 0.310 | 1.513 | -0.873 | -0.133 | -0.106 | 7,846 | 0.340 | 1.832 | -0.808 | 0.088 | 0.118 | 0 | 0 |
| TM | 480 | 10,232 | 0.434 | 0.987 | -1.045 | -0.164 | -0.133 | 4,967 | 0.503 | 1.069 | -0.999 | 0.041 | 0.077 | 0 | 0 |

**M15**

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | 96 | 218,259 | 0.353 | 1.627 | -0.994 | -0.070 | -0.014 | 158,458 | 0.356 | 1.662 | -1.024 | -0.069 | 0.008 | 0 | 0 |
| E2 | 96 | 216,031 | 0.241 | 2.074 | -0.775 | -0.081 | -0.027 | 156,595 | 0.246 | 2.161 | -0.799 | -0.066 | 0.009 | 0 | 0 |
| E3 | 96 | 213,415 | 0.299 | 1.613 | -0.816 | -0.090 | -0.031 | 153,531 | 0.305 | 1.732 | -0.861 | -0.071 | 0.012 | 0 | 0 |
| TM | 96 | 124,654 | 0.479 | 0.945 | -1.010 | -0.072 | -0.012 | 94,518 | 0.474 | 0.927 | -1.025 | -0.100 | -0.020 | 0 | 0 |

## Per timeframe (all definitions pooled)

|  | defs x cells | trades A | win A | avg win A (R) | avg loss A (R) | mean R A net | mean R A zero cost | trades B | win B | avg win B (R) | avg loss B (R) | mean R B net | mean R B zero cost | passed A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 3,968 | 1,271,699 | 0.331 | 1.563 | -0.876 | -0.066 | -0.017 | 964,979 | 0.328 | 1.593 | -0.897 | -0.077 | -0.013 | 0 | 0 |
| D1 | 1,920 | 56,327 | 0.320 | 1.550 | -0.922 | -0.126 | -0.097 | 28,666 | 0.354 | 1.732 | -0.879 | 0.064 | 0.096 | 0 | 0 |
| H1 | 384 | 332,540 | 0.337 | 1.542 | -0.862 | -0.048 | -0.008 | 290,664 | 0.325 | 1.552 | -0.879 | -0.085 | -0.034 | 0 | 0 |
| H4 | 1,280 | 110,473 | 0.345 | 1.685 | -0.896 | 0.003 | 0.033 | 82,547 | 0.309 | 1.598 | -0.895 | -0.118 | -0.092 | 0 | 0 |
| M15 | 384 | 772,359 | 0.327 | 1.554 | -0.876 | -0.079 | -0.022 | 563,102 | 0.331 | 1.606 | -0.908 | -0.074 | 0.005 | 0 | 0 |

## Descriptive: X candles against comparison bars (not counted, no trades)

X candle = D2 stretch, range >= 1.5 A, lowest low of 20 bars, close in the upper half (V0, both sides). Comparison bar = same D2 stretch and 20-bar extreme but NOT an exhaustion candle (range < 1.5 A or close in the lower half). All events with 32 bars of data after them, no one-position rule. hold3 / hold32 = no bar within 3 / 32 bars trades beyond the extreme of the candle; mean = the high (low for shorts) reaches the EMA20 of the candle within 32 bars before the extreme is broken; N2 = a confirming close within 3 bars (as N2).

| tf | part | candles | events | extreme holds 3 bars | extreme holds 32 bars | mean reached before break | with N2 confirmation |
|---|---|---|---|---|---|---|---|
| ALL | A | X | 79,028 | 0.729 | 0.337 | 0.509 | 0.359 |
| ALL | A | comparison | 671,440 | 0.342 | 0.118 | 0.175 | 0.200 |
| ALL | B | X | 54,045 | 0.718 | 0.335 | 0.517 | 0.408 |
| ALL | B | comparison | 436,599 | 0.317 | 0.108 | 0.167 | 0.202 |
| D1 | A | X | 2,980 | 0.710 | 0.302 | 0.449 | 0.408 |
| D1 | A | comparison | 39,001 | 0.286 | 0.094 | 0.156 | 0.217 |
| D1 | B | X | 1,559 | 0.763 | 0.359 | 0.526 | 0.431 |
| D1 | B | comparison | 22,842 | 0.287 | 0.095 | 0.157 | 0.211 |
| H1 | A | X | 18,724 | 0.753 | 0.329 | 0.522 | 0.356 |
| H1 | A | comparison | 180,776 | 0.340 | 0.110 | 0.166 | 0.190 |
| H1 | B | X | 14,975 | 0.732 | 0.348 | 0.536 | 0.392 |
| H1 | B | comparison | 130,564 | 0.320 | 0.104 | 0.161 | 0.192 |
| H4 | A | X | 6,885 | 0.793 | 0.322 | 0.507 | 0.346 |
| H4 | A | comparison | 75,017 | 0.332 | 0.099 | 0.162 | 0.188 |
| H4 | B | X | 4,869 | 0.809 | 0.319 | 0.539 | 0.379 |
| H4 | B | comparison | 49,339 | 0.310 | 0.092 | 0.157 | 0.187 |
| M15 | A | X | 50,439 | 0.713 | 0.344 | 0.507 | 0.358 |
| M15 | A | comparison | 376,646 | 0.351 | 0.129 | 0.183 | 0.206 |
| M15 | B | X | 32,642 | 0.695 | 0.331 | 0.505 | 0.418 |
| M15 | B | comparison | 233,854 | 0.320 | 0.114 | 0.173 | 0.210 |

By cell: `tables/x15_descriptive.csv` (every cell and part).

## Part-A passers and survivors

Part-A passers: 0; survivors: 0. Chance expectation for N = 3968: 5.36 passers, 0.123 survivors (see Counts).

No definition passed part A (negative result, in full: all definitions are in `tables/x15_definitions.csv.gz`).

## Decisions (numbered; the programme text is not changed)

X-1. Fill before cancel inside the bar that first trades below the low of X. N1: the programme says "cancelled by an EARLIER bar trading below the low of X", so the
order is still alive in that bar and fills if the bar reaches the order price (the stop of the position, low of X - 0.25 A, then counts in the same bar). N3: a limit at
the high of X is crossed before price can reach the low of X (or the bar opens through it), so the limit fills first in that bar and the stop then counts; the order is gone
for every later bar. Encoded as expire_bars = min(3, offset of the first breaking bar) for N1 and min(6, break offset - N2 bar offset) for N3.
X-2. Bars counted from X: the candle X itself is bar 0; N1 is valid on X+1..X+3; the N2 window is X+1..X+3 (a close above high of X + 0.1 A, strictly above); the first such
bar is used; "no bar since X (included) below the low of X" = no bar X+1..k, including the confirming bar k, trades below the low of X (equal is not below); X itself cannot
break its own low. N2 enters at the open of bar k+1 (market). N3 is placed at the close of the N2 bar k and is valid on k+1..k+6 (not on bar k).
X-3. Entry reference of the 4 A skip: close of the signal bar for market entries (X for N0, k for N2), the order price for N1 (high of X + 0.1 A) and N3 (high of X); decided
when the signal exists (for N1 and N3 before any fill). The stop distance used for R, the floor 0.5 A and the cost per R is the usual one from the actual fill.
X-4. A = ATR(20) at bar X for every row (also for N2 and N3, whose signal bar is later); mean = EMA20 of the close (pandas ewm span 20, adjust false, min 20 values).
Stretch uses the low of X; D3 and V1 are narrower subsets of the same X set, so D2/V0 contain every candle; V1 uses the mean of the tick volume of the 20 bars before X
(missing or zero mean: false).
X-5. TM target = EMA20 of the last closed bar before the entry bar, i.e. ema[fill bar - 1] (for a pending order the fill bar), fixed at that price; at most 32 bars from
the entry bar; skipped when the target is less than 0.5 R beyond the entry reference, R = max(|reference - stop|, 0.5 A) (long: target - reference). A filled order whose
target is skipped opens no position and frees the fill bar. A target that the entry bar's own high reaches counts in a market-entry bar (stop first) but not in the fill bar
of a stop or limit order, as the programme requires.
X-6. One position or pending order per instrument and definition: a signal that arrives while the previous position or pending order is alive at the close of its signal bar
is dropped (status blocked), also when the previous order is a not-yet-filled N1 or N3; an order that expires or is cancelled frees the bar it ends in. Each definition is
its own simulation, so N0..N3, exits, stretch, volume and filter do not block each other.
X-7. Filter trend: the stage-3 higher-timeframe trend flag (M15: H1 trend of s3k) read at the signal bar (X for N0 and N1, the N2 bar for N2 and N3), long needs the up flag,
short the down flag.
X-8. Short side = exact mirror: the long code runs on (-open, -low, -high, -close), EMA negated, trend flags swapped, prices negated back (tested against hand-made short
prices and as trade-level mirror of the long scenes).
X-9. Fills: market buy at the next open + spread; stop entry max(order price, open + spread) (short: min(order price, open), bid bars); limit as stage 3c; costs, D-034
unit loading, D-035 spread test, D-046 and the M15 history start rule as in the context run (asserted for every unit).
X-10. Descriptive part: the mean is the EMA20 at X (fixed); "mean reached before the extreme breaks" = some bar X+1..X+32 with high >= mean (short: low <= mean) strictly before
the first bar that trades below the low of X (short: above the high of X); a bar that reaches the mean and breaks the extreme in the same bar does not count. hold3 / hold32:
no bar X+1..X+3 / X+1..X+32 trades below the low of X. Events without 32 following bars are left out. Comparison bars are D2-stretched 20-bar-low bars that are not X;
both groups and sides are pooled; parts A / B by the cell boundary of the event's bar time.
X-11. Random benchmark: the stage-3 routine for the part-A passers, with market entries at random eligible bars, each definition's own realised stop distances and, for TM,
its realised target distances as a natural target (32 bars); pending-order entries (N1, N3) are therefore compared with random market entries of the same risk geometry.
X-12. Registry: one row per definition x cell in reports/registry_stage3p.csv.gz (variant id S15-<stretch>-<volume>-<entry>-<filter>-<exit>-<tf>-<track>-<group>:<cell>, family
s3p_exhaustion), all counted; the summary row in reports/registry.csv is EXHAUSTION-S3P:<run>, its n_trades is the number of definitions x cells counted (N). The pooled
split tables use trade-weighted means over overlapping definitions and are not tests.

