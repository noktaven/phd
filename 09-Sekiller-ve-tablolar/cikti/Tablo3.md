| Model | Form | Parameters | LOCO score (% of R) | Parameter | Unit | Value | 95% CI low | 95% CI high |
|---|---|---|---|---|---|---|---|---|
| Frozen model (main) | ln(R/R0) = f(x)·exp(β_T·u + β_I·I_ch + β_V·h100 + β_D·d0) | 7 | 5.93 | a | – | 2.1824 | 1.8678 | 2.6745 |
|  |  |  |  | s | – | 0.0662 | 0.0462 | 0.1028 |
|  |  |  |  | d | – | 0.0309 | 0.0190 | 0.0428 |
|  |  |  |  | β_T | 1000/K | 0.6708 | 0.4379 | 0.8809 |
|  |  |  |  | β_I | 1/C-rate | -0.1739 | -0.2753 | -0.0989 |
|  |  |  |  | β_V | – | 0.1584 | 0.0708 | 0.2583 |
|  |  |  |  | β_D | – | 0.0062 | -0.0953 | 0.0735 |
| Frozen model + T×charge (secondary) | frozen model + β_TI·u·I_ch in the exponent | 8 | 5.93 | a | – | 2.1967 | 1.8641 | 2.7256 |
|  |  |  |  | s | – | 0.0673 | 0.0467 | 0.1062 |
|  |  |  |  | d | – | 0.0302 | 0.0186 | 0.0431 |
|  |  |  |  | β_T | 1000/K | 0.8546 | 0.4981 | 1.2469 |
|  |  |  |  | β_I | 1/C-rate | -0.1743 | -0.2914 | -0.1043 |
|  |  |  |  | β_V | – | 0.1561 | 0.0571 | 0.2635 |
|  |  |  |  | β_D | – | 0.0051 | -0.0899 | 0.0684 |
|  |  |  |  | β_TI | – | -0.3715 | -0.9165 | 0.0028 |
| Two-pathway form (secondary) | ln(R/R0) = f(x)·(1 + κ_B·r_B)/(1 + r_B)·exp(γ_V·h100), r_B = w_B·I_ch·exp[E_B/R_g(1/T − 1/T_ref)] | 7 | 6.00 | a | – | 2.4690 | 2.0732 | 3.3066 |
|  |  |  |  | s | – | 0.0674 | 0.0485 | 0.1022 |
|  |  |  |  | d | – | 0.0373 | 0.0265 | 0.0494 |
|  |  |  |  | w_B | 1/C-rate | 1.6455 | 0.5973 | 4.4575 |
|  |  |  |  | E_B | kJ/mol | 46.3739 | 31.3695 | 85.5638 |
|  |  |  |  | κ_B | – | 0.5760 | 0.4520 | 0.6895 |
|  |  |  |  | γ_V | – | 0.1595 | 0.0793 | 0.2500 |
| Single curve (baseline) | ln(R/R0) = f(x) | 3 | 7.76 | a | – | 2.0691 |  |  |
|  |  |  |  | s | – | 0.0573 |  |  |
|  |  |  |  | d | – | 0.0338 |  |  |
| Power law (baseline) | R/R0 − 1 = a_P·x^b_P | 2 | 8.30 | a_P | – | 4.6144 |  |  |
|  |  |  |  | b_P | – | 1.7000 |  |  |

: Table 3. Resistance model forms fitted on calendar and cycling cells only and frozen before the WLTC test. f(x) = a[x − s(1 − e^(−x/s))] − d(1 − e^(−x/0.01)); u = 1000(1/298.15 − 1/T); I_ch charge C-rate (0 for calendar); h100 = 1 if the upper SOC limit is 100%; d0 = 1 if cycled to 0% SOC. 95% CI: resampling of training conditions (500 draws). Single-curve and power-law baselines: no CI available. b_P = 1.700 as frozen (to be checked: whether a bound was active is not stated).
