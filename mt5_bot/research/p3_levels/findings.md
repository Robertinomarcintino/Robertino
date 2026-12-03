# Level census: how price behaves at levels, against arbitrary lines

Programme `library/00_phase3_programme.md` section 3d (fixed). Descriptive only: no trading rule, no entry or exit, no costs, nothing counts toward N. Discovery data only, stage-1 cells on H1, H4 and D1 (D-034 history rules).

**Run P3-0032 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 | 28 cells, 732 instruments, 4,267,006 bars | bootstrap: 500 resamples of ISO weeks, seed 20261210 (labelled as bootstrap everywhere).**

## 1. Plain answer

Read: a test is a bar that comes to a level (previous close more than 0.25 A beyond it, the bar's extreme within 0.1 A of it). *Bounce share* = of the tests that resolve within N bars, the share that first move 1 A away from the level rather than 1 A through it (a bar that does both counts as a break). *Arbitrary lines* = the same level moved by +1.37 A and by -1.37 A, run through identical code, compared side by side (see decision 6). *Difference* = level minus arbitrary lines; interval = 90% bootstrap over ISO weeks. Verdict *above* / *below* needs the same sign in both halves of the history AND an interval that excludes zero; everything else is *not different*. Sorted by the N=12 difference. Level types: see the key at the end of this section.

### H1 forex majors and minors (group:H1|fx_major_minor)

Events pooled over 48 level types; verdicts N=12: 2 above / 24 not different / 22 below; N=48: 3 above / 23 not different / 22 below.

| level type | events | bounce share at level (N=12) | at arbitrary lines | difference | 90% bootstrap interval | N=48 difference | half 1 / half 2 (N=12) | same sign in both halves (12 / 48) | verdict (12 / 48) |
|---|---|---|---|---|---|---|---|---|---|
| LL20 | 54968 | 0.704 | 0.686 | +0.018 | [+0.013, +0.022] | +0.019 | +0.031 / +0.004 | yes / yes | above / above |
| HH20 | 55671 | 0.702 | 0.686 | +0.016 | [+0.012, +0.021] | +0.018 | +0.032 / +0.000 | yes / yes | above / above |
| SMA200x24 | 9800 | 0.699 | 0.692 | +0.007 | [-0.001, +0.015] | +0.008 | +0.003 / +0.010 | yes / yes | not different / not different |
| LL55 | 31844 | 0.701 | 0.695 | +0.006 | [+0.000, +0.012] | +0.007 | +0.023 / -0.011 | no / no | not different / not different |
| SMA200x4 | 23622 | 0.695 | 0.690 | +0.006 | [-0.000, +0.011] | +0.005 | +0.006 / +0.004 | yes / yes | not different / not different |
| EMA50x4 | 54449 | 0.691 | 0.688 | +0.004 | [-0.000, +0.008] | +0.004 | +0.004 / +0.004 | yes / yes | not different / above |
| SMA50x4 | 47532 | 0.693 | 0.689 | +0.003 | [-0.001, +0.008] | +0.004 | +0.003 / +0.004 | yes / yes | not different / not different |
| HH55 | 33083 | 0.702 | 0.699 | +0.003 | [-0.003, +0.008] | +0.005 | +0.024 / -0.018 | no / no | not different / not different |
| EMA100 | 76282 | 0.689 | 0.687 | +0.002 | [-0.000, +0.005] | +0.003 | +0.002 / +0.002 | yes / yes | not different / not different |
| SMA20x24 | 31996 | 0.693 | 0.691 | +0.002 | [-0.003, +0.007] | +0.001 | +0.001 / +0.003 | yes / no | not different / not different |
| EMA200 | 53896 | 0.690 | 0.688 | +0.002 | [-0.002, +0.006] | +0.002 | +0.004 / -0.000 | no / yes | not different / not different |
| SMA200 | 47145 | 0.690 | 0.689 | +0.001 | [-0.004, +0.005] | +0.002 | +0.002 / +0.000 | yes / yes | not different / not different |
| SMA100 | 67994 | 0.688 | 0.687 | +0.001 | [-0.002, +0.004] | +0.001 | +0.000 / +0.001 | yes / yes | not different / not different |
| EMA50x24 | 23106 | 0.694 | 0.693 | +0.000 | [-0.005, +0.006] | +0.000 | +0.002 / -0.001 | no / no | not different / not different |
| EMA20x4 | 85996 | 0.686 | 0.686 | +0.000 | [-0.003, +0.003] | +0.000 | +0.001 / -0.001 | no / no | not different / not different |
| EMA20x24 | 36961 | 0.691 | 0.691 | -0.000 | [-0.004, +0.004] | -0.000 | +0.000 / -0.000 | no / no | not different / not different |
| Mid24 | 32191 | 0.690 | 0.690 | -0.000 | [-0.005, +0.005] | -0.001 | -0.002 / +0.001 | no / no | not different / not different |
| EMA200x4 | 27338 | 0.695 | 0.696 | -0.001 | [-0.006, +0.004] | -0.001 | +0.000 / -0.002 | no / no | not different / not different |
| SMA20x4 | 77145 | 0.686 | 0.687 | -0.001 | [-0.004, +0.002] | -0.001 | +0.001 / -0.004 | no / no | not different / not different |
| SMA50 | 96596 | 0.683 | 0.684 | -0.001 | [-0.004, +0.002] | -0.001 | -0.003 / +0.000 | no / no | not different / not different |
| SMA50x24 | 19537 | 0.695 | 0.696 | -0.001 | [-0.008, +0.004] | -0.001 | +0.001 / -0.003 | no / no | not different / not different |
| AsiaL | 79361 | 0.695 | 0.697 | -0.002 | [-0.005, +0.001] | -0.002 | +0.006 / -0.009 | no / no | not different / not different |
| PWC | 64646 | 0.681 | 0.683 | -0.002 | [-0.006, +0.002] | -0.003 | -0.003 / -0.001 | yes / yes | not different / not different |
| EMA200x24 | 11349 | 0.686 | 0.690 | -0.004 | [-0.012, +0.003] | -0.004 | -0.004 / -0.004 | yes / yes | not different / not different |
| VN5d | 63227 | 0.677 | 0.681 | -0.004 | [-0.008, -0.001] | -0.005 | -0.004 / -0.005 | yes / yes | below / below |
| EMA50 | 106644 | 0.680 | 0.684 | -0.004 | [-0.007, -0.001] | -0.005 | -0.003 / -0.006 | yes / yes | below / below |
| Round | 99838 | 0.682 | 0.688 | -0.005 | [-0.008, -0.003] | -0.005 | -0.005 / -0.006 | yes / yes | below / below |
| PMH | 14344 | 0.689 | 0.695 | -0.006 | [-0.013, +0.001] | -0.006 | -0.015 / +0.003 | no / no | not different / not different |
| AsiaH | 82079 | 0.690 | 0.698 | -0.008 | [-0.012, -0.005] | -0.008 | +0.002 / -0.019 | no / no | not different / not different |
| PML | 13289 | 0.679 | 0.688 | -0.009 | [-0.017, -0.002] | -0.008 | -0.016 / -0.002 | yes / yes | below / below |
| PDL | 71586 | 0.675 | 0.684 | -0.010 | [-0.013, -0.006] | -0.010 | -0.010 / -0.009 | yes / yes | below / below |
| PWL | 29323 | 0.680 | 0.690 | -0.010 | [-0.015, -0.005] | -0.009 | -0.011 / -0.009 | yes / yes | below / below |
| PDH | 73886 | 0.672 | 0.683 | -0.011 | [-0.014, -0.008] | -0.011 | -0.009 / -0.013 | yes / yes | below / below |
| PWH | 30307 | 0.679 | 0.691 | -0.011 | [-0.017, -0.007] | -0.011 | -0.008 / -0.015 | yes / yes | below / below |
| VWAP_month | 54309 | 0.678 | 0.691 | -0.013 | [-0.017, -0.008] | -0.013 | -0.016 / -0.010 | yes / yes | below / below |
| VN1d | 103477 | 0.664 | 0.681 | -0.017 | [-0.020, -0.014] | -0.017 | -0.019 / -0.015 | yes / yes | below / below |
| SMA20 | 148880 | 0.662 | 0.685 | -0.023 | [-0.026, -0.020] | -0.023 | -0.026 / -0.021 | yes / yes | below / below |
| MTx | 147494 | 0.660 | 0.689 | -0.029 | [-0.031, -0.026] | -0.028 | -0.031 / -0.026 | yes / yes | below / below |
| VWAP_week | 104552 | 0.668 | 0.699 | -0.031 | [-0.034, -0.028] | -0.032 | -0.028 / -0.035 | yes / yes | below / below |
| EMA20 | 154890 | 0.660 | 0.693 | -0.033 | [-0.036, -0.030] | -0.033 | -0.037 / -0.031 | yes / yes | below / below |
| VWAP_day_m2sd | 90825 | 0.665 | 0.699 | -0.034 | [-0.038, -0.031] | -0.034 | -0.033 / -0.038 | yes / yes | below / below |
| VWAP_day_p2sd | 91851 | 0.660 | 0.700 | -0.040 | [-0.044, -0.036] | -0.039 | -0.037 / -0.045 | yes / yes | below / below |
| PDC | 133524 | 0.650 | 0.693 | -0.043 | [-0.046, -0.040] | -0.044 | -0.045 / -0.042 | yes / yes | below / below |
| DayOpen | 135187 | 0.650 | 0.694 | -0.044 | [-0.047, -0.041] | -0.044 | -0.048 / -0.041 | yes / yes | below / below |
| MT | 144309 | 0.649 | 0.701 | -0.052 | [-0.054, -0.049] | -0.052 | -0.058 / -0.046 | yes / yes | below / below |
| SMA9 | 202623 | 0.635 | 0.719 | -0.084 | [-0.087, -0.081] | -0.084 | -0.090 / -0.079 | yes / yes | below / below |
| VWAP_day | 175658 | 0.629 | 0.731 | -0.102 | [-0.105, -0.099] | -0.102 | -0.108 / -0.098 | yes / yes | below / below |
| EMA9 | 193967 | 0.633 | 0.745 | -0.112 | [-0.115, -0.109] | -0.113 | -0.120 / -0.106 | yes / yes | below / below |

### H1 indices (group:H1|index)

Events pooled over 48 level types; verdicts N=12: 2 above / 28 not different / 18 below; N=48: 1 above / 29 not different / 18 below.

| level type | events | bounce share at level (N=12) | at arbitrary lines | difference | 90% bootstrap interval | N=48 difference | half 1 / half 2 (N=12) | same sign in both halves (12 / 48) | verdict (12 / 48) |
|---|---|---|---|---|---|---|---|---|---|
| EMA50x4 | 3754 | 0.654 | 0.634 | +0.020 | [+0.005, +0.035] | +0.020 | +0.022 / +0.017 | yes / yes | above / above |
| LL20 | 3564 | 0.669 | 0.651 | +0.018 | [+0.002, +0.035] | +0.017 | +0.024 / +0.011 | yes / yes | above / not different |
| Round | 7177 | 0.659 | 0.649 | +0.009 | [-0.001, +0.019] | +0.009 | +0.018 / +0.003 | yes / yes | not different / not different |
| SMA200 | 3119 | 0.640 | 0.631 | +0.009 | [-0.005, +0.026] | +0.009 | +0.002 / +0.016 | yes / yes | not different / not different |
| SMA20x24 | 2346 | 0.650 | 0.642 | +0.008 | [-0.010, +0.027] | +0.006 | +0.025 / -0.007 | no / no | not different / not different |
| SMA50x4 | 3298 | 0.642 | 0.638 | +0.004 | [-0.009, +0.018] | +0.005 | -0.000 / +0.010 | no / yes | not different / not different |
| PWC | 4359 | 0.640 | 0.636 | +0.004 | [-0.011, +0.019] | +0.005 | +0.009 / -0.001 | no / yes | not different / not different |
| EMA20x24 | 2553 | 0.642 | 0.638 | +0.004 | [-0.016, +0.023] | +0.003 | +0.027 / -0.018 | no / no | not different / not different |
| Mid24 | 2284 | 0.636 | 0.633 | +0.003 | [-0.012, +0.019] | +0.006 | +0.007 / +0.001 | yes / yes | not different / not different |
| EMA50x24 | 1477 | 0.638 | 0.636 | +0.002 | [-0.021, +0.026] | -0.000 | -0.007 / +0.010 | no / no | not different / not different |
| PWL | 1799 | 0.642 | 0.640 | +0.001 | [-0.016, +0.021] | +0.001 | +0.006 / -0.002 | no / no | not different / not different |
| EMA200 | 3549 | 0.642 | 0.641 | +0.001 | [-0.015, +0.016] | +0.003 | -0.016 / +0.016 | no / no | not different / not different |
| SMA200x24 | 442 | 0.642 | 0.642 | +0.000 | [-0.041, +0.043] | +0.002 | +0.047 / -0.014 | no / no | not different / not different |
| SMA50 | 6338 | 0.643 | 0.643 | -0.001 | [-0.012, +0.011] | -0.001 | -0.007 / +0.005 | no / no | not different / not different |
| EMA100 | 5019 | 0.639 | 0.641 | -0.001 | [-0.016, +0.011] | -0.003 | -0.010 / +0.006 | no / no | not different / not different |
| VN5d | 4439 | 0.632 | 0.634 | -0.002 | [-0.015, +0.011] | -0.003 | -0.013 / +0.009 | no / no | not different / not different |
| LL55 | 1965 | 0.660 | 0.662 | -0.002 | [-0.026, +0.020] | -0.003 | -0.012 / +0.006 | no / no | not different / not different |
| PDL | 4566 | 0.635 | 0.638 | -0.003 | [-0.015, +0.010] | -0.002 | +0.009 / -0.014 | no / no | not different / not different |
| SMA20x4 | 5209 | 0.645 | 0.649 | -0.003 | [-0.018, +0.010] | -0.002 | -0.000 / -0.006 | yes / no | not different / not different |
| EMA200x24 | 439 | 0.659 | 0.663 | -0.004 | [-0.052, +0.037] | -0.002 | +0.040 / -0.024 | no / no | not different / not different |
| SMA200x4 | 1546 | 0.642 | 0.649 | -0.007 | [-0.031, +0.018] | -0.007 | -0.009 / -0.007 | yes / yes | not different / not different |
| SMA100 | 4447 | 0.635 | 0.643 | -0.008 | [-0.023, +0.006] | -0.009 | -0.025 / +0.008 | no / no | not different / not different |
| AsiaL | 5334 | 0.648 | 0.656 | -0.008 | [-0.023, +0.007] | -0.009 | +0.013 / -0.028 | no / no | not different / not different |
| EMA200x4 | 1751 | 0.638 | 0.646 | -0.008 | [-0.032, +0.013] | -0.010 | +0.001 / -0.016 | no / yes | not different / not different |
| EMA20x4 | 5894 | 0.637 | 0.646 | -0.008 | [-0.020, +0.004] | -0.010 | -0.014 / -0.004 | yes / yes | not different / not different |
| EMA50 | 6970 | 0.642 | 0.652 | -0.010 | [-0.021, +0.001] | -0.009 | -0.024 / +0.002 | no / no | not different / not different |
| SMA50x24 | 1282 | 0.652 | 0.663 | -0.011 | [-0.040, +0.018] | -0.009 | +0.008 / -0.027 | no / no | not different / not different |
| VWAP_month | 3786 | 0.632 | 0.644 | -0.013 | [-0.028, +0.004] | -0.013 | -0.019 / -0.005 | yes / yes | not different / not different |
| PMH | 1213 | 0.650 | 0.663 | -0.014 | [-0.039, +0.011] | -0.010 | -0.009 / -0.017 | yes / yes | not different / not different |
| PML | 737 | 0.635 | 0.651 | -0.016 | [-0.048, +0.015] | -0.014 | -0.030 / -0.004 | yes / yes | not different / not different |
| PDC | 8623 | 0.625 | 0.643 | -0.018 | [-0.029, -0.007] | -0.018 | -0.034 / -0.005 | yes / yes | below / below |
| SMA20 | 9914 | 0.628 | 0.648 | -0.020 | [-0.030, -0.010] | -0.020 | -0.022 / -0.018 | yes / yes | below / below |
| MTx | 10056 | 0.622 | 0.643 | -0.021 | [-0.030, -0.012] | -0.021 | -0.025 / -0.018 | yes / yes | below / below |
| VWAP_day_m2sd | 5701 | 0.641 | 0.662 | -0.022 | [-0.038, -0.005] | -0.020 | -0.028 / -0.016 | yes / yes | below / below |
| VN1d | 7227 | 0.616 | 0.639 | -0.023 | [-0.035, -0.012] | -0.025 | -0.008 / -0.036 | yes / yes | below / below |
| PWH | 2565 | 0.632 | 0.657 | -0.026 | [-0.044, -0.008] | -0.025 | -0.012 / -0.039 | yes / yes | below / below |
| PDH | 5426 | 0.621 | 0.649 | -0.028 | [-0.041, -0.015] | -0.028 | -0.024 / -0.032 | yes / yes | below / below |
| EMA20 | 10378 | 0.624 | 0.655 | -0.031 | [-0.041, -0.021] | -0.030 | -0.028 / -0.033 | yes / yes | below / below |
| DayOpen | 9037 | 0.627 | 0.658 | -0.032 | [-0.042, -0.022] | -0.031 | -0.037 / -0.027 | yes / yes | below / below |
| VWAP_week | 7602 | 0.623 | 0.664 | -0.042 | [-0.053, -0.032] | -0.043 | -0.055 / -0.030 | yes / yes | below / below |
| AsiaH | 5910 | 0.624 | 0.668 | -0.044 | [-0.059, -0.030] | -0.044 | -0.052 / -0.036 | yes / yes | below / below |
| HH20 | 4059 | 0.632 | 0.680 | -0.048 | [-0.064, -0.030] | -0.047 | -0.049 / -0.046 | yes / yes | below / below |
| MT | 9456 | 0.607 | 0.655 | -0.048 | [-0.058, -0.038] | -0.048 | -0.050 / -0.046 | yes / yes | below / below |
| SMA9 | 13329 | 0.603 | 0.662 | -0.059 | [-0.067, -0.050] | -0.059 | -0.065 / -0.054 | yes / yes | below / below |
| HH55 | 2529 | 0.631 | 0.692 | -0.062 | [-0.083, -0.041] | -0.062 | -0.057 / -0.066 | yes / yes | below / below |
| VWAP_day_p2sd | 6092 | 0.610 | 0.689 | -0.078 | [-0.093, -0.064] | -0.078 | -0.071 / -0.086 | yes / yes | below / below |
| EMA9 | 13061 | 0.601 | 0.687 | -0.086 | [-0.097, -0.075] | -0.086 | -0.090 / -0.083 | yes / yes | below / below |
| VWAP_day | 12197 | 0.605 | 0.702 | -0.097 | [-0.107, -0.087] | -0.096 | -0.110 / -0.086 | yes / yes | below / below |

### D1 US shares (group:D1|share_us)

Events pooled over 38 level types; verdicts N=12: 0 above / 28 not different / 10 below; N=48: 0 above / 28 not different / 10 below.

| level type | events | bounce share at level (N=12) | at arbitrary lines | difference | 90% bootstrap interval | N=48 difference | half 1 / half 2 (N=12) | same sign in both halves (12 / 48) | verdict (12 / 48) |
|---|---|---|---|---|---|---|---|---|---|
| Mid24 | 388 | 0.637 | 0.602 | +0.035 | [-0.017, +0.082] | +0.031 | +0.048 / +0.028 | yes / yes | not different / not different |
| SMA200x4 | 179 | 0.637 | 0.613 | +0.024 | [-0.046, +0.099] | +0.027 | -0.069 / +0.073 | no / no | not different / not different |
| HH55 | 2438 | 0.636 | 0.618 | +0.018 | [-0.006, +0.041] | +0.019 | +0.003 / +0.035 | yes / yes | not different / not different |
| SMA50x24 | 99 | 0.680 | 0.669 | +0.012 | [-0.078, +0.101] | +0.008 | +0.108 / -0.050 | no / no | not different / not different |
| EMA200x4 | 194 | 0.639 | 0.628 | +0.011 | [-0.052, +0.073] | +0.009 | -0.006 / +0.028 | no / no | not different / not different |
| HH20 | 3736 | 0.616 | 0.609 | +0.007 | [-0.017, +0.027] | +0.009 | +0.012 / +0.002 | yes / yes | not different / not different |
| LL55 | 1111 | 0.684 | 0.680 | +0.004 | [-0.026, +0.031] | +0.005 | +0.013 / +0.002 | yes / yes | not different / not different |
| PWH | 9141 | 0.605 | 0.603 | +0.002 | [-0.012, +0.016] | +0.002 | -0.006 / +0.011 | no / no | not different / not different |
| SMA50 | 4992 | 0.628 | 0.626 | +0.002 | [-0.014, +0.017] | +0.001 | -0.012 / +0.014 | no / no | not different / not different |
| SMA20 | 8880 | 0.611 | 0.613 | -0.002 | [-0.014, +0.010] | -0.001 | -0.010 / +0.007 | no / no | not different / not different |
| PWL | 7876 | 0.622 | 0.623 | -0.002 | [-0.018, +0.013] | -0.002 | +0.020 / -0.028 | no / no | not different / not different |
| EMA100 | 3476 | 0.631 | 0.633 | -0.002 | [-0.022, +0.014] | -0.004 | -0.030 / +0.019 | no / no | not different / not different |
| EMA50x4 | 1481 | 0.617 | 0.620 | -0.003 | [-0.026, +0.018] | -0.003 | -0.016 / +0.005 | no / no | not different / not different |
| EMA200 | 1490 | 0.618 | 0.623 | -0.005 | [-0.029, +0.018] | -0.005 | -0.009 / -0.003 | yes / yes | not different / not different |
| PMH | 5577 | 0.616 | 0.622 | -0.006 | [-0.019, +0.006] | -0.005 | -0.009 / -0.002 | yes / yes | not different / not different |
| SMA100 | 3073 | 0.627 | 0.633 | -0.006 | [-0.023, +0.009] | -0.007 | -0.027 / +0.009 | no / no | not different / not different |
| EMA20x4 | 4164 | 0.630 | 0.636 | -0.007 | [-0.022, +0.009] | -0.005 | -0.007 / -0.005 | yes / yes | not different / not different |
| MTx | 6231 | 0.623 | 0.629 | -0.007 | [-0.020, +0.009] | -0.008 | +0.005 / -0.016 | no / no | not different / not different |
| SMA200 | 1255 | 0.611 | 0.618 | -0.007 | [-0.034, +0.021] | -0.008 | +0.013 / -0.016 | no / no | not different / not different |
| LL20 | 2734 | 0.654 | 0.662 | -0.008 | [-0.031, +0.012] | -0.008 | -0.021 / +0.005 | no / no | not different / not different |
| EMA20 | 9403 | 0.611 | 0.621 | -0.010 | [-0.023, +0.003] | -0.009 | -0.017 / -0.002 | yes / yes | not different / not different |
| SMA20x24 | 306 | 0.610 | 0.620 | -0.010 | [-0.066, +0.044] | -0.009 | -0.047 / +0.018 | no / no | not different / not different |
| PML | 3350 | 0.620 | 0.631 | -0.011 | [-0.031, +0.007] | -0.012 | -0.006 / -0.018 | yes / yes | not different / not different |
| SMA20x4 | 3704 | 0.617 | 0.630 | -0.014 | [-0.030, +0.001] | -0.014 | -0.023 / -0.006 | yes / yes | not different / not different |
| EMA50 | 5674 | 0.613 | 0.628 | -0.015 | [-0.031, -0.001] | -0.016 | -0.019 / -0.013 | yes / yes | below / below |
| EMA20x24 | 355 | 0.617 | 0.634 | -0.016 | [-0.062, +0.032] | -0.018 | -0.026 / -0.009 | yes / yes | not different / not different |
| MT | 6430 | 0.618 | 0.637 | -0.019 | [-0.031, -0.008] | -0.021 | +0.007 / -0.040 | no / no | not different / not different |
| SMA50x4 | 1246 | 0.600 | 0.621 | -0.021 | [-0.048, +0.008] | -0.022 | +0.001 / -0.031 | no / yes | not different / not different |
| Round | 11330 | 0.594 | 0.638 | -0.044 | [-0.056, -0.035] | -0.044 | -0.045 / -0.044 | yes / yes | below / below |
| EMA50x24 | 84 | 0.548 | 0.597 | -0.050 | [-0.156, +0.059] | -0.050 | -0.072 / -0.032 | yes / yes | not different / not different |
| SMA9 | 12249 | 0.584 | 0.635 | -0.051 | [-0.066, -0.039] | -0.051 | -0.057 / -0.043 | yes / yes | below / below |
| PWC | 10666 | 0.595 | 0.652 | -0.056 | [-0.072, -0.040] | -0.056 | -0.051 / -0.065 | yes / yes | below / below |
| VWAP_month | 7201 | 0.591 | 0.658 | -0.067 | [-0.086, -0.049] | -0.066 | -0.059 / -0.077 | yes / yes | below / below |
| EMA9 | 11921 | 0.585 | 0.657 | -0.071 | [-0.088, -0.059] | -0.071 | -0.073 / -0.069 | yes / yes | below / below |
| VN5d | 8345 | 0.582 | 0.661 | -0.079 | [-0.093, -0.066] | -0.080 | -0.080 / -0.079 | yes / yes | below / below |
| PDL | 5300 | 0.596 | 0.712 | -0.116 | [-0.149, -0.078] | -0.117 | -0.081 / -0.157 | yes / yes | below / below |
| VWAP_week | 7851 | 0.574 | 0.736 | -0.162 | [-0.180, -0.143] | -0.161 | -0.150 / -0.175 | yes / yes | below / below |
| PDH | 5392 | 0.524 | 0.727 | -0.202 | [-0.236, -0.170] | -0.202 | -0.205 / -0.202 | yes / yes | below / below |

**Level type key.** EMAn / SMAn: average of n bars of the timeframe; EMAnx4 / x24: of bars 4 / 24 times longer; VWAP_day / week / month: anchored VWAP, VWAP_day_p2sd / m2sd: day VWAP +/- 2 standard deviations; PDH, PDL, PDC: previous day high, low, close; DayOpen: today's open; PWH, PWL, PWC / PMH, PML: previous week / month; AsiaH, AsiaL: 00:00-08:59 range; Round: round numbers; HHn / LLn: highest high / lowest low of the previous n bars; MT: multi-touch level; MTx: multi-touch across the timeframe, x4 and x24; VN1d / VN5d: volume node of the previous day / 5 days; Mid24: midpoint of the last swing high and low of x24 bars.

## 2. How many level types are above, not different from, or below arbitrary lines

| scope | level types | events (real) | above / not different / below (N=12) | above / not different / below (N=48) |
|---|---|---|---|---|
| class:D1|commodity | 38 | 61941 | 0 / 23 / 15 | 0 / 23 / 15 |
| class:D1|crypto | 38 | 8092 | 1 / 31 / 6 | 1 / 30 / 7 |
| class:D1|fx | 40 | 445718 | 1 / 21 / 18 | 1 / 21 / 18 |
| class:D1|index | 38 | 71900 | 1 / 24 / 13 | 1 / 23 / 14 |
| class:D1|shares_etf | 40 | 307471 | 0 / 27 / 13 | 0 / 27 / 13 |
| class:H1|fx | 48 | 5816322 | 3 / 23 / 22 | 2 / 25 / 21 |
| class:H1|index | 48 | 243818 | 2 / 28 / 18 | 1 / 29 / 18 |
| class:H4|commodity | 46 | 57307 | 1 / 28 / 17 | 1 / 27 / 18 |
| class:H4|fx | 46 | 1769838 | 2 / 20 / 24 | 3 / 20 / 23 |
| class:H4|index | 46 | 90627 | 1 / 26 / 19 | 1 / 26 / 19 |
| class:H4|shares_etf | 46 | 493013 | 3 / 24 / 19 | 3 / 24 / 19 |
| group:D1|commodity | 38 | 61941 | 0 / 24 / 14 | 0 / 25 / 13 |
| group:D1|crypto | 38 | 8092 | 1 / 30 / 7 | 1 / 30 / 7 |
| group:D1|etf_us | 40 | 68078 | 0 / 28 / 12 | 0 / 28 / 12 |
| group:D1|fx_cross | 40 | 129626 | 1 / 24 / 15 | 1 / 25 / 14 |
| group:D1|fx_exotic | 38 | 95769 | 2 / 22 / 14 | 2 / 22 / 14 |
| group:D1|fx_major_minor | 40 | 220323 | 1 / 21 / 18 | 1 / 20 / 19 |
| group:D1|index | 38 | 71900 | 1 / 24 / 13 | 1 / 23 / 14 |
| group:D1|share_au | 32 | 27678 | 0 / 23 / 9 | 0 / 23 / 9 |
| group:D1|share_de | 36 | 4347 | 1 / 29 / 6 | 1 / 28 / 7 |
| group:D1|share_europe_other | 36 | 14678 | 2 / 25 / 9 | 3 / 24 / 9 |
| group:D1|share_uk | 32 | 13368 | 2 / 18 / 12 | 2 / 18 / 12 |
| group:D1|share_us | 38 | 179322 | 0 / 28 / 10 | 0 / 28 / 10 |
| group:H1|fx_cross | 48 | 2207745 | 3 / 28 / 17 | 3 / 28 / 17 |
| group:H1|fx_major_minor | 48 | 3608577 | 2 / 24 / 22 | 3 / 23 / 22 |
| group:H1|index | 48 | 243818 | 2 / 28 / 18 | 1 / 29 / 18 |
| group:H4|commodity | 46 | 57307 | 1 / 28 / 17 | 1 / 27 / 18 |
| group:H4|etf_us | 46 | 42426 | 1 / 33 / 12 | 2 / 32 / 12 |
| group:H4|fx_cross | 46 | 674216 | 6 / 22 / 18 | 5 / 22 / 19 |
| group:H4|fx_major_minor | 46 | 1095622 | 0 / 23 / 23 | 1 / 21 / 24 |
| group:H4|index | 46 | 90627 | 1 / 26 / 19 | 1 / 26 / 19 |
| group:H4|share_au | 42 | 24687 | 1 / 33 / 8 | 1 / 33 / 8 |
| group:H4|share_europe_other | 44 | 44443 | 1 / 30 / 13 | 1 / 30 / 13 |
| group:H4|share_us | 46 | 381457 | 2 / 23 / 21 | 1 / 24 / 21 |

With about 48 level types per scope and a 90% interval, roughly 2 to 3 types per scope would land above and as many below by chance alone even if no level differed from an arbitrary line; the sign-in-both-halves rule removes about three quarters of those, so about 1 per side per scope can still be chance. Scopes are not independent (the pooled scopes contain their cells; neighbouring level types share events).

Tables: `tables/c_verdict_counts.csv`, `tables/c_reliable.csv` (all level types classed above or below in a pooled scope), `tables/c_ranking.csv` (ranking per timeframe and asset class), `tables/c_results.csv.gz` (every number, every scope: cell, timeframe and group, timeframe and asset class).

## 3. Ranking per timeframe and asset class (top and bottom 5 by N=12 excess)

**class:D1|commodity** (38 level types, 61,941 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | SMA20x24 | 385 | +0.034 | [-0.008, +0.083] | +0.032 | not different / not different |
| 2 | EMA50x4 | 899 | +0.025 | [-0.007, +0.056] | +0.027 | not different / not different |
| 3 | EMA50x24 | 102 | +0.024 | [-0.071, +0.121] | +0.023 | not different / not different |
| 4 | SMA20 | 2608 | +0.011 | [-0.010, +0.030] | +0.009 | not different / not different |
| 5 | EMA200 | 890 | +0.005 | [-0.023, +0.034] | +0.003 | not different / not different |
| 38 | PDH | 1589 | -0.267 | [-0.302, -0.238] | -0.267 | below / below |
| 37 | VWAP_week | 3444 | -0.231 | [-0.250, -0.211] | -0.233 | below / below |
| 36 | PDL | 1646 | -0.200 | [-0.235, -0.166] | -0.203 | below / below |
| 35 | EMA9 | 3458 | -0.105 | [-0.123, -0.087] | -0.107 | below / below |
| 34 | VN5d | 3634 | -0.097 | [-0.116, -0.080] | -0.097 | below / below |

**class:D1|crypto** (38 level types, 8,092 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | LL55 | 56 | +0.119 | [-0.018, +0.258] | +0.159 | not different / not different |
| 2 | PML | 107 | +0.099 | [+0.002, +0.194] | +0.105 | above / above |
| 3 | SMA20x24 | 36 | +0.085 | [-0.070, +0.250] | +0.095 | not different / not different |
| 4 | EMA50x4 | 125 | +0.048 | [-0.043, +0.140] | +0.041 | not different / not different |
| 5 | EMA200 | 127 | +0.038 | [-0.064, +0.146] | +0.021 | not different / not different |
| 38 | EMA50x24 | 8 | -0.301 | [-0.590, -0.083] | -0.210 | not different / not different |
| 37 | SMA200x4 | 16 | -0.160 | [-0.431, +0.169] | -0.160 | not different / not different |
| 36 | PDH | 247 | -0.143 | [-0.235, -0.049] | -0.137 | below / below |
| 35 | VN5d | 520 | -0.121 | [-0.176, -0.075] | -0.122 | below / below |
| 34 | VWAP_week | 484 | -0.116 | [-0.182, -0.056] | -0.120 | below / below |

**class:D1|fx** (40 level types, 445,718 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | EMA200x4 | 2873 | +0.031 | [+0.015, +0.047] | +0.032 | above / above |
| 2 | EMA50x24 | 1957 | +0.022 | [+0.000, +0.042] | +0.022 | not different / not different |
| 3 | SMA100 | 8579 | +0.009 | [-0.000, +0.018] | +0.008 | not different / not different |
| 4 | HH20 | 6538 | +0.007 | [-0.006, +0.020] | +0.008 | not different / not different |
| 5 | LL55 | 3679 | +0.007 | [-0.008, +0.022] | +0.007 | not different / not different |
| 40 | VWAP_week | 24161 | -0.239 | [-0.249, -0.229] | -0.239 | below / below |
| 39 | PDH | 11238 | -0.211 | [-0.227, -0.195] | -0.211 | below / below |
| 38 | PDL | 11428 | -0.201 | [-0.216, -0.186] | -0.201 | below / below |
| 37 | EMA9 | 24551 | -0.124 | [-0.134, -0.115] | -0.125 | below / below |
| 36 | VN5d | 25585 | -0.121 | [-0.129, -0.113] | -0.121 | below / below |

**class:D1|index** (38 level types, 71,900 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | SMA100 | 1414 | +0.041 | [+0.017, +0.063] | +0.040 | above / above |
| 2 | SMA50x24 | 152 | +0.038 | [-0.032, +0.106] | +0.048 | not different / not different |
| 3 | Mid24 | 420 | +0.020 | [-0.024, +0.061] | +0.022 | not different / not different |
| 4 | SMA200 | 850 | +0.016 | [-0.012, +0.044] | +0.017 | not different / not different |
| 5 | SMA50x4 | 850 | +0.010 | [-0.017, +0.038] | +0.009 | not different / not different |
| 38 | VWAP_week | 3913 | -0.238 | [-0.259, -0.214] | -0.236 | below / below |
| 37 | PDL | 1797 | -0.208 | [-0.248, -0.163] | -0.209 | below / below |
| 36 | PDH | 1909 | -0.177 | [-0.217, -0.135] | -0.178 | below / below |
| 35 | VN5d | 4086 | -0.109 | [-0.127, -0.091] | -0.108 | below / below |
| 34 | EMA9 | 4079 | -0.094 | [-0.114, -0.073] | -0.093 | below / below |

**class:D1|shares_etf** (40 level types, 307,471 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | SMA200x24 | 16 | +0.029 | [-0.200, +0.241] | +0.029 | not different / not different |
| 2 | Mid24 | 870 | +0.021 | [-0.005, +0.050] | +0.020 | not different / not different |
| 3 | SMA50x24 | 223 | +0.017 | [-0.044, +0.072] | +0.015 | not different / not different |
| 4 | HH55 | 3895 | +0.014 | [-0.006, +0.034] | +0.015 | not different / not different |
| 5 | SMA20x24 | 704 | +0.012 | [-0.022, +0.048] | +0.013 | not different / not different |
| 40 | PDH | 9014 | -0.206 | [-0.234, -0.181] | -0.205 | below / below |
| 39 | VWAP_week | 15210 | -0.156 | [-0.172, -0.139] | -0.155 | below / below |
| 38 | PDL | 8586 | -0.125 | [-0.152, -0.096] | -0.125 | below / below |
| 37 | VN5d | 16211 | -0.076 | [-0.087, -0.066] | -0.076 | below / below |
| 36 | EMA9 | 19597 | -0.062 | [-0.074, -0.051] | -0.061 | below / below |

**class:H1|fx** (48 level types, 5,816,322 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | LL20 | 87970 | +0.025 | [+0.021, +0.028] | +0.026 | above / above |
| 2 | HH20 | 89302 | +0.024 | [+0.020, +0.027] | +0.026 | above / above |
| 3 | HH55 | 52923 | +0.011 | [+0.007, +0.015] | +0.013 | not different / not different |
| 4 | LL55 | 50906 | +0.011 | [+0.007, +0.015] | +0.012 | not different / not different |
| 5 | SMA200x24 | 16208 | +0.004 | [-0.002, +0.011] | +0.005 | not different / not different |
| 48 | EMA9 | 309005 | -0.115 | [-0.118, -0.113] | -0.117 | below / below |
| 47 | VWAP_day | 280024 | -0.105 | [-0.108, -0.103] | -0.105 | below / below |
| 46 | SMA9 | 323386 | -0.086 | [-0.089, -0.083] | -0.087 | below / below |
| 45 | MT | 230111 | -0.054 | [-0.056, -0.052] | -0.054 | below / below |
| 44 | DayOpen | 219997 | -0.048 | [-0.051, -0.046] | -0.049 | below / below |

**class:H1|index** (48 level types, 243,818 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | EMA50x4 | 3754 | +0.020 | [+0.005, +0.035] | +0.020 | above / above |
| 2 | LL20 | 3564 | +0.018 | [+0.001, +0.034] | +0.017 | above / not different |
| 3 | Round | 7177 | +0.009 | [-0.000, +0.020] | +0.009 | not different / not different |
| 4 | SMA200 | 3119 | +0.009 | [-0.007, +0.025] | +0.009 | not different / not different |
| 5 | SMA20x24 | 2346 | +0.008 | [-0.011, +0.027] | +0.006 | not different / not different |
| 48 | VWAP_day | 12197 | -0.097 | [-0.107, -0.087] | -0.096 | below / below |
| 47 | EMA9 | 13061 | -0.086 | [-0.096, -0.076] | -0.086 | below / below |
| 46 | VWAP_day_p2sd | 6092 | -0.078 | [-0.092, -0.064] | -0.078 | below / below |
| 45 | HH55 | 2529 | -0.062 | [-0.084, -0.041] | -0.062 | below / below |
| 44 | SMA9 | 13329 | -0.059 | [-0.069, -0.050] | -0.059 | below / below |

**class:H4|commodity** (46 level types, 57,307 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | EMA200x4 | 375 | +0.067 | [+0.021, +0.113] | +0.061 | above / above |
| 2 | SMA50x24 | 270 | +0.028 | [-0.018, +0.076] | +0.027 | not different / not different |
| 3 | SMA20x24 | 452 | +0.024 | [-0.015, +0.060] | +0.025 | not different / not different |
| 4 | EMA50x24 | 330 | +0.019 | [-0.028, +0.067] | +0.018 | not different / not different |
| 5 | PMH | 454 | +0.007 | [-0.033, +0.047] | +0.006 | not different / not different |
| 46 | VWAP_day | 2553 | -0.211 | [-0.233, -0.188] | -0.210 | below / below |
| 45 | SMA200x24 | 29 | -0.129 | [-0.326, +0.070] | -0.129 | not different / not different |
| 44 | EMA200x24 | 44 | -0.101 | [-0.217, +0.011] | -0.107 | not different / not different |
| 43 | DayOpen | 2560 | -0.090 | [-0.108, -0.073] | -0.090 | below / below |
| 42 | LL55 | 356 | -0.090 | [-0.141, -0.042] | -0.091 | below / below |

**class:H4|fx** (46 level types, 1,769,838 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | LL55 | 13216 | +0.012 | [+0.004, +0.020] | +0.012 | above / above |
| 2 | HH20 | 22574 | +0.008 | [+0.001, +0.016] | +0.008 | not different / not different |
| 3 | HH55 | 13805 | +0.006 | [-0.002, +0.014] | +0.007 | not different / not different |
| 4 | EMA100 | 31990 | +0.006 | [+0.001, +0.011] | +0.006 | above / above |
| 5 | SMA100 | 27978 | +0.005 | [-0.000, +0.010] | +0.006 | not different / above |
| 46 | VWAP_day | 82083 | -0.208 | [-0.213, -0.203] | -0.209 | below / below |
| 45 | EMA9 | 80403 | -0.112 | [-0.117, -0.107] | -0.113 | below / below |
| 44 | PDC | 77358 | -0.096 | [-0.101, -0.092] | -0.096 | below / below |
| 43 | DayOpen | 77932 | -0.095 | [-0.100, -0.091] | -0.095 | below / below |
| 42 | VWAP_week | 66643 | -0.077 | [-0.081, -0.072] | -0.077 | below / below |

**class:H4|index** (46 level types, 90,627 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | SMA50x24 | 460 | +0.035 | [-0.006, +0.079] | +0.034 | not different / not different |
| 2 | SMA200 | 1026 | +0.032 | [+0.004, +0.060] | +0.033 | above / above |
| 3 | PML | 515 | +0.024 | [-0.015, +0.064] | +0.025 | not different / not different |
| 4 | EMA50x24 | 486 | +0.023 | [-0.015, +0.063] | +0.023 | not different / not different |
| 5 | EMA100 | 1673 | +0.019 | [-0.006, +0.044] | +0.019 | not different / not different |
| 46 | VWAP_day | 4089 | -0.211 | [-0.234, -0.190] | -0.211 | below / below |
| 45 | SMA200x24 | 52 | -0.112 | [-0.221, +0.016] | -0.112 | not different / not different |
| 44 | PDC | 3814 | -0.093 | [-0.111, -0.073] | -0.094 | below / below |
| 43 | EMA9 | 4239 | -0.091 | [-0.113, -0.070] | -0.089 | below / below |
| 42 | DayOpen | 3880 | -0.075 | [-0.094, -0.056] | -0.074 | below / below |

**class:H4|shares_etf** (46 level types, 493,013 events at the real levels)

| rank | level type | events | difference N=12 | interval | difference N=48 | verdict (12 / 48) |
|---|---|---|---|---|---|---|
| 1 | SMA200x4 | 2279 | +0.020 | [+0.000, +0.041] | +0.020 | above / above |
| 2 | HH20 | 7296 | +0.017 | [+0.003, +0.031] | +0.017 | above / above |
| 3 | PML | 4066 | +0.015 | [+0.003, +0.028] | +0.016 | above / above |
| 4 | EMA200x24 | 215 | +0.014 | [-0.047, +0.079] | +0.012 | not different / not different |
| 5 | SMA20x4 | 12175 | +0.008 | [-0.001, +0.017] | +0.008 | not different / not different |
| 46 | VWAP_day | 13777 | -0.257 | [-0.271, -0.243] | -0.257 | below / below |
| 45 | VN1d | 20648 | -0.105 | [-0.114, -0.096] | -0.105 | below / below |
| 44 | VWAP_week | 18720 | -0.103 | [-0.114, -0.092] | -0.103 | below / below |
| 43 | PDC | 15625 | -0.098 | [-0.110, -0.081] | -0.098 | below / below |
| 42 | AsiaH | 2899 | -0.074 | [-0.092, -0.054] | -0.074 | below / below |

## 4. Detail per family (headline scopes)

### H1 forex majors and minors

Per level type, real level against arbitrary lines (side-matched): share of test bars closing back on the side price came from; mean signed move after 12 bars (A, positive = away from the level) with its 90%% bootstrap interval for the difference; mean maximum favourable / adverse move within 12 bars (A); excess bounce share (N=12) with / against the higher-timeframe trend and for support / resistance tests. Events with no trend (neither) are not shown here but are in `c_results.csv.gz`.

### H1 indices

Per level type, real level against arbitrary lines (side-matched): share of test bars closing back on the side price came from; mean signed move after 12 bars (A, positive = away from the level) with its 90%% bootstrap interval for the difference; mean maximum favourable / adverse move within 12 bars (A); excess bounce share (N=12) with / against the higher-timeframe trend and for support / resistance tests. Events with no trend (neither) are not shown here but are in `c_results.csv.gz`.

### D1 US shares

Per level type, real level against arbitrary lines (side-matched): share of test bars closing back on the side price came from; mean signed move after 12 bars (A, positive = away from the level) with its 90%% bootstrap interval for the difference; mean maximum favourable / adverse move within 12 bars (A); excess bounce share (N=12) with / against the higher-timeframe trend and for support / resistance tests. Events with no trend (neither) are not shown here but are in `c_results.csv.gz`.

## Zones and volume (census part 2)

Programme v1.8, paragraph 'Zones and volume'. **Run P3-0036 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 | 28 cells, 732 instruments | bootstrap: 500 resamples of ISO weeks, seed 20261210 (labelled).** Same level families, cells, timeframes, arbitrary lines (+/-1.37 A), halves and bootstrap as part 1 (run P3-0032). Descriptive, no costs, not counted toward N. Tables: `z_zone_width.csv.gz`, `z_overshoot.csv.gz`, `z_volume_rejection.csv.gz` (+ `_verdicts.csv`); figure: `fig5_overshoot_percentiles.png`. Events in part 2 need 49 bars after the test bar (one more than part 1), so event counts differ from part 1 by a handful of end-of-series events.

**How to read.** *Zone half-width w*: a test needs the previous close more than w + 0.15 A beyond the level and the bar's extreme inside the zone; bounce = reaching the zone edge + 1 A on the side price came from before the far zone edge - 1 A; a bar that does both counts as a break. In one sentence: the w = 0.1 zone uses exactly the main event, but its targets are L +/- 1.1 A instead of L +/- 1 A, so its shares differ from part 1 (e.g. EURUSD H1 EMA9 0.636 against 0.613 for the same 13,882 events); the zone excess is a different, wider-target measure and need not equal the part-1 excess. *Overshoot*: for main-definition tests that end as a bounce within 48 bars, the deepest penetration through the level (A) before the bounce target was reached. *w90* = smallest tested half-width (0.1, 0.25, 0.5 A) that is at least the 90th percentile of the overshoot at the real levels ('>0.5' if none). *Volume / rejection*: test bar tick volume over the mean of the 20 bars before (below 1, 1 to 2, 2 or more) and rejection = the test bar closes in the third of its range away from the level; both known only at the test bar's close, so outcomes run from the open of the next bar (thresholds still L +/- 1 A); tests already decided inside the test bar are excluded from these shares and counted separately. *Effect* = [bounce share of the split minus that of all undecided tests] at the level, minus the same at the arbitrary lines (difference of differences, side-matched); 'higher' / 'lower' need the 90% bootstrap interval to exclude zero and the same sign in both halves, otherwise 'no change'.

### Counts of level types by scope

| scope | level types | w90 > 0.5 A | volume >= 2: higher / no change / lower | volume < 1: higher / no change / lower | rejection: higher / no change / lower |
|---|---|---|---|---|---|
| class:D1|commodity | 38 | 38 | 1 / 33 / 2 | 1 / 35 / 2 | 4 / 33 / 1 |
| class:D1|crypto | 38 | 38 | 0 / 24 / 0 | 1 / 33 / 2 | 3 / 29 / 1 |
| class:D1|fx | 40 | 40 | 0 / 37 / 1 | 1 / 39 / 0 | 2 / 38 / 0 |
| class:D1|index | 38 | 38 | 2 / 33 / 0 | 1 / 34 / 3 | 1 / 36 / 1 |
| class:D1|shares_etf | 40 | 40 | 4 / 33 / 2 | 3 / 36 / 1 | 4 / 32 / 4 |
| class:H1|fx | 48 | 48 | 1 / 44 / 3 | 9 / 30 / 9 | 6 / 30 / 12 |
| class:H1|index | 48 | 48 | 6 / 39 / 3 | 1 / 45 / 2 | 2 / 43 / 3 |
| class:H4|commodity | 46 | 46 | 1 / 43 / 1 | 1 / 41 / 4 | 1 / 43 / 2 |
| class:H4|fx | 46 | 46 | 3 / 40 / 3 | 2 / 34 / 10 | 2 / 40 / 4 |
| class:H4|index | 46 | 46 | 4 / 42 / 0 | 0 / 44 / 2 | 2 / 40 / 4 |
| class:H4|shares_etf | 46 | 46 | 5 / 39 / 2 | 2 / 42 / 2 | 1 / 39 / 6 |
| group:H1|fx_major_minor | 48 | 48 | 4 / 42 / 2 | 3 / 38 / 7 | 5 / 34 / 9 |
| group:H1|index | 48 | 48 | 5 / 41 / 2 | 2 / 43 / 3 | 3 / 42 / 3 |
| group:D1|share_us | 38 | 38 | 3 / 32 / 1 | 3 / 35 / 0 | 3 / 35 / 0 |

The overshoot of real levels is about the same as that of the arbitrary lines (see the 90th percentile columns and `fig5_overshoot_percentiles.png`): where price turns, it goes about as far through a level as through a line 1.37 A away. With a 1 A target on the far side, w90 is above 0.5 A for every level type in the headline scopes unless stated otherwise in the table.

### H1 forex majors and minors

Zone half-width containing 90% of the turns (w90): >0.5: 48 types. Volume 2 or more: 4 higher / 42 no change / 2 lower. Rejection close: 5 higher / 34 no change / 9 lower (effect on the N=12 bounce share from the next open, level against arbitrary lines).

| level type | tests | no penetration | median | p75 | p90 | p95 | arbitrary p90 | w90 | bounce diff w=0.10 | bounce diff w=0.25 | bounce diff w=0.50 | volume >= 2: effect [interval] | volume >= 2 | rejection: effect [interval] | rejection |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMA9 | 122041 | 0.19 | 0.22 | 0.50 | 0.76 | 0.87 | 0.72 | >0.5 | -0.112 | -0.100 | -0.067 | +0.017 [-0.005, +0.040] | no change | -0.021 [-0.030, -0.013] | lower |
| SMA9 | 128010 | 0.19 | 0.22 | 0.50 | 0.75 | 0.87 | 0.73 | >0.5 | -0.084 | -0.074 | -0.053 | +0.031 [+0.009, +0.050] | higher | -0.020 [-0.028, -0.013] | lower |
| EMA20 | 101760 | 0.20 | 0.20 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.034 | -0.032 | -0.027 | +0.008 [-0.014, +0.029] | no change | -0.008 [-0.016, -0.001] | lower |
| SMA20 | 98125 | 0.20 | 0.20 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.026 | -0.022 | -0.018 | +0.016 [-0.005, +0.037] | no change | -0.012 [-0.019, -0.005] | lower |
| EMA50 | 72141 | 0.20 | 0.20 | 0.47 | 0.73 | 0.85 | 0.73 | >0.5 | -0.005 | -0.006 | -0.006 | -0.007 [-0.027, +0.017] | no change | -0.003 [-0.012, +0.005] | no change |
| SMA50 | 65620 | 0.20 | 0.20 | 0.47 | 0.74 | 0.85 | 0.73 | >0.5 | -0.002 | -0.001 | +0.000 | -0.020 [-0.045, +0.007] | no change | +0.004 [-0.004, +0.012] | no change |
| EMA100 | 52335 | 0.20 | 0.20 | 0.47 | 0.74 | 0.85 | 0.74 | >0.5 | +0.003 | +0.004 | +0.003 | +0.005 [-0.025, +0.032] | no change | +0.007 [-0.002, +0.017] | no change |
| SMA100 | 46554 | 0.20 | 0.20 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | +0.002 | +0.001 | +0.001 | -0.000 [-0.032, +0.031] | no change | +0.001 [-0.009, +0.012] | no change |
| EMA200 | 37043 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | +0.001 | +0.000 | +0.004 | +0.023 [-0.008, +0.056] | no change | +0.013 [+0.002, +0.024] | higher |
| SMA200 | 32402 | 0.20 | 0.20 | 0.48 | 0.73 | 0.86 | 0.74 | >0.5 | -0.000 | +0.002 | -0.002 | -0.000 [-0.036, +0.035] | no change | +0.015 [+0.001, +0.028] | higher |
| EMA20x4 | 58715 | 0.20 | 0.20 | 0.47 | 0.73 | 0.86 | 0.74 | >0.5 | -0.001 | +0.000 | +0.000 | +0.000 [-0.026, +0.026] | no change | +0.006 [-0.002, +0.015] | no change |
| SMA20x4 | 52641 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | -0.001 | +0.001 | -0.004 | -0.016 [-0.045, +0.009] | no change | +0.002 [-0.007, +0.012] | no change |
| EMA50x4 | 37493 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | +0.003 | +0.002 | +0.004 | +0.014 [-0.015, +0.045] | no change | +0.018 [+0.007, +0.027] | higher |
| SMA50x4 | 32785 | 0.20 | 0.20 | 0.47 | 0.74 | 0.85 | 0.74 | >0.5 | +0.003 | -0.001 | -0.001 | -0.040 [-0.072, -0.004] | lower | +0.008 [-0.003, +0.020] | no change |
| EMA200x4 | 18903 | 0.20 | 0.21 | 0.48 | 0.73 | 0.86 | 0.74 | >0.5 | -0.000 | +0.002 | +0.006 | +0.033 [-0.010, +0.077] | no change | +0.008 [-0.007, +0.025] | no change |
| SMA200x4 | 16340 | 0.20 | 0.20 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | +0.006 | +0.004 | +0.005 | -0.010 [-0.063, +0.041] | no change | -0.003 [-0.022, +0.014] | no change |
| EMA20x24 | 25410 | 0.20 | 0.20 | 0.48 | 0.74 | 0.85 | 0.74 | >0.5 | +0.000 | -0.003 | +0.002 | +0.017 [-0.023, +0.055] | no change | -0.002 [-0.016, +0.012] | no change |
| SMA20x24 | 22068 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | +0.002 | +0.003 | +0.004 | +0.046 [+0.002, +0.089] | higher | -0.003 [-0.020, +0.012] | no change |
| EMA50x24 | 15935 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | +0.001 | -0.001 | +0.001 | +0.048 [+0.000, +0.103] | higher | +0.001 [-0.015, +0.020] | no change |
| SMA50x24 | 13512 | 0.20 | 0.20 | 0.47 | 0.73 | 0.85 | 0.74 | >0.5 | +0.003 | +0.001 | +0.002 | -0.016 [-0.067, +0.041] | no change | +0.007 [-0.011, +0.026] | no change |
| EMA200x24 | 7742 | 0.20 | 0.20 | 0.47 | 0.73 | 0.84 | 0.75 | >0.5 | +0.001 | +0.004 | +0.000 | -0.047 [-0.125, +0.020] | no change | +0.014 [-0.014, +0.039] | no change |
| SMA200x24 | 6829 | 0.19 | 0.21 | 0.47 | 0.74 | 0.86 | 0.73 | >0.5 | +0.002 | +0.004 | +0.005 | +0.019 [-0.062, +0.100] | no change | +0.009 [-0.021, +0.038] | no change |
| VWAP_day | 109906 | 0.19 | 0.22 | 0.50 | 0.75 | 0.87 | 0.72 | >0.5 | -0.102 | -0.085 | -0.057 | +0.022 [+0.001, +0.040] | higher | -0.026 [-0.034, -0.019] | lower |
| VWAP_day_p2sd | 60430 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.047 | -0.057 | -0.062 | +0.004 [-0.023, +0.029] | no change | -0.021 [-0.031, -0.011] | lower |
| VWAP_day_m2sd | 60124 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.042 | -0.049 | -0.058 | -0.006 [-0.032, +0.021] | no change | -0.010 [-0.020, -0.001] | lower |
| VWAP_week | 69381 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.032 | -0.024 | -0.012 | +0.013 [-0.008, +0.034] | no change | -0.008 [-0.017, +0.001] | no change |
| VWAP_month | 36629 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.012 | -0.010 | -0.006 | +0.021 [-0.014, +0.052] | no change | -0.001 [-0.012, +0.012] | no change |
| PDH | 49471 | 0.23 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.013 | -0.014 | -0.013 | -0.020 [-0.051, +0.008] | no change | +0.005 [-0.005, +0.015] | no change |
| PDL | 48096 | 0.22 | 0.21 | 0.49 | 0.75 | 0.86 | 0.74 | >0.5 | -0.010 | -0.012 | -0.005 | -0.009 [-0.040, +0.020] | no change | +0.010 [-0.000, +0.019] | no change |
| PDC | 86332 | 0.21 | 0.21 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.044 | -0.041 | -0.031 | +0.001 [-0.023, +0.024] | no change | -0.024 [-0.034, -0.016] | lower |
| DayOpen | 87488 | 0.21 | 0.21 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.044 | -0.042 | -0.032 | -0.008 [-0.029, +0.014] | no change | -0.020 [-0.028, -0.011] | lower |
| PWH | 20499 | 0.22 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.011 | -0.008 | -0.006 | +0.031 [-0.009, +0.075] | no change | +0.009 [-0.006, +0.025] | no change |
| PWL | 19868 | 0.21 | 0.21 | 0.49 | 0.76 | 0.87 | 0.75 | >0.5 | -0.009 | -0.007 | -0.004 | +0.006 [-0.042, +0.051] | no change | -0.006 [-0.022, +0.011] | no change |
| PWC | 43777 | 0.22 | 0.20 | 0.47 | 0.74 | 0.85 | 0.74 | >0.5 | -0.003 | -0.003 | +0.001 | +0.011 [-0.021, +0.045] | no change | +0.006 [-0.005, +0.016] | no change |
| PMH | 9837 | 0.23 | 0.20 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.005 | -0.006 | -0.009 | -0.042 [-0.107, +0.015] | no change | +0.031 [+0.008, +0.055] | higher |
| PML | 8987 | 0.22 | 0.21 | 0.47 | 0.73 | 0.85 | 0.74 | >0.5 | -0.006 | -0.011 | -0.008 | -0.104 [-0.172, -0.039] | lower | +0.005 [-0.020, +0.028] | no change |
| AsiaH | 56405 | 0.23 | 0.19 | 0.47 | 0.73 | 0.85 | 0.74 | >0.5 | -0.010 | -0.017 | -0.016 | +0.005 [-0.019, +0.029] | no change | -0.007 [-0.017, +0.003] | no change |
| AsiaL | 54947 | 0.23 | 0.20 | 0.47 | 0.74 | 0.86 | 0.73 | >0.5 | -0.005 | -0.008 | -0.016 | +0.004 [-0.020, +0.027] | no change | -0.000 [-0.011, +0.009] | no change |
| Round | 67837 | 0.22 | 0.21 | 0.49 | 0.75 | 0.87 | 0.74 | >0.5 | -0.006 | -0.006 | -0.008 | -0.018 [-0.042, +0.006] | no change | +0.007 [-0.002, +0.016] | no change |
| HH20 | 38963 | 0.23 | 0.19 | 0.47 | 0.73 | 0.85 | 0.75 | >0.5 | +0.011 | -0.003 | -0.022 | +0.014 [-0.021, +0.045] | no change | +0.035 [+0.022, +0.047] | higher |
| LL20 | 38607 | 0.24 | 0.20 | 0.47 | 0.74 | 0.86 | 0.75 | >0.5 | +0.012 | +0.001 | -0.017 | +0.026 [-0.009, +0.057] | no change | +0.007 [-0.006, +0.019] | no change |
| HH55 | 23178 | 0.24 | 0.20 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | +0.001 | -0.007 | -0.020 | +0.005 [-0.044, +0.053] | no change | +0.004 [-0.014, +0.022] | no change |
| LL55 | 22257 | 0.22 | 0.21 | 0.49 | 0.75 | 0.87 | 0.74 | >0.5 | +0.001 | -0.007 | -0.016 | +0.022 [-0.031, +0.070] | no change | +0.015 [-0.004, +0.033] | no change |
| MT | 93336 | 0.20 | 0.21 | 0.49 | 0.74 | 0.86 | 0.73 | >0.5 | -0.056 | -0.057 | -0.047 | -0.018 [-0.038, +0.001] | no change | -0.003 [-0.009, +0.003] | no change |
| MTx | 97018 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.032 | -0.034 | -0.028 | -0.011 [-0.029, +0.008] | no change | +0.001 [-0.005, +0.007] | no change |
| VN1d | 68364 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.73 | >0.5 | -0.017 | -0.013 | -0.006 | +0.021 [-0.005, +0.048] | no change | -0.002 [-0.010, +0.007] | no change |
| VN5d | 42584 | 0.20 | 0.21 | 0.48 | 0.74 | 0.86 | 0.74 | >0.5 | -0.005 | -0.001 | -0.001 | -0.006 [-0.037, +0.028] | no change | -0.010 [-0.022, +0.001] | no change |
| Mid24 | 22109 | 0.21 | 0.20 | 0.47 | 0.74 | 0.86 | 0.74 | >0.5 | -0.000 | -0.002 | +0.000 | -0.012 [-0.057, +0.032] | no change | -0.010 [-0.025, +0.004] | no change |

### H1 indices

Zone half-width containing 90% of the turns (w90): >0.5: 48 types. Volume 2 or more: 5 higher / 41 no change / 2 lower. Rejection close: 3 higher / 42 no change / 3 lower (effect on the N=12 bounce share from the next open, level against arbitrary lines).

| level type | tests | no penetration | median | p75 | p90 | p95 | arbitrary p90 | w90 | bounce diff w=0.10 | bounce diff w=0.25 | bounce diff w=0.50 | volume >= 2: effect [interval] | volume >= 2 | rejection: effect [interval] | rejection |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMA9 | 7826 | 0.17 | 0.25 | 0.53 | 0.78 | 0.89 | 0.75 | >0.5 | -0.090 | -0.082 | -0.048 | -0.016 [-0.068, +0.038] | no change | +0.018 [-0.017, +0.051] | no change |
| SMA9 | 7998 | 0.19 | 0.24 | 0.53 | 0.78 | 0.88 | 0.76 | >0.5 | -0.061 | -0.053 | -0.039 | -0.022 [-0.063, +0.016] | no change | -0.040 [-0.067, -0.014] | lower |
| EMA20 | 6456 | 0.18 | 0.25 | 0.52 | 0.77 | 0.88 | 0.76 | >0.5 | -0.033 | -0.039 | -0.035 | -0.043 [-0.090, +0.011] | no change | -0.023 [-0.051, +0.007] | no change |
| SMA20 | 6198 | 0.19 | 0.23 | 0.51 | 0.77 | 0.88 | 0.77 | >0.5 | -0.022 | -0.019 | -0.010 | -0.063 [-0.119, -0.008] | lower | -0.017 [-0.050, +0.016] | no change |
| EMA50 | 4463 | 0.18 | 0.23 | 0.51 | 0.76 | 0.87 | 0.78 | >0.5 | -0.016 | -0.012 | -0.006 | -0.052 [-0.109, +0.011] | no change | -0.002 [-0.042, +0.032] | no change |
| SMA50 | 4056 | 0.18 | 0.24 | 0.52 | 0.78 | 0.88 | 0.76 | >0.5 | -0.009 | -0.015 | -0.003 | -0.004 [-0.071, +0.048] | no change | -0.003 [-0.039, +0.034] | no change |
| EMA100 | 3193 | 0.18 | 0.24 | 0.51 | 0.77 | 0.88 | 0.77 | >0.5 | -0.008 | -0.004 | -0.001 | -0.007 [-0.076, +0.061] | no change | -0.022 [-0.062, +0.021] | no change |
| SMA100 | 2803 | 0.18 | 0.24 | 0.52 | 0.78 | 0.87 | 0.77 | >0.5 | -0.005 | +0.001 | -0.005 | +0.045 [-0.036, +0.116] | no change | +0.012 [-0.034, +0.057] | no change |
| EMA200 | 2275 | 0.18 | 0.24 | 0.53 | 0.77 | 0.88 | 0.77 | >0.5 | -0.003 | -0.004 | -0.004 | -0.019 [-0.098, +0.064] | no change | -0.024 [-0.079, +0.033] | no change |
| SMA200 | 1991 | 0.17 | 0.25 | 0.54 | 0.79 | 0.89 | 0.75 | >0.5 | +0.001 | +0.011 | +0.003 | +0.015 [-0.067, +0.104] | no change | +0.022 [-0.028, +0.070] | no change |
| EMA20x4 | 3731 | 0.17 | 0.25 | 0.52 | 0.77 | 0.88 | 0.78 | >0.5 | -0.011 | -0.010 | -0.000 | -0.081 [-0.140, -0.018] | lower | +0.024 [-0.010, +0.061] | no change |
| SMA20x4 | 3349 | 0.18 | 0.24 | 0.52 | 0.76 | 0.86 | 0.77 | >0.5 | -0.001 | -0.008 | -0.004 | +0.014 [-0.065, +0.091] | no change | -0.018 [-0.057, +0.023] | no change |
| EMA50x4 | 2444 | 0.18 | 0.23 | 0.52 | 0.78 | 0.87 | 0.77 | >0.5 | +0.018 | -0.002 | -0.007 | -0.009 [-0.085, +0.086] | no change | +0.001 [-0.050, +0.058] | no change |
| SMA50x4 | 2114 | 0.17 | 0.24 | 0.50 | 0.74 | 0.86 | 0.76 | >0.5 | +0.005 | +0.005 | -0.002 | +0.028 [-0.064, +0.122] | no change | +0.041 [-0.011, +0.090] | no change |
| EMA200x4 | 1109 | 0.18 | 0.24 | 0.53 | 0.77 | 0.89 | 0.78 | >0.5 | -0.011 | -0.006 | -0.003 | +0.043 [-0.068, +0.157] | no change | +0.069 [-0.007, +0.134] | no change |
| SMA200x4 | 989 | 0.17 | 0.24 | 0.52 | 0.77 | 0.87 | 0.77 | >0.5 | -0.009 | -0.012 | +0.002 | -0.098 [-0.211, +0.016] | no change | -0.008 [-0.091, +0.077] | no change |
| EMA20x24 | 1629 | 0.20 | 0.21 | 0.50 | 0.77 | 0.88 | 0.77 | >0.5 | +0.003 | -0.010 | +0.000 | -0.028 [-0.103, +0.054] | no change | +0.055 [+0.002, +0.108] | higher |
| SMA20x24 | 1519 | 0.19 | 0.21 | 0.50 | 0.77 | 0.89 | 0.76 | >0.5 | +0.004 | +0.005 | +0.006 | -0.049 [-0.159, +0.054] | no change | -0.051 [-0.129, +0.027] | no change |
| EMA50x24 | 936 | 0.17 | 0.25 | 0.52 | 0.77 | 0.86 | 0.78 | >0.5 | +0.005 | +0.020 | -0.009 | +0.140 [+0.020, +0.269] | higher | +0.014 [-0.065, +0.078] | no change |
| SMA50x24 | 834 | 0.20 | 0.23 | 0.50 | 0.76 | 0.86 | 0.76 | >0.5 | -0.014 | -0.015 | -0.021 | +0.004 [-0.152, +0.152] | no change | -0.024 [-0.107, +0.060] | no change |
| EMA200x24 | 288 | 0.19 | 0.21 | 0.47 | 0.70 | 0.85 | 0.77 | >0.5 | +0.003 | -0.005 | -0.030 | +0.528 [+0.360, +0.701] | no change | -0.074 [-0.194, +0.047] | no change |
| SMA200x24 | 283 | 0.16 | 0.24 | 0.53 | 0.77 | 0.89 | 0.77 | >0.5 | +0.004 | +0.026 | +0.017 | -0.152 [-0.423, +0.141] | no change | +0.111 [-0.012, +0.247] | no change |
| VWAP_day | 7351 | 0.18 | 0.24 | 0.52 | 0.77 | 0.88 | 0.75 | >0.5 | -0.094 | -0.082 | -0.047 | -0.057 [-0.111, -0.007] | no change | +0.012 [-0.024, +0.042] | no change |
| VWAP_day_p2sd | 3699 | 0.18 | 0.22 | 0.50 | 0.76 | 0.87 | 0.76 | >0.5 | -0.085 | -0.097 | -0.101 | +0.078 [+0.012, +0.145] | higher | -0.033 [-0.068, +0.004] | no change |
| VWAP_day_m2sd | 3651 | 0.18 | 0.24 | 0.52 | 0.76 | 0.87 | 0.75 | >0.5 | -0.027 | -0.037 | -0.048 | -0.026 [-0.101, +0.053] | no change | +0.004 [-0.036, +0.045] | no change |
| VWAP_week | 4710 | 0.19 | 0.23 | 0.50 | 0.76 | 0.87 | 0.76 | >0.5 | -0.043 | -0.041 | -0.023 | -0.057 [-0.117, +0.003] | no change | -0.003 [-0.039, +0.031] | no change |
| VWAP_month | 2376 | 0.18 | 0.24 | 0.50 | 0.74 | 0.87 | 0.76 | >0.5 | -0.008 | +0.003 | +0.006 | +0.046 [-0.043, +0.120] | no change | -0.029 [-0.078, +0.018] | no change |
| PDH | 3340 | 0.20 | 0.24 | 0.51 | 0.77 | 0.88 | 0.77 | >0.5 | -0.029 | -0.020 | -0.015 | +0.075 [-0.005, +0.141] | no change | +0.057 [+0.015, +0.101] | higher |
| PDL | 2893 | 0.20 | 0.24 | 0.52 | 0.78 | 0.88 | 0.79 | >0.5 | -0.003 | -0.005 | +0.010 | -0.087 [-0.169, +0.000] | no change | +0.024 [-0.019, +0.071] | no change |
| PDC | 5362 | 0.19 | 0.24 | 0.52 | 0.78 | 0.87 | 0.77 | >0.5 | -0.021 | -0.021 | -0.017 | +0.053 [-0.000, +0.098] | no change | +0.005 [-0.026, +0.037] | no change |
| DayOpen | 5642 | 0.19 | 0.23 | 0.51 | 0.75 | 0.86 | 0.76 | >0.5 | -0.028 | -0.023 | -0.027 | +0.016 [-0.041, +0.074] | no change | -0.034 [-0.069, -0.000] | lower |
| PWH | 1609 | 0.21 | 0.25 | 0.54 | 0.78 | 0.87 | 0.77 | >0.5 | -0.029 | -0.022 | -0.026 | +0.077 [-0.031, +0.183] | no change | +0.025 [-0.027, +0.084] | no change |
| PWL | 1149 | 0.17 | 0.25 | 0.55 | 0.80 | 0.89 | 0.78 | >0.5 | -0.009 | +0.015 | -0.000 | -0.035 [-0.145, +0.076] | no change | -0.057 [-0.122, +0.012] | no change |
| PWC | 2778 | 0.20 | 0.24 | 0.52 | 0.77 | 0.87 | 0.77 | >0.5 | +0.003 | +0.005 | -0.008 | -0.008 [-0.091, +0.079] | no change | +0.057 [+0.017, +0.103] | no change |
| PMH | 784 | 0.18 | 0.26 | 0.56 | 0.79 | 0.90 | 0.78 | >0.5 | -0.009 | -0.018 | -0.015 | +0.200 [+0.057, +0.364] | higher | +0.012 [-0.067, +0.094] | no change |
| PML | 466 | 0.20 | 0.21 | 0.51 | 0.75 | 0.88 | 0.76 | >0.5 | -0.012 | +0.026 | +0.031 | +0.195 [+0.026, +0.374] | higher | -0.010 [-0.130, +0.125] | no change |
| AsiaH | 3673 | 0.20 | 0.24 | 0.52 | 0.77 | 0.88 | 0.77 | >0.5 | -0.042 | -0.045 | -0.035 | +0.066 [+0.009, +0.125] | higher | -0.029 [-0.071, +0.015] | no change |
| AsiaL | 3444 | 0.19 | 0.25 | 0.55 | 0.77 | 0.89 | 0.77 | >0.5 | -0.008 | -0.010 | -0.018 | +0.037 [-0.019, +0.100] | no change | +0.031 [-0.006, +0.076] | no change |
| Round | 4704 | 0.19 | 0.23 | 0.51 | 0.76 | 0.87 | 0.77 | >0.5 | +0.010 | +0.002 | +0.011 | -0.004 [-0.064, +0.053] | no change | -0.009 [-0.039, +0.019] | no change |
| HH20 | 2552 | 0.21 | 0.24 | 0.51 | 0.76 | 0.87 | 0.77 | >0.5 | -0.053 | -0.051 | -0.053 | +0.051 [-0.039, +0.141] | no change | +0.010 [-0.035, +0.065] | no change |
| LL20 | 2379 | 0.20 | 0.24 | 0.53 | 0.76 | 0.88 | 0.76 | >0.5 | +0.018 | -0.003 | -0.001 | -0.032 [-0.119, +0.071] | no change | +0.020 [-0.033, +0.068] | no change |
| HH55 | 1584 | 0.20 | 0.26 | 0.54 | 0.78 | 0.88 | 0.74 | >0.5 | -0.062 | -0.052 | -0.048 | -0.002 [-0.120, +0.113] | no change | -0.018 [-0.088, +0.060] | no change |
| LL55 | 1295 | 0.19 | 0.27 | 0.53 | 0.80 | 0.90 | 0.77 | >0.5 | -0.002 | -0.008 | +0.001 | -0.037 [-0.168, +0.125] | no change | +0.010 [-0.059, +0.080] | no change |
| MT | 5716 | 0.18 | 0.24 | 0.52 | 0.79 | 0.88 | 0.77 | >0.5 | -0.053 | -0.064 | -0.046 | -0.009 [-0.062, +0.041] | no change | -0.028 [-0.055, -0.004] | lower |
| MTx | 6229 | 0.19 | 0.23 | 0.52 | 0.78 | 0.89 | 0.77 | >0.5 | -0.024 | -0.037 | -0.019 | +0.033 [-0.018, +0.079] | no change | -0.025 [-0.055, +0.006] | no change |
| VN1d | 4423 | 0.18 | 0.22 | 0.50 | 0.76 | 0.87 | 0.77 | >0.5 | -0.024 | -0.008 | -0.014 | +0.003 [-0.068, +0.069] | no change | +0.045 [+0.008, +0.076] | higher |
| VN5d | 2788 | 0.17 | 0.22 | 0.48 | 0.75 | 0.87 | 0.78 | >0.5 | -0.007 | -0.003 | -0.009 | -0.005 [-0.076, +0.074] | no change | +0.012 [-0.031, +0.054] | no change |
| Mid24 | 1450 | 0.19 | 0.24 | 0.53 | 0.79 | 0.91 | 0.76 | >0.5 | +0.010 | +0.013 | -0.010 | +0.064 [-0.063, +0.175] | no change | +0.013 [-0.049, +0.077] | no change |

### D1 US shares

Zone half-width containing 90% of the turns (w90): >0.5: 38 types. Volume 2 or more: 3 higher / 32 no change / 1 lower. Rejection close: 3 higher / 35 no change / 0 lower (effect on the N=12 bounce share from the next open, level against arbitrary lines).

| level type | tests | no penetration | median | p75 | p90 | p95 | arbitrary p90 | w90 | bounce diff w=0.10 | bounce diff w=0.25 | bounce diff w=0.50 | volume >= 2: effect [interval] | volume >= 2 | rejection: effect [interval] | rejection |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMA9 | 6957 | 0.18 | 0.23 | 0.51 | 0.77 | 0.88 | 0.73 | >0.5 | -0.064 | -0.050 | -0.025 | -0.079 [-0.167, +0.035] | no change | -0.015 [-0.044, +0.013] | no change |
| SMA9 | 7119 | 0.19 | 0.23 | 0.51 | 0.78 | 0.88 | 0.74 | >0.5 | -0.044 | -0.038 | -0.022 | -0.012 [-0.085, +0.067] | no change | -0.006 [-0.026, +0.016] | no change |
| EMA20 | 5727 | 0.19 | 0.21 | 0.48 | 0.76 | 0.87 | 0.76 | >0.5 | -0.010 | -0.009 | -0.003 | +0.034 [-0.084, +0.142] | no change | +0.012 [-0.013, +0.039] | no change |
| SMA20 | 5414 | 0.20 | 0.21 | 0.47 | 0.75 | 0.86 | 0.74 | >0.5 | +0.001 | +0.000 | +0.006 | +0.047 [-0.062, +0.167] | no change | -0.018 [-0.041, +0.006] | no change |
| EMA50 | 3457 | 0.18 | 0.21 | 0.50 | 0.76 | 0.87 | 0.74 | >0.5 | -0.013 | -0.007 | -0.001 | -0.129 [-0.238, +0.008] | no change | -0.010 [-0.040, +0.021] | no change |
| SMA50 | 3114 | 0.21 | 0.20 | 0.48 | 0.74 | 0.86 | 0.75 | >0.5 | -0.004 | -0.016 | -0.009 | -0.025 [-0.181, +0.120] | no change | +0.026 [-0.007, +0.060] | no change |
| EMA100 | 2181 | 0.21 | 0.20 | 0.48 | 0.72 | 0.83 | 0.74 | >0.5 | -0.013 | -0.001 | -0.002 | +0.050 [-0.092, +0.192] | no change | +0.008 [-0.027, +0.045] | no change |
| SMA100 | 1914 | 0.20 | 0.20 | 0.47 | 0.75 | 0.86 | 0.75 | >0.5 | -0.004 | -0.001 | -0.007 | +0.001 [-0.154, +0.161] | no change | -0.025 [-0.071, +0.021] | no change |
| EMA200 | 913 | 0.19 | 0.20 | 0.50 | 0.74 | 0.86 | 0.73 | >0.5 | -0.011 | -0.009 | -0.009 | +0.335 [+0.041, +0.654] | higher | +0.014 [-0.044, +0.073] | no change |
| SMA200 | 764 | 0.22 | 0.19 | 0.46 | 0.75 | 0.88 | 0.75 | >0.5 | -0.013 | -0.009 | +0.006 | +0.209 [-0.072, +0.530] | no change | -0.016 [-0.068, +0.043] | no change |
| EMA20x4 | 2613 | 0.20 | 0.18 | 0.45 | 0.72 | 0.84 | 0.73 | >0.5 | -0.007 | -0.000 | -0.008 | +0.027 [-0.163, +0.258] | no change | -0.009 [-0.049, +0.025] | no change |
| SMA20x4 | 2273 | 0.20 | 0.20 | 0.47 | 0.74 | 0.86 | 0.73 | >0.5 | -0.010 | -0.002 | -0.007 | -0.154 [-0.359, +0.084] | no change | +0.001 [-0.036, +0.033] | no change |
| EMA50x4 | 904 | 0.20 | 0.20 | 0.47 | 0.74 | 0.85 | 0.73 | >0.5 | +0.002 | -0.018 | -0.011 | +0.350 [+0.110, +0.603] | higher | +0.024 [-0.039, +0.087] | no change |
| SMA50x4 | 744 | 0.22 | 0.19 | 0.47 | 0.74 | 0.89 | 0.78 | >0.5 | -0.026 | -0.013 | +0.016 | +0.174 [-0.120, +0.475] | no change | +0.002 [-0.064, +0.062] | no change |
| EMA200x4 | 124 | 0.18 | 0.25 | 0.46 | 0.70 | 0.81 | 0.74 | >0.5 | +0.004 | +0.009 | +0.076 | -0.540 [-1.080, -0.006] | no change | +0.086 [-0.075, +0.225] | no change |
| SMA200x4 | 114 | 0.21 | 0.17 | 0.41 | 0.74 | 0.85 | 0.73 | >0.5 | +0.004 | +0.012 | +0.003 | -0.040 [-0.124, +0.051] | no change | +0.088 [-0.054, +0.250] | no change |
| EMA20x24 | 217 | 0.20 | 0.25 | 0.53 | 0.82 | 0.87 | 0.75 | >0.5 | -0.015 | -0.011 | -0.006 | +0.536 [-0.678, +0.934] | no change | +0.136 [+0.011, +0.256] | higher |
| SMA20x24 | 187 | 0.21 | 0.20 | 0.48 | 0.78 | 0.87 | 0.76 | >0.5 | -0.003 | +0.005 | +0.002 | +0.013 [-0.481, +0.540] | no change | +0.222 [+0.070, +0.365] | higher |
| EMA50x24 | 46 | 0.22 | 0.28 | 0.55 | 0.79 | 0.83 | 0.79 | >0.5 | -0.094 | -0.029 | -0.042 |   | n/a | +0.079 [-0.202, +0.336] | no change |
| SMA50x24 | 67 | 0.19 | 0.24 | 0.47 | 0.80 | 0.91 | 0.69 | >0.5 | +0.017 | +0.063 | -0.010 |   | n/a | +0.135 [-0.082, +0.335] | no change |
| VWAP_week | 4497 | 0.16 | 0.26 | 0.55 | 0.78 | 0.88 | 0.70 | >0.5 | -0.145 | -0.119 | -0.080 | -0.046 [-0.155, +0.061] | no change | -0.033 [-0.068, +0.002] | no change |
| VWAP_month | 4246 | 0.18 | 0.22 | 0.50 | 0.76 | 0.88 | 0.73 | >0.5 | -0.063 | -0.042 | -0.009 | -0.025 [-0.118, +0.062] | no change | -0.025 [-0.054, +0.003] | no change |
| PDH | 2817 | 0.19 | 0.25 | 0.54 | 0.78 | 0.88 | 0.68 | >0.5 | -0.199 | -0.208 | -0.151 | -0.140 [-0.342, +0.140] | no change | +0.003 [-0.057, +0.067] | no change |
| PDL | 3145 | 0.18 | 0.25 | 0.55 | 0.79 | 0.89 | 0.71 | >0.5 | -0.116 | -0.118 | -0.107 | +0.155 [-0.021, +0.332] | no change | +0.018 [-0.032, +0.068] | no change |
| PWH | 5502 | 0.21 | 0.21 | 0.49 | 0.75 | 0.87 | 0.75 | >0.5 | -0.005 | -0.009 | -0.027 | -0.026 [-0.133, +0.088] | no change | -0.025 [-0.055, +0.005] | no change |
| PWL | 4884 | 0.21 | 0.22 | 0.49 | 0.75 | 0.86 | 0.75 | >0.5 | -0.003 | -0.004 | -0.000 | -0.079 [-0.165, +0.021] | no change | +0.037 [+0.012, +0.062] | higher |
| PWC | 6333 | 0.19 | 0.23 | 0.51 | 0.77 | 0.88 | 0.73 | >0.5 | -0.052 | -0.022 | -0.010 | -0.108 [-0.211, -0.009] | lower | -0.015 [-0.044, +0.011] | no change |
| PMH | 3423 | 0.20 | 0.22 | 0.48 | 0.74 | 0.86 | 0.75 | >0.5 | -0.007 | -0.017 | -0.021 | -0.034 [-0.139, +0.084] | no change | -0.024 [-0.051, +0.003] | no change |
| PML | 2063 | 0.20 | 0.22 | 0.51 | 0.76 | 0.87 | 0.75 | >0.5 | -0.018 | -0.020 | -0.002 | -0.120 [-0.224, -0.009] | no change | -0.019 [-0.058, +0.024] | no change |
| Round | 6686 | 0.21 | 0.23 | 0.50 | 0.77 | 0.88 | 0.73 | >0.5 | -0.046 | -0.043 | -0.039 | -0.005 [-0.085, +0.071] | no change | -0.011 [-0.028, +0.005] | no change |
| HH20 | 2290 | 0.24 | 0.19 | 0.46 | 0.73 | 0.84 | 0.72 | >0.5 | -0.009 | -0.024 | -0.024 | +0.015 [-0.120, +0.187] | no change | -0.026 [-0.063, +0.012] | no change |
| LL20 | 1785 | 0.22 | 0.21 | 0.52 | 0.76 | 0.87 | 0.73 | >0.5 | -0.021 | -0.030 | -0.037 | +0.030 [-0.122, +0.178] | no change | +0.026 [-0.029, +0.076] | no change |
| HH55 | 1544 | 0.25 | 0.18 | 0.43 | 0.71 | 0.84 | 0.73 | >0.5 | -0.002 | -0.020 | -0.009 | +0.030 [-0.216, +0.257] | no change | -0.028 [-0.081, +0.027] | no change |
| LL55 | 758 | 0.21 | 0.20 | 0.50 | 0.78 | 0.88 | 0.72 | >0.5 | -0.000 | -0.007 | -0.012 | +0.018 [-0.169, +0.207] | no change | -0.007 [-0.082, +0.071] | no change |
| MT | 3947 | 0.19 | 0.21 | 0.49 | 0.77 | 0.88 | 0.74 | >0.5 | -0.021 | -0.032 | -0.030 | +0.021 [-0.069, +0.109] | no change | -0.015 [-0.040, +0.009] | no change |
| MTx | 3845 | 0.20 | 0.21 | 0.48 | 0.75 | 0.87 | 0.74 | >0.5 | -0.013 | -0.026 | -0.024 | +0.119 [+0.006, +0.226] | higher | -0.011 [-0.036, +0.011] | no change |
| VN5d | 4837 | 0.17 | 0.24 | 0.53 | 0.77 | 0.88 | 0.73 | >0.5 | -0.074 | -0.057 | -0.042 | -0.087 [-0.175, +0.018] | no change | +0.004 [-0.020, +0.029] | no change |
| Mid24 | 244 | 0.20 | 0.15 | 0.43 | 0.72 | 0.90 | 0.76 | >0.5 | +0.030 | +0.012 | +0.011 | -0.686 [-1.035, -0.372] | no change | +0.084 [-0.013, +0.187] | no change |

## What is NOT shown

- No costs: spreads, commission and financing are not applied. A bounce share above the arbitrary lines is not a profit.
- No entries, exits, stops or position sizing: bounce and break are price events measured from a level, not trades. Nothing here is a trading rule or a recommendation to trade.
- Tick volume is the number of price changes in the bar, not traded volume; VWAP and volume nodes are weighted by it.
- Bars cannot show the order of moves inside a bar: on H1, H4 and D1 a bar that reaches both +1 A and -1 A is counted as a break by rule, and the real order is unknown. The share of such bars grows with the timeframe.
- The 1 A threshold, the 12 and 48 bar windows, the 0.25 A / 0.1 A test bands and the 1.37 A shift are one fixed choice each; other choices were not tried.
- Where price meets a real level (an average, a prior-day extreme) it is usually in a different state from where it meets a line 1.37 A away (a line 1.37 A from the level is reached after a bigger move). A difference to the arbitrary lines therefore mixes the level itself with the state of the market when it is tested; it does not isolate the level.
- Superseded runs (not used for any number here): P3-0030 and P3-0031 (scope ids of group and asset-class scopes collided in the table; same numbers), P3-0034 (analysis bug in the half-split of part 2). P3-0035 (part 2: the zone edge w was added in price units instead of A, so every zone-width number was wrong; volume, rejection and overshoot were unaffected but are rerun too). The numbers come from P3-0032 (part 1) and P3-0036 (part 2).
- Levels are held fixed after the test bar (moving averages and VWAP move afterwards).
- Arbitrary lines at +/-1.37 A are other lines on the chart, not "no level": prices near them are not free of other levels. The comparison says whether a level behaves differently from a line a bit further up or down, not from nothing.
- Overlapping tests (nearby events of the same instrument, and the same price event seen by several level types) are not independent; the week-block bootstrap treats whole weeks as units, so it respects the overlap within a week and the dependence across instruments in a week, but not longer-range dependence.
- Descriptive means and shares in many level types and scopes: some verdicts will be chance (see section 2).
- Data: stage-1 cells and D-034 rules, discovery period only (long track to 2018-12-31, recent track to 2021-12-31). Nothing from validation or the sealed period.

## Decisions the specification left open (all applied everywhere, none tuned after results)

1. Event de-duplication is on the raw test flag: a bar is an event when the test condition holds there and did not hold in any of the 5 bars before (same level series, same side), not 'no earlier accepted event'.
2. Levels are held fixed at their value L[i] and A at bar i-1 for the whole outcome window (moving averages do not move after the test bar).
3. Outcome windows need N=48 bars after the test bar: events in the last 47 bars of a series are dropped for both N (so N=12 and N=48 use the same events).
4. Maximum favourable / adverse move is measured from the level in A and floored at 0 (never below the level on the favourable side).
5. 'Closing back' = test bar close strictly above L (support test) / strictly below L (resistance test).
6. Arbitrary-line baseline is side-matched: the pooled shifted-line value is computed per side (support test / resistance test) and re-weighted to the side mix of the real level's events, because some levels (N-bar highs, round-number neighbours) can only be tested from one side while their shifted copies can be tested from both.
7. Higher-timeframe blocks: H1 x4 = 4-hour blocks, x24 = server days (epoch-aligned); H4 x4 = 16-hour, x24 = 96-hour blocks aligned from the epoch; D1 x4 and x24 = blocks of 4 and 24 consecutive bars counted from the first bar of the series. A block counts as completed at the close of bar j when bar j is its last possible bar by the clock (bar close >= block end) or when a later block has started (then at that later bar).
8. Higher-timeframe trend at bar i-1: up when close[i-1] is above the EMA20 of x24 blocks (last completed block) and that EMA is higher than at the block before; down is the mirror; otherwise no trend (reported as a third class, not in with/against).
9. 'With trend' = support test in an up-trend or resistance test in a down-trend; 'against' = support test in a down-trend or resistance test in an up-trend.
10. Swing = bar whose high (low) equals the highest high (lowest low) of the 7-bar window centred on it (ties allowed, so two equal neighbouring extremes are both swings); a swing is usable from the close of its centre bar + 3 (higher-timeframe swings: from the completion of the block 3 blocks later).
11. Multi-touch: swing highs and lows pooled, swings whose centre bar lies in the last 250 bars before bar i; sorted by price; greedy clusters: a point joins while the cluster (including it) keeps every member within 0.25 A of the cluster mean (A at bar i-1); level = cluster mean; at least 3 points; nearest level above (level > close[i-1]) and nearest at or below. Cross-timeframe version: swings of the series, of x4 and of x24 blocks pooled (a higher-timeframe swing sits at the last base bar of its block for the window test); a cluster needs points from at least two of the three timeframes.
12. EMA = pandas ewm(span=n, adjust=False, min_periods=n) as in sim/features.py; SMA = rolling mean with min_periods=n; higher-timeframe averages run on the closes of the completed higher-timeframe blocks.
13. VWAP anchored at the server day / ISO week (Monday 00:00) / calendar month, typical price (H+L+C)/3 weighted by tick volume, value at the close of bar i-1 and only if bar i is in the same period as bar i-1 (the first bar of a period has no VWAP). Day-VWAP +- 2 standard deviations (volume-weighted standard deviation of the typical price about the VWAP) need at least 6 bars in the day (as in S7 of section 3c).
14. Previous day / week / month = the previous period that has bars in the series (weekends and holidays are skipped); on D1 'previous day' = the previous bar.
15. Today's open = open of the first bar of the server day, available from the second bar of the day on (the first bar's own open is not known at the close of bar i-1).
16. Asian range = high / low of the bars of the server day that lie wholly inside 00:00-08:59 (H1: hours 0-8; H4: the 00:00 and 04:00 bars; the 08:00 H4 bar ends at 12:00 and is excluded); used for bars opening at 09:00 or later that day.
17. Daily ATR (volume-node bin width, round-number step) = ATR(20) Wilder of daily bars built by grouping the unit's own bars by server day (on D1 the series itself) at the previous completed day; not a separately loaded D1 file.
18. Round numbers: step = largest of 1, 2, 5 x 10^k that is <= 2 x expanding median of the daily ATR up to the previous day; levels = nearest multiple at or below close[i-1] and the next multiple above.
19. Volume nodes: histogram of tick volume at each bar's typical price in bins of 0.25 x daily ATR (ATR at the previous day); previous-day node = fullest bin of the previous server day's bars, 5-day node = fullest bin of the previous 5 server days that have bars (needs 5 earlier days); node = bin centre, lowest bin wins ties. D1 uses the last 5 D1 bars.
20. Range midpoint (family 8): (last known swing high + last known swing low) / 2 of the x24 blocks, each the most recent one known at the close of bar i-1.
21. N-bar high / low: highest high / lowest low of bars i-N..i-1 (N = 20, 55).
