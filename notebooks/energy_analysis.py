# %% [markdown]
# # National Energy Consumption & Grid Reliability Analysis (India: 2015–17 vs. 2023–24)
# **Data Source:** Central Electricity Authority (CEA), Ministry of Power — Monthly Power Supply Position Reports
# (26 raw monthly reports across 36 States/UTs, 5 Regional Grids, and 1 All-India aggregate).

# %% Cell 1: Imports & Data Loading
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Works cleanly whether run from notebooks/ or repo root, and in Jupyter or plain Python
ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else (
    Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
)
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from stats_analysis import load_master, run_all_tests

if "display" not in globals():
    display = lambda x: print(x.to_string() if hasattr(x, "to_string") else x)

sns.set_theme(style="whitegrid", context="notebook")
FIG_DIR = ROOT / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

master = load_master()
results, state_panel, reg_panel = run_all_tests(master)
print(
    f"Loaded master dataset: {master.shape[0]} rows | "
    f"{master['Date'].nunique()} months | {master['Entity'].nunique()} entities"
)

# %% Cell 2: National Chronological Trend (Figure 01)
nat = master[master["Entity_Type"] == "National"].sort_values("Date").copy()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5), sharex=False)

for period, color, marker in [("2015-17", "#1f77b4", "o"), ("2023-24", "#d62728", "s")]:
    sub = nat[nat["Period"] == period]
    ax1.plot(
        sub["Year_Month"], sub["Requirement_MU"] / 1000.0,
        marker=marker, lw=2.2, color=color, label=f"{period} Requirement",
    )
    ax1.plot(
        sub["Year_Month"], sub["Availability_MU"] / 1000.0,
        linestyle="--", lw=1.4, color=color, alpha=0.65, label=f"{period} Availability",
    )

ax1.set_title("All-India Monthly Electricity Requirement & Availability (Billion Units / TWh)", fontsize=13, fontweight="bold")
ax1.set_ylabel("Energy (BU / TWh)")
ax1.tick_params(axis="x", rotation=45)
ax1.legend(ncol=2, frameon=True)

bar_colors = ["#1f77b4" if p == "2015-17" else "#d62728" for p in nat["Period"]]
ax2.bar(nat["Year_Month"], nat["Deficit_Pct"], color=bar_colors, alpha=0.85)
ax2.axhline(
    results["national_paired_months"]["def_15_mean_pct"], color="#1f77b4", ls="--", lw=1.3,
    label=f"2015-17 Matched Mean ({results['national_paired_months']['def_15_mean_pct']:.2f}%)",
)
ax2.axhline(
    results["national_paired_months"]["def_23_mean_pct"], color="#d62728", ls="--", lw=1.3,
    label=f"2023-24 Matched Mean ({results['national_paired_months']['def_23_mean_pct']:.2f}%)",
)
ax2.set_title("All-India Monthly Energy Deficit (%)", fontsize=13, fontweight="bold")
ax2.set_ylabel("Energy Deficit (%)")
ax2.set_xlabel("Year-Month (Chronological)")
ax2.tick_params(axis="x", rotation=45)
ax2.legend(frameon=True)

plt.tight_layout()
plt.savefig(FIG_DIR / "01_national_trend.png", dpi=150, bbox_inches="tight")
plt.show()

# %% Cell 3: Hypothesis Testing Summary Table (10 Matched Calendar Months)
d = results["state_paired_demand"]
dfp = results["state_paired_deficit_pct"]
nat_r = results["national_paired_months"]
reg_t = results["regional_tests"]
sea_t = results["seasonal_tests"]

summary_tbl = pd.DataFrame([
    {
        "Hypothesis Test": "All-India Demand Growth (10 matched months)",
        "2015-17": f"{nat_r['req_15_mean_mu']:,.1f} MU",
        "2023-24": f"{nat_r['req_23_mean_mu']:,.1f} MU (+{nat_r['req_growth_pct']}%)",
        "Primary Test": f"Paired t = {nat_r['req_ttest_t']}",
        "p-value": f"{nat_r['req_ttest_p']:.2e}",
        "Conclusion (alpha=0.05)": "Reject H0 (Significant surge)",
    },
    {
        "Hypothesis Test": "All-India Deficit % Drop (10 matched months)",
        "2015-17": f"{nat_r['def_15_mean_pct']:.3f}%",
        "2023-24": f"{nat_r['def_23_mean_pct']:.3f}%",
        "Primary Test": f"Paired t = {nat_r['def_ttest_t']} | Wilcoxon",
        "p-value": f"{nat_r['def_wilcoxon_p']:.4f}",
        "Conclusion (alpha=0.05)": "Reject H0 (Significant drop)",
    },
    {
        "Hypothesis Test": "State-Level Demand Growth (n=36 states/UTs)",
        "2015-17": f"Med {d['median_15_mu']:,.1f} MU",
        "2023-24": f"Med {d['median_23_mu']:,.1f} MU (36/36 grew)",
        "Primary Test": f"Wilcoxon W = {d['wilcoxon_W']} (dz={d['cohens_dz']})",
        "p-value": f"{d['wilcoxon_p']:.2e}",
        "Conclusion (alpha=0.05)": "Reject H0 (Universal growth)",
    },
    {
        "Hypothesis Test": "State-Level Deficit % Change (n=36 states/UTs)",
        "2015-17": f"Med {dfp['median_15_pct']:.3f}%",
        "2023-24": f"Med {dfp['median_23_pct']:.3f}% (22 improved)",
        "Primary Test": f"Wilcoxon W = {dfp['wilcoxon_W']} (non-normal)",
        "p-value": f"{dfp['wilcoxon_p']:.4f}",
        "Conclusion (alpha=0.05)": "Reject H0 (Significant drop)",
    },
    {
        "Hypothesis Test": "Regional Disparity in State Deficits (2023-24)",
        "2015-17": f"Kruskal H = {reg_t['Def_15_Pct']['kruskal_H']} (p={reg_t['Def_15_Pct']['kruskal_p']})",
        "2023-24": f"Kruskal H = {reg_t['Def_23_Pct']['kruskal_H']}",
        "Primary Test": "Kruskal-Wallis (5 regions)",
        "p-value": f"{reg_t['Def_23_Pct']['kruskal_p']:.4f}",
        "Conclusion (alpha=0.05)": "Reject H0 (Persistent gap)",
    },
    {
        "Hypothesis Test": "Seasonal Demand Variation (2015-17 vs 2023-24)",
        "2015-17": f"F = {sea_t['2015-17']['anova_F']} (p={sea_t['2015-17']['anova_p']})",
        "2023-24": f"F = {sea_t['2023-24']['anova_F']} (p={sea_t['2023-24']['anova_p']})",
        "Primary Test": "One-Way ANOVA (4 seasons)",
        "p-value": f"{sea_t['2015-17']['anova_p']:.4f} / {sea_t['2023-24']['anova_p']:.4f}",
        "Conclusion (alpha=0.05)": "Sig. in 2015-17; Monsoon peak in 2023",
    },
])
display(summary_tbl)

# %% Cell 4: Regional Grid Comparison (Figure 02)
display(reg_panel.round(2))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

x = np.arange(len(reg_panel))
w = 0.36
ax1.bar(x - w / 2, reg_panel["Req_15_MU"] / 1000.0, width=w, color="#4c78a8", label="2015-17 (Matched)")
ax1.bar(x + w / 2, reg_panel["Req_23_MU"] / 1000.0, width=w, color="#e45756", label="2023-24 (Matched)")
for i, row in reg_panel.iterrows():
    ax1.text(i + w / 2, row["Req_23_MU"] / 1000.0 + 0.8, f"+{row['Growth_Pct']:.1f}%", ha="center", fontsize=9, fontweight="bold")
ax1.set_xticks(x)
ax1.set_xticklabels([r.replace(" Region", "") for r in reg_panel["Region"]], rotation=15)
ax1.set_ylabel("Avg Monthly Requirement (BU / TWh)")
ax1.set_title("Regional Grid Load Growth (Matched 10 Months)", fontweight="bold")
ax1.legend()

ax2.bar(x - w / 2, reg_panel["Def_15_Pct"], width=w, color="#4c78a8", label="2015-17 Deficit %")
ax2.bar(x + w / 2, reg_panel["Def_23_Pct"], width=w, color="#e45756", label="2023-24 Deficit %")
ax2.set_xticks(x)
ax2.set_xticklabels([r.replace(" Region", "") for r in reg_panel["Region"]], rotation=15)
ax2.set_ylabel("Weighted Energy Deficit (%)")
ax2.set_title("Regional Grid Deficit Reduction (2015-17 vs 2023-24)", fontweight="bold")
ax2.legend()

plt.tight_layout()
plt.savefig(FIG_DIR / "02_regional_comparison.png", dpi=150, bbox_inches="tight")
plt.show()

# %% Cell 5: Top 12 States Monthly Demand Heatmap (Figure 03)
top12 = state_panel.sort_values("Req_23_MU", ascending=False).head(12)["Entity"].tolist()
st23_heat = (
    master[(master["Entity_Type"] == "State/UT") & (master["Period"] == "2023-24") & (master["Entity"].isin(top12))]
    .pivot(index="Entity", columns="Year_Month", values="Requirement_MU")
    .loc[top12]
)

plt.figure(figsize=(12, 6))
sns.heatmap(
    st23_heat / 1000.0, annot=True, fmt=".1f", cmap="YlOrRd",
    linewidths=0.4, cbar_kws={"label": "Requirement (BU / TWh)"},
)
plt.title("Top 12 Indian States: Monthly Electricity Demand Heatmap (2023-24, in BU)", fontsize=13, fontweight="bold")
plt.xlabel("Month (Chronological)")
plt.ylabel("")
plt.tight_layout()
plt.savefig(FIG_DIR / "03_state_seasonal_heatmap.png", dpi=150, bbox_inches="tight")
plt.show()

# %% Cell 6: State Grid-Stress Quadrant Analysis (Figure 04)
med_g = results["quadrant_thresholds"]["median_growth_pct"]
def_c = results["quadrant_thresholds"]["deficit_cutoff_pct"]

palette = {
    "High Growth + Grid Stress": "#d62728",
    "High Growth + Resilient": "#2ca02c",
    "Moderate Growth + Chronic Deficit": "#ff7f0e",
    "Stable & Balanced": "#1f77b4",
}

fig, ax = plt.subplots(figsize=(12.5, 7))
for quad, grp in state_panel.groupby("Quadrant"):
    ax.scatter(
        grp["Growth_Pct"],
        grp["Def_23_Pct"],
        s=np.clip(grp["Req_23_MU"] / 25.0, 50, 520),
        color=palette[quad],
        alpha=0.82,
        edgecolors="black",
        linewidth=0.7,
        label=f"{quad} ({len(grp)})",
    )

ax.axvline(med_g, color="gray", ls="--", lw=1.2)
ax.axhline(def_c, color="gray", ls="--", lw=1.2)
ax.text(med_g + 0.8, 6.95, f"Median Growth ({med_g:.1f}%)", color="#555555", fontsize=9)
ax.text(1.5, def_c + 0.12, f"Stress Cutoff ({def_c:.2f}%)", color="#555555", fontsize=9)

custom_offsets = {
    "Meghalaya": (8, -2),
    "Jharkhand": (-45, 10),
    "Andaman & Nicobar": (8, 4),
    "Bihar": (8, 4),
    "Assam": (8, 4),
    "Rajasthan": (10, 8),
    "Jammu & Kashmir (incl. Ladakh)": (8, 4),
    "Manipur": (8, 4),
    "Uttarakhand": (8, 4),
    "Nagaland": (8, 3),
    "Haryana": (10, 6),
    "Tamil Nadu": (-10, 14),
    "Uttar Pradesh": (-28, 16),
    "Gujarat": (-26, -18),
    "Maharashtra": (0, -20),
    "Madhya Pradesh": (-18, -19),
    "Telangana": (8, -10),
    "Chhattisgarh": (8, 8),
}

for _, row in state_panel[state_panel["Entity"].isin(custom_offsets)].iterrows():
    dx, dy = custom_offsets[row["Entity"]]
    short_name = row["Entity"].replace(" (incl. Ladakh)", "")
    ax.annotate(
        short_name,
        (row["Growth_Pct"], row["Def_23_Pct"]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8.5,
        arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6) if abs(dy) > 12 else None,
    )

ax.set_title("India State Grid-Stress Quadrants: Demand Growth vs. 2023-24 Deficit % (Bubble Size = Avg Demand)", fontsize=12.5, fontweight="bold")
ax.set_xlabel("Demand Growth: 2015-17 to 2023-24 (Matched 10 Months, %)")
ax.set_ylabel("2023-24 Energy Deficit (%)")
ax.set_ylim(-0.65, 7.5)
ax.set_xlim(0, 94)
ax.legend(title="Grid Classification", loc="upper right", frameon=True)
plt.tight_layout()
plt.savefig(FIG_DIR / "04_grid_stress_quadrants.png", dpi=150, bbox_inches="tight")
plt.show()

print("Priority Quadrant (High Growth + Grid Stress):")
display(
    state_panel[state_panel["Quadrant"] == "High Growth + Grid Stress"]
    .sort_values("Def_23_Pct", ascending=False)[
        ["Entity", "Region", "Req_15_MU", "Req_23_MU", "Growth_Pct", "Def_15_Pct", "Def_23_Pct"]
    ]
    .round(2)
)

# %% Cell 7: Biggest Turnarounds vs. Deepening Deficit Hotspots (Figure 05)
movers = pd.concat([
    state_panel.nsmallest(6, "Def_Change_pp"),
    state_panel.nlargest(5, "Def_Change_pp"),
]).sort_values("Def_Change_pp")

fig, ax = plt.subplots(figsize=(10, 5.5))
colors = ["#2ca02c" if v < 0 else "#d62728" for v in movers["Def_Change_pp"]]
ax.barh(movers["Entity"], movers["Def_Change_pp"], color=colors, alpha=0.88)
ax.axvline(0, color="black", lw=1)
for idx, (_, row) in enumerate(movers.iterrows()):
    offset = -0.3 if row["Def_Change_pp"] < 0 else 0.2
    ha = "right" if row["Def_Change_pp"] < 0 else "left"
    ax.text(row["Def_Change_pp"] + offset, idx, f"{row['Def_Change_pp']:+.2f} pp", va="center", ha=ha, fontsize=9)

ax.set_title("Biggest Energy Deficit Movers: Turnarounds (Green) vs. Worsening Stress (Red)", fontsize=12, fontweight="bold")
ax.set_xlabel("Change in Energy Deficit (Percentage Points, 2015-17 to 2023-24)")
plt.xlim(movers["Def_Change_pp"].min() - 4.5, movers["Def_Change_pp"].max() + 2.5)
plt.tight_layout()
plt.savefig(FIG_DIR / "05_deficit_movers.png", dpi=150, bbox_inches="tight")
plt.show()
