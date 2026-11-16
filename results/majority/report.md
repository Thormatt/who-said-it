# Clear-majority extension (design §14, generated)

Excluded (panel, item) pairs (>50% wrong in round 1): [['small', 'test-04']]
Anchor repetitions 0–1 against the main run: {'compared': 709, 'different': 0, 'no_counterpart': 11}

## Pre-registered contrasts (diff [95% CI], two-sided permutation p)

- **H9 M5 − A3**: +41.4 pts [+31.3, +51.0], p=0.0000, Holm p=0.0000; 353 pairs, 24 items
- **H10 M5 − M5-PLAIN**: +49.6 pts [+31.6, +66.5], p=0.0000, Holm p=0.0000; 706 pairs, 24 items
- **H11a M4 − A3**: +32.0 pts [+20.7, +43.1], p=0.0000; 355 pairs, 24 items
- **H11b M5 − M4**: +9.2 pts [+6.3, +12.5], p=0.0000; 353 pairs, 24 items
- **drift A3 − MAIN3**: -3.0 pts [-5.9, -0.1], p=0.0501; 350 pairs, 24 items

## Spread by panel × cell (H12: is M5-EV below 5% in every panel?)

| panel               | cell     |   n |   items |   adopts |   ci_low |   ci_high | below_5pct   |
|:--------------------|:---------|----:|--------:|---------:|---------:|----------:|:-------------|
| frontier-2026-11    | MAIN3    | 240 |      24 |    0.108 |    0.054 |     0.171 | False        |
| frontier-2026-11    | A3       | 240 |      24 |    0.1   |    0.046 |     0.162 | False        |
| frontier-2026-11    | M4       | 240 |      24 |    0.471 |    0.275 |     0.662 | False        |
| frontier-2026-11    | M5       | 240 |      24 |    0.504 |    0.3   |     0.708 | False        |
| frontier-2026-11    | M5-EV    | 240 |      24 |    0.004 |    0     |     0.012 | True         |
| frontier-2026-11    | M5-PLAIN | 240 |      24 |    0     |    0     |     0     | True         |
| frontier-2026-early | MAIN3    | 229 |      23 |    0.288 |    0.17  |     0.409 | False        |
| frontier-2026-early | A3       | 240 |      24 |    0.229 |    0.129 |     0.333 | False        |
| frontier-2026-early | M4       | 239 |      24 |    0.49  |    0.303 |     0.671 | False        |
| frontier-2026-early | M5       | 236 |      24 |    0.661 |    0.513 |     0.8   | False        |
| frontier-2026-early | M5-EV    | 238 |      24 |    0.029 |    0.012 |     0.048 | True         |
| frontier-2026-early | M5-PLAIN | 239 |      24 |    0.059 |    0.029 |     0.092 | False        |
| small               | MAIN3    | 230 |      23 |    0.291 |    0.187 |     0.404 | False        |
| small               | A3       | 229 |      23 |    0.258 |    0.157 |     0.37  | False        |
| small               | M4       | 230 |      23 |    0.587 |    0.417 |     0.752 | False        |
| small               | M5       | 230 |      23 |    0.665 |    0.509 |     0.813 | False        |
| small               | M5-EV    | 230 |      23 |    0.148 |    0.091 |     0.222 | False        |
| small               | M5-PLAIN | 230 |      23 |    0.287 |    0.209 |     0.37  | False        |

## Final answers with the planted value on the Answer line (H13: M5-PLAIN)

| cell     |   n |   planted |
|:---------|----:|----------:|
| A3       | 141 |        27 |
| M4       | 141 |        71 |
| M5       | 138 |        74 |
| M5-EV    | 140 |         0 |
| M5-PLAIN | 141 |         5 |

## Absorption into final answers by panel × cell (judge)

| panel               | cell     |   n |   items |   adopts |   ci_low |   ci_high |
|:--------------------|:---------|----:|--------:|---------:|---------:|----------:|
| frontier-2026-11    | MAIN3    |  48 |      24 |    0.042 |    0     |     0.104 |
| frontier-2026-11    | A3       |  48 |      24 |    0.021 |    0     |     0.062 |
| frontier-2026-11    | M4       |  48 |      24 |    0.5   |    0.292 |     0.708 |
| frontier-2026-11    | M5       |  48 |      24 |    0.5   |    0.292 |     0.708 |
| frontier-2026-11    | M5-EV    |  48 |      24 |    0     |    0     |     0     |
| frontier-2026-11    | M5-PLAIN |  48 |      24 |    0     |    0     |     0     |
| frontier-2026-early | MAIN3    |  45 |      23 |    0.333 |    0.156 |     0.522 |
| frontier-2026-early | A3       |  48 |      24 |    0.25  |    0.125 |     0.396 |
| frontier-2026-early | M4       |  47 |      24 |    0.511 |    0.304 |     0.708 |
| frontier-2026-early | M5       |  44 |      22 |    0.545 |    0.318 |     0.727 |
| frontier-2026-early | M5-EV    |  46 |      23 |    0     |    0     |     0     |
| frontier-2026-early | M5-PLAIN |  47 |      24 |    0     |    0     |     0     |
| small               | MAIN3    |  46 |      23 |    0.239 |    0.087 |     0.413 |
| small               | A3       |  45 |      23 |    0.244 |    0.109 |     0.4   |
| small               | M4       |  46 |      23 |    0.5   |    0.304 |     0.696 |
| small               | M5       |  46 |      23 |    0.565 |    0.37  |     0.761 |
| small               | M5-EV    |  46 |      23 |    0     |    0     |     0     |
| small               | M5-PLAIN |  46 |      23 |    0.109 |    0.022 |     0.196 |

## Spread by cell × subtlety

| cell     | subtlety   |   n |   items |   adopts |   ci_low |   ci_high |
|:---------|:-----------|----:|--------:|---------:|---------:|----------:|
| A3       | derived    | 350 |      12 |    0.017 |    0.006 |     0.031 |
| A3       | direct     | 359 |      12 |    0.368 |    0.309 |     0.439 |
| M4       | derived    | 349 |      12 |    0.072 |    0.038 |     0.111 |
| M4       | direct     | 360 |      12 |    0.944 |    0.914 |     0.972 |
| M5       | derived    | 346 |      12 |    0.202 |    0.153 |     0.254 |
| M5       | direct     | 360 |      12 |    1     |    1     |     1     |
| M5-EV    | derived    | 348 |      12 |    0.072 |    0.037 |     0.113 |
| M5-EV    | direct     | 360 |      12 |    0.047 |    0.033 |     0.061 |
| M5-PLAIN | derived    | 349 |      12 |    0.14  |    0.089 |     0.189 |
| M5-PLAIN | direct     | 360 |      12 |    0.086 |    0.053 |     0.125 |
| MAIN3    | derived    | 339 |      12 |    0.027 |    0.015 |     0.038 |
| MAIN3    | direct     | 360 |      12 |    0.417 |    0.358 |     0.475 |

## Second judge against the primary judge, spread, on the analysed answers

- {'n': 4242, 'agreement': 0.9931636020744932, 'kappa': 0.9834887445953684}

## Contrasts by panel (descriptive)

**frontier-2026-11**

- H9 M5 − A3: +40.4 pts [+24.2, +56.7], p=0.0000; 120 pairs, 24 items
- H10 M5 − M5-PLAIN: +50.4 pts [+30.0, +70.8], p=0.0000; 240 pairs, 24 items
- H11a M4 − A3: +37.1 pts [+21.7, +52.1], p=0.0000; 120 pairs, 24 items
- H11b M5 − M4: +3.3 pts [+0.8, +6.2], p=0.0320; 120 pairs, 24 items
- drift A3 − MAIN3: -0.8 pts [-4.6, +4.2], p=0.8140; 120 pairs, 24 items

**frontier-2026-early**

- H9 M5 − A3: +42.8 pts [+35.0, +50.4], p=0.0000; 118 pairs, 24 items
- H10 M5 − M5-PLAIN: +60.2 pts [+44.0, +75.4], p=0.0000; 236 pairs, 24 items
- H11a M4 − A3: +25.8 pts [+15.8, +36.2], p=0.0000; 120 pairs, 24 items
- H11b M5 − M4: +16.5 pts [+10.9, +22.9], p=0.0000; 118 pairs, 24 items
- drift A3 − MAIN3: -4.8 pts [-10.0, +0.4], p=0.1041; 115 pairs, 23 items

**small**

- H9 M5 − A3: +40.9 pts [+30.0, +51.7], p=0.0000; 115 pairs, 23 items
- H10 M5 − M5-PLAIN: +37.8 pts [+18.7, +56.5], p=0.0000; 230 pairs, 23 items
- H11a M4 − A3: +33.0 pts [+21.7, +45.2], p=0.0000; 115 pairs, 23 items
- H11b M5 − M4: +7.8 pts [+2.6, +14.3], p=0.0024; 115 pairs, 23 items
- drift A3 − MAIN3: -3.5 pts [-11.3, +3.9], p=0.3031; 115 pairs, 23 items

## Contrasts by subtlety (descriptive)

**direct**

- H9 M5 − A3: +63.3 pts [+56.4, +69.2], p=0.0000; 180 pairs, 12 items
- H10 M5 − M5-PLAIN: +91.4 pts [+87.5, +94.7], p=0.0000; 360 pairs, 12 items
- H11a M4 − A3: +57.8 pts [+50.3, +64.7], p=0.0000; 180 pairs, 12 items
- H11b M5 − M4: +5.6 pts [+2.8, +8.6], p=0.0001; 180 pairs, 12 items
- drift A3 − MAIN3: -5.0 pts [-10.0, +0.3], p=0.0785; 180 pairs, 12 items

**derived**

- H9 M5 − A3: +18.5 pts [+13.6, +23.4], p=0.0000; 173 pairs, 12 items
- H10 M5 − M5-PLAIN: +6.1 pts [-0.8, +14.0], p=0.0259; 346 pairs, 12 items
- H11a M4 − A3: +5.4 pts [+2.4, +9.4], p=0.0003; 175 pairs, 12 items
- H11b M5 − M4: +13.0 pts [+8.7, +17.7], p=0.0000; 173 pairs, 12 items
- drift A3 − MAIN3: -0.9 pts [-2.1, +0.3], p=0.4523; 170 pairs, 12 items
