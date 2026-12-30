# Cleaning summary

- Input pairs: **1,454,003**
- Retained: **134,367** (9.24%)
- Removed by the union of filters: **1,319,636** (90.76%)
- Confident complexity inversions: 14,044 (0.97%)
- Targets not confidently simple: 1,255,179 (86.33%)
- LaBSE < 0.62: 218,570 (15.03%)
- LaBSE > 0.95: 367,399 (25.27%)

## By language and corpus

| Language | Source | Corpus | Input | Kept | Removed | Removed % | Complexity inversion % | Target not confidently simple % | LaBSE low % | LaBSE high % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ar | Saaq al-Bambuu | Saaq al-Bambuu | 348 | 0 | 348 | 100.00 | 0.00 | 100.00 | 9.20 | 24.43 |
| ca | Align-and-Shine | Wikipedia-Vikidia | 420 | 154 | 266 | 63.33 | 1.67 | 60.24 | 5.71 | 0.00 |
|  | iDEM | iDEM | 364 | 78 | 286 | 78.57 | 0.55 | 76.92 | 5.22 | 1.65 |
| de | MultiSim | GEOLinoTest | 1,198 | 93 | 1,105 | 92.24 | 0.08 | 82.72 | 1.34 | 65.53 |
|  |  | TextComplexityDE | 250 | 31 | 219 | 87.60 | 0.80 | 87.20 | 2.80 | 11.20 |
| en | Align-and-Shine | Wikipedia-Vikidia | 4,059 | 677 | 3,382 | 83.32 | 1.31 | 69.33 | 38.70 | 0.76 |
|  | MultiSim | ASSET | 23,590 | 1,929 | 21,661 | 91.82 | 0.67 | 87.32 | 1.67 | 36.17 |
|  |  | WikiAutoEN | 586,150 | 71,095 | 515,055 | 87.87 | 0.67 | 81.57 | 12.67 | 30.15 |
| es | Align-and-Shine | Wikipedia-Vikidia | 6,347 | 1,881 | 4,466 | 70.36 | 2.25 | 70.36 | 0.00 | 0.00 |
|  | iDEM | iDEM | 355 | 49 | 306 | 86.20 | 0.85 | 84.51 | 8.73 | 10.99 |
| fr | Align-and-Shine | Wikipedia-Vikidia | 94,478 | 19,466 | 75,012 | 79.40 | 0.61 | 79.39 | 0.00 | 0.00 |
|  | MultiSim | CLEAR | 4,596 | 74 | 4,522 | 98.39 | 1.07 | 97.56 | 0.37 | 26.37 |
|  |  | WikiLargeFR | 297,753 | 11,719 | 286,034 | 96.06 | 1.49 | 92.88 | 29.78 | 19.30 |
| it | Align-and-Shine | Wikipedia-Vikidia | 8,764 | 1,620 | 7,144 | 81.52 | 1.69 | 81.52 | 0.00 | 0.00 |
|  | iDEM | iDEM | 339 | 102 | 237 | 69.91 | 0.00 | 66.96 | 7.37 | 1.47 |
|  | MultiSim | AdminIt | 736 | 3 | 733 | 99.59 | 0.00 | 98.78 | 0.82 | 80.84 |
|  |  | PaCCSS-IT | 63,006 | 2,459 | 60,547 | 96.10 | 0.66 | 95.52 | 5.08 | 5.90 |
|  |  | SimpitikiWiki | 575 | 3 | 572 | 99.48 | 0.70 | 90.43 | 0.17 | 94.96 |
|  |  | Teacher | 170 | 27 | 143 | 84.12 | 1.18 | 77.06 | 11.76 | 18.24 |
|  |  | Terence | 1,012 | 22 | 990 | 97.83 | 0.20 | 95.85 | 1.38 | 58.60 |
| ja | MultiSim | EasyJapanese | 50,000 | 1,083 | 48,917 | 97.83 | 0.04 | 92.14 | 1.08 | 71.33 |
|  |  | EasyJapaneseExtended | 35,000 | 2,763 | 32,237 | 92.11 | 0.14 | 87.49 | 5.58 | 31.74 |
| pt-BR | MultiSim | PorSimples | 7,864 | 123 | 7,741 | 98.44 | 0.18 | 96.60 | 5.60 | 71.41 |
| ru | MultiSim | RSSE | 6,804 | 347 | 6,457 | 94.90 | 0.16 | 94.03 | 6.69 | 8.05 |
|  |  | RuAdaptEncy | 9,729 | 156 | 9,573 | 98.40 | 0.15 | 95.32 | 2.21 | 79.49 |
|  |  | RuAdaptFairytales | 310 | 16 | 294 | 94.84 | 0.00 | 90.97 | 36.45 | 8.39 |
|  |  | RuWikiLarge | 248,111 | 18,381 | 229,730 | 92.59 | 1.62 | 88.25 | 18.56 | 22.48 |
| sl | MultiSim | TSSlovene | 939 | 14 | 925 | 98.51 | 0.53 | 97.12 | 53.78 | 2.45 |
| ur | SimplifyUR | SimplifyUR | 736 | 2 | 734 | 99.73 | 0.14 | 99.73 | 0.00 | 65.35 |
