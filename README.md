# India National Energy Consumption & Grid Reliability Analysis

An end-to-end data engineering, statistical analysis, and interactive web dashboard project evaluating India's electricity requirement, availability, and grid reliability across **36 States/UTs and 5 Regional Grids** using official **Central Electricity Authority (CEA)** monthly Power Supply Position reports (`2015–17` vs. `2023–24`).

> **Live Interactive Dashboard:** `https://<your-github-username>.github.io/india-energy-analysis/` *(update after enabling GitHub Pages)*

## Headline Findings (10 Matched Calendar Months)
- **+42.94% National Load Surge:** All-India average monthly demand rose from **95.2 BU** (2015–17) to **136.1 BU** (2023–24), with **36/36 States & UTs** expanding ($p = 2.91 \times 10^{-11}$).
- **75% Drop in Energy Deficit:** Weighted national deficit fell from **1.12% → 0.27%** (Wilcoxon $p = 0.0039$), led by turnarounds in Uttar Pradesh (**4.30% → 0.31%**) and J&K (**17.60% → 1.38%**).
- **Regional Shift:** Western Region (**31.75%** share) overtook Northern Region (**29.86%**), while Eastern Region grew fastest (**+50.92%**) and recorded rising deficits in Jharkhand (**3.90%**) and Bihar (**1.58%**).

## Repository Architecture
```text
india-energy-analysis/
├── data/
│   ├── raw/                     # 26 unmodified CEA monthly CSV & XLS reports
│   └── processed/               # Cleaned 1,092-row master CSV & summary tables
├── src/
│   ├── build_dataset.py         # Automated ETL: bilingual/XLS parsing, UT harmonization & JSON export
│   └── stats_analysis.py        # Paired t-test, Wilcoxon, Shapiro-Wilk, ANOVA, Kruskal-Wallis & Quadrants
├── notebooks/
│   └── energy_analysis.py       # Publication analysis & chart generator (VS Code / Jupyter cell format)
├── reports/
│   ├── energy_report.md         # Full technical report with embedded figures
│   └── figures/                 # 5 high-resolution Matplotlib/Seaborn figures
└── docs/                        # Static Plotly.js web dashboard hosted on GitHub Pages
    ├── data/
    │   ├── dashboard_data.json
    │   └── stats_summary.json
    ├── index.html
    ├── style.css
    └── app.js