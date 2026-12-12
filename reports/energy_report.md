# India Electricity Demand & Grid Reliability Analysis (2015–17 vs. 2023–24)

**Data Source:** Central Electricity Authority (CEA), Ministry of Power, Government of India — Monthly Power Supply Position Reports  
**Panel Scope:** 26 monthly reports (`15` months in 2015–17; `11` months in 2023–24) × `42` entities (`36` States/UTs, `5` Regional Grids, `1` All-India aggregate) = **1,092 verified records** (`0` missing values).

---

## 1. Executive Summary

Between 2015–17 and 2023–24, India's power grid absorbed a massive, nationwide surge in electricity demand while simultaneously achieving a statistically significant reduction in energy shortages:

- **Universal Load Expansion (+42.94% Nationally):** Across the **10 matched calendar months** (`Jan, Mar, May–Dec`), All-India average monthly electricity requirement jumped from **95,226.0 MU** to **1,36,117.3 MU** (paired $t = 17.21$, $p = 3.40 \times 10^{-8}$). Every single one of India's **36 States/UTs** recorded positive growth (Wilcoxon $W = 0.0$, $p = 2.91 \times 10^{-11}$, Cohen's $d_z = 0.81$).
- **Sharp Deficit Reduction:** All-India weighted energy deficit fell by three-quarters from **1.12%** (2015–17) to **0.27%** (2023–24); on matched months, mean monthly deficit dropped from **0.990%** to **0.261%** (Wilcoxon $p = 0.0039$). Across states, **22 of 36** reduced their deficit percentage (Wilcoxon $p = 0.0115$).
- **Shifting Regional Leadership:** The **Western Region** (+49.80%, **31.75%** national share) overtook the **Northern Region** (+37.16%, **29.86%** share) as India's largest electricity grid while holding its deficit steady at **0.08%**. The **Eastern Region** emerged as the fastest-growing grid (**+50.92%**), and the only regional grid where deficit rose (**0.64% → 0.71%**).
- **Targeted Grid-Stress Hotspots:** Despite national reliability gains, regional deficit disparity remains statistically significant (Kruskal-Wallis $H = 9.80$, $p = 0.044$). Five high-growth jurisdictions—**Jharkhand (+86.6%, 3.90% deficit), Andaman & Nicobar (+58.6%, 3.36%), Bihar (+63.1%, 1.58%), Assam (+37.7%, 0.84%), and Rajasthan (+55.3%, 0.67%)**—fall into the Priority Grid-Stress quadrant.

---

## 2. Data Engineering & Quality Audit

Raw CEA monthly reports exhibit significant structural heterogeneity across years. Automated ingestion (`src/build_dataset.py`) resolves every anomaly reproducibly:

1. **Multi-Format Extraction:** Parses 15 wide-header CSVs (`2016/`), 9 long-format CSVs (`2023/`), and 2 legacy `.xls` workbooks (`2023/5.xls` via the `Energy_ITformat` sheet; `2023/13.xls`).
2. **Bilingual & Footnote Normalization:** Strips Devanagari prefixes (e.g., `चंडीगढ़/ Chandigarh`), footnotes (`*`, `#`), trailing whitespace, and source typos (`Chattisgarh` → `Chhattisgarh`).
3. **Administrative Boundary Harmonization:** Aggregates `Daman & Diu` + `Dadar Nagar Haveli` (2015–17) into `Dadra & Nagar Haveli and Daman & Diu` (merged Jan 2020) and aligns `Jammu & Kashmir` with `UTs of J&K and Ladakh`.
4. **Strict Separation of Aggregates:** Tags `National` (`1`), `Region` (`5`), and `State/UT` (`36`) rows cleanly to prevent regional double-counting (which otherwise inflates mean state demand by ~75%).
5. **Reconciliation Audit:** Verified `All India` equals the sum of the 5 Regional Grids within `≤ 1.00 MU` across all 26 months (rounding only), with zero negative deficits and zero missing values.
6. **Seasonally Unbiased Pairing:** Because 2015–17 includes repeated calendar months (`Mar, Sep, Nov, Dec`) and misses `Apr`, while 2023–24 misses `Feb`, period comparisons equal-weight each of the **10 matched calendar months** before testing.

---

## 3. National Demand & Deficit Trajectory

![All-India Monthly Trend](figures/01_national_trend.png)

- Peak monthly national requirement in the dataset occurred in **August 2023** at **1,52,176.0 MU** (`152.2 BU`), driven by an unusually dry monsoon spell and simultaneous agricultural/cooling loads, temporarily lifting national deficit to **0.56%**.
- In contrast, early 2015–17 regularly experienced deficits between **1.5% and 3.2%** (`Sep 2015` peaked at **3.20%**).

---

## 4. Statistical Hypothesis Testing Summary

Because Shapiro-Wilk normality tests strongly reject normality on state-level differences ($p = 1.87 \times 10^{-5}$ for demand; $p = 1.04 \times 10^{-9}$ for deficit %), **Wilcoxon signed-rank** and **Kruskal-Wallis** tests serve as primary inference alongside parametric benchmarks:

| Hypothesis Test | 2015–17 (Matched) | 2023–24 (Matched) | Statistic | $p$-value | Decision ($\alpha = 0.05$) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **All-India Demand Growth** ($n=10$ mos.) | 95,226.0 MU | 1,36,117.3 MU (+42.94%) | Paired $t = 17.213$ | $3.40 \times 10^{-8}$ | Reject $H_0$ |
| **All-India Deficit % Reduction** ($n=10$ mos.) | 0.990% | 0.261% | Paired $t = -4.158$ (Wilcoxon) | $0.0039$ | Reject $H_0$ |
| **State Demand Growth** ($n=36$ states) | Med 1,491.3 MU | Med 1,945.2 MU (36/36 grew) | Wilcoxon $W = 0.0$ ($d_z = 0.81$) | $2.91 \times 10^{-11}$ | Reject $H_0$ |
| **State Deficit % Reduction** ($n=36$ states) | Med 0.422% | Med 0.126% (22 improved) | Wilcoxon $W = 139.0$ | $0.0115$ | Reject $H_0$ |
| **Regional Disparity in Deficit %** (5 grids) | $H = 14.759$ ($p = 0.0052$) | $H = 9.796$ | Kruskal-Wallis | $0.0440$ | Reject $H_0$ |
| **Seasonal Demand Variation** (4 seasons) | $F = 10.825$ ($p = 0.0013$) | $F = 3.149$ ($p = 0.0957$) | One-Way ANOVA | $0.0013 / 0.0957$ | Sig. in 2015–17; Monsoon peak in 2023 |
| **Growth % vs. 2023–24 Deficit %** ($n=36$) | — | — | Spearman $\rho = 0.301$ | $0.0747$ | Not significant (growth $\neq$ inevitable deficit) |

*Key methodological takeaway:* A naive paired $t$-test on state deficit % yields $p = 0.0806$ due to extreme outliers (`Meghalaya +5.18 pp`, `Andaman & Nicobar -21.64 pp`, `J&K -16.22 pp`), whereas the appropriate non-parametric Wilcoxon test confirms a statistically significant systemic improvement ($p = 0.0115$).

---

## 5. Regional Grid Evolution & Seasonal Patterns

![Regional Grid Comparison](figures/02_regional_comparison.png)

| Regional Grid | 2015–17 Avg (MU) | Share '15–17 | 2023–24 Avg (MU) | Share '23–24 | Growth (%) | Deficit '15–17 → '23–24 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Western Region** | 28,853.5 | 30.30% | 43,221.6 | 31.75% | +49.80% | 0.08% → 0.08% |
| **Northern Region** | 29,637.0 | 31.12% | 40,650.5 | 29.86% | +37.16% | 2.34% → 0.41% |
| **Southern Region** | 24,725.0 | 25.96% | 34,331.3 | 25.22% | +38.85% | 0.45% → 0.07% |
| **Eastern Region** | 10,742.1 | 11.28% | 16,212.2 | 11.91% | +50.92% | 0.64% → 0.71% |
| **North-Eastern Region** | 1,268.5 | 1.33% | 1,701.7 | 1.25% | +34.16% | 2.98% → 1.41% |

![Top 12 States Seasonal Heatmap](figures/03_state_seasonal_heatmap.png)

- **Divergent Seasonal Peaks:** Northern states (`Uttar Pradesh`, `Punjab`, `Haryana`, `Rajasthan`) surge sharply during **June–August** (paddy irrigation + summer/monsoon heat), whereas industrial western states (`Maharashtra`, `Gujarat`) maintain high baseload year-round (`16–18 BU/month` in Maharashtra).

---

## 6. State-Level Grid-Stress Quadrants & Biggest Movers

Segmenting all 36 states/UTs by **Median Demand Growth (`37.15%`)** and a **Grid-Stress Cutoff (`0.50%` deficit)** separates resilient expansion from infrastructure bottlenecks:

![Grid-Stress Quadrants](figures/04_grid_stress_quadrants.png)

| Quadrant | Count | Representative States (Growth %, 2023–24 Deficit %) |
| :--- | :---: | :--- |
| **High Growth + Grid Stress (Priority)** | 5 | Jharkhand (+86.6%, 3.90%), Andaman & Nicobar (+58.6%, 3.36%), Bihar (+63.1%, 1.58%), Assam (+37.7%, 0.84%), Rajasthan (+55.3%, 0.67%) |
| **High Growth + Resilient Grid** | 13 | Telangana (+64.5%, 0.01%), Chhattisgarh (+63.4%, 0.16%), Madhya Pradesh (+57.1%, 0.12%), Maharashtra (+47.0%, 0.10%), Uttar Pradesh (+41.8%, 0.31%), Gujarat (+41.8%, 0.02%) |
| **Moderate Growth + Chronic Deficit** | 6 | Meghalaya (+24.9%, 6.92%), J&K incl. Ladakh (+15.9%, 1.38%), Manipur (+27.7%, 1.24%), Uttarakhand (+19.4%, 0.78%), Nagaland (+23.5%, 0.64%), Haryana (+30.9%, 0.54%) |
| **Stable & Balanced** | 12 | Tamil Nadu (+20.8%, 0.01%), Punjab (+31.5%, 0.03%), Delhi (+15.5%, 0.01%), Kerala (+27.4%, 0.02%), Goa (+4.0%, 0.00%) |

![Deficit Movers](figures/05_deficit_movers.png)

- **Standout Turnarounds:** `Andaman & Nicobar` (-21.64 pp), `Jammu & Kashmir incl. Ladakh` (-16.22 pp: 17.60% → 1.38%), and `Uttar Pradesh` (-4.00 pp: 4.30% → 0.31% while adding +3,755 MU/month of load).
- **Worsening Stress Points:** `Meghalaya` (+5.18 pp: 1.74% → 6.92%, exposed to dry-spell hydro shortfalls) and `Jharkhand` (+2.51 pp: 1.39% → 3.90% alongside India's highest demand growth at +86.6%).

---

## 7. Grid-Planning Recommendations & Limitations

1. **Prioritize Eastern Grid Distribution & Peaking Capacity:** With +50.92% load growth and rising deficits in `Jharkhand` and `Bihar`, sub-transmission strengthening and DISCOM procurement planning in the Eastern Region deliver the highest reliability payoff.
2. **Diversify North-Eastern Supply Beyond Run-of-River Hydro:** Persistent deficits in `Meghalaya` (6.92%) and `Manipur` (1.24%) warrant stronger inter-regional transmission corridors and storage-backed peaking arrangements.
3. **Plan for Monsoon-Peak Heat Events:** August 2023 demonstrated that dry monsoon breaks now rival or exceed pre-monsoon summer peaks across Northern India; flexible peaking capacity (pumped hydro / BESS) should be sized for July–August ramps.
4. **Dataset Limitations:** The CEA files cover energy totals (`MU`) rather than hourly peak demand (`MW`) or fuel-mix generation, and capture two snapshot windows (`15` months in 2015–17; `11` months in 2023–24) rather than a continuous 10-year monthly series.