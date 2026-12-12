"""Statistical analysis engine for India Power Supply Position (CEA 2015-17 vs 2023-24)."""

import json
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=UserWarning)

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DOCS_DATA_DIR = ROOT_DIR / "docs" / "data"


def load_master() -> pd.DataFrame:
    path = PROCESSED_DIR / "india_power_master.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Master dataset not found at {path}. Run src/build_dataset.py first."
        )
    df = pd.read_csv(path, parse_dates=["Date"])
    return df


def compute_equal_weighted_matched(df: pd.DataFrame, matched_months: list[int]) -> pd.DataFrame:
    """Average each calendar month first so repeated months in 2015-17 carry equal seasonal weight."""
    sub = df[df["Month"].isin(matched_months)]
    monthly = (
        sub.groupby(["Period", "Entity_Type", "Entity", "Region", "Month"], as_index=False)[
            ["Requirement_MU", "Availability_MU", "Deficit_MU"]
        ].mean()
    )
    agg = monthly.groupby(["Period", "Entity_Type", "Entity", "Region"], as_index=False).agg(
        Req_Mean=("Requirement_MU", "mean"),
        Avail_Mean=("Availability_MU", "mean"),
        Def_Mean=("Deficit_MU", "mean"),
        Req_Sum=("Requirement_MU", "sum"),
        Def_Sum=("Deficit_MU", "sum"),
    )
    agg["Def_Pct"] = np.where(agg["Req_Sum"] > 0, (agg["Def_Sum"] / agg["Req_Sum"]) * 100.0, 0.0)
    return agg


def run_all_tests(master: pd.DataFrame) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    m15 = set(master.loc[master["Period"] == "2015-17", "Month"].unique())
    m23 = set(master.loc[master["Period"] == "2023-24", "Month"].unique())
    matched = sorted(int(m) for m in (m15 & m23))

    eq = compute_equal_weighted_matched(master, matched)

    # 1. State-level paired tests (n = 36 states/UTs)
    st15 = eq[(eq["Entity_Type"] == "State/UT") & (eq["Period"] == "2015-17")].set_index("Entity").sort_index()
    st23 = eq[(eq["Entity_Type"] == "State/UT") & (eq["Period"] == "2023-24")].set_index("Entity").sort_index()

    req_diff = st23["Req_Mean"] - st15["Req_Mean"]
    def_diff = st23["Def_Pct"] - st15["Def_Pct"]

    shapiro_req = stats.shapiro(req_diff)
    shapiro_def = stats.shapiro(def_diff)
    t_req = stats.ttest_rel(st23["Req_Mean"], st15["Req_Mean"])
    w_req = stats.wilcoxon(st23["Req_Mean"], st15["Req_Mean"])
    t_def = stats.ttest_rel(st23["Def_Pct"], st15["Def_Pct"])
    w_def = stats.wilcoxon(st23["Def_Pct"], st15["Def_Pct"])

    state_panel = pd.DataFrame({
        "Entity": st23.index,
        "Region": st23["Region"].values,
        "Req_15_MU": st15["Req_Mean"].values,
        "Req_23_MU": st23["Req_Mean"].values,
        "Growth_Pct": ((st23["Req_Mean"].values / st15["Req_Mean"].values) - 1.0) * 100.0,
        "Def_15_Pct": st15["Def_Pct"].values,
        "Def_23_Pct": st23["Def_Pct"].values,
        "Def_Change_pp": st23["Def_Pct"].values - st15["Def_Pct"].values,
    })

    # Grid-stress quadrants (Median growth vs 0.50% deficit stress cutoff)
    med_growth = float(state_panel["Growth_Pct"].median())
    def_cutoff = 0.50

    def assign_quadrant(row: pd.Series) -> str:
        hi_g = row["Growth_Pct"] >= med_growth
        hi_d = row["Def_23_Pct"] >= def_cutoff
        if hi_g and hi_d:
            return "High Growth + Grid Stress"
        if hi_g and not hi_d:
            return "High Growth + Resilient"
        if not hi_g and hi_d:
            return "Moderate Growth + Chronic Deficit"
        return "Stable & Balanced"

    state_panel["Quadrant"] = state_panel.apply(assign_quadrant, axis=1)

    # 2. National paired tests across 10 matched calendar months
    nat_m = (
        master[(master["Entity_Type"] == "National") & (master["Month"].isin(matched))]
        .groupby(["Period", "Month"], as_index=False)[["Requirement_MU", "Deficit_MU", "Deficit_Pct"]]
        .mean()
    )
    n15 = nat_m[nat_m["Period"] == "2015-17"].set_index("Month").sort_index()
    n23 = nat_m[nat_m["Period"] == "2023-24"].set_index("Month").sort_index()
    t_nat_req = stats.ttest_rel(n23["Requirement_MU"], n15["Requirement_MU"])
    t_nat_def = stats.ttest_rel(n23["Deficit_Pct"], n15["Deficit_Pct"])
    w_nat_def = stats.wilcoxon(n23["Deficit_Pct"], n15["Deficit_Pct"])

    # 3. Seasonal ANOVA & Kruskal-Wallis (National monthly demand)
    seasonal_tests = {}
    for per in ("2015-17", "2023-24"):
        sub = master[(master["Entity_Type"] == "National") & (master["Period"] == per)]
        grps = [g["Requirement_MU"].values for _, g in sub.groupby("Season")]
        f_v, p_v = stats.f_oneway(*grps)
        h_v, hp_v = stats.kruskal(*grps)
        seasonal_tests[per] = {
            "anova_F": round(float(f_v), 3),
            "anova_p": round(float(p_v), 4),
            "kruskal_H": round(float(h_v), 3),
            "kruskal_p": round(float(hp_v), 4),
        }

    # 4. Regional Kruskal-Wallis & ANOVA across 5 grids (state-level metrics)
    regional_tests = {}
    for col in ("Growth_Pct", "Def_15_Pct", "Def_23_Pct"):
        grps = [g[col].values for _, g in state_panel.groupby("Region")]
        f_v, p_v = stats.f_oneway(*grps)
        h_v, hp_v = stats.kruskal(*grps)
        regional_tests[col] = {
            "anova_F": round(float(f_v), 3),
            "anova_p": round(float(p_v), 4),
            "kruskal_H": round(float(h_v), 3),
            "kruskal_p": round(float(hp_v), 4),
        }

    # 5. Regional share & growth table
    r15 = eq[(eq["Entity_Type"] == "Region") & (eq["Period"] == "2015-17")].set_index("Entity")
    r23 = eq[(eq["Entity_Type"] == "Region") & (eq["Period"] == "2023-24")].set_index("Entity")
    reg_panel = pd.DataFrame({
        "Region": r23.index,
        "Req_15_MU": r15["Req_Mean"].values,
        "Share_15_Pct": (r15["Req_Mean"].values / r15["Req_Mean"].sum()) * 100.0,
        "Def_15_Pct": r15["Def_Pct"].values,
        "Req_23_MU": r23["Req_Mean"].values,
        "Share_23_Pct": (r23["Req_Mean"].values / r23["Req_Mean"].sum()) * 100.0,
        "Def_23_Pct": r23["Def_Pct"].values,
        "Growth_Pct": ((r23["Req_Mean"].values / r15["Req_Mean"].values) - 1.0) * 100.0,
    }).sort_values("Req_23_MU", ascending=False).reset_index(drop=True)

    # 6. Correlations (Growth vs Deficit, Size vs Deficit)
    r_gd, p_gd = stats.pearsonr(state_panel["Growth_Pct"], state_panel["Def_23_Pct"])
    rho_gd, prho_gd = stats.spearmanr(state_panel["Growth_Pct"], state_panel["Def_23_Pct"])
    rho_sd, prho_sd = stats.spearmanr(state_panel["Req_23_MU"], state_panel["Def_23_Pct"])

    results = {
        "matched_months": matched,
        "state_paired_demand": {
            "n_states": int(len(state_panel)),
            "mean_15_mu": round(float(st15["Req_Mean"].mean()), 2),
            "median_15_mu": round(float(st15["Req_Mean"].median()), 2),
            "mean_23_mu": round(float(st23["Req_Mean"].mean()), 2),
            "median_23_mu": round(float(st23["Req_Mean"].median()), 2),
            "shapiro_p": float(f"{shapiro_req.pvalue:.3e}"),
            "ttest_t": round(float(t_req.statistic), 3),
            "ttest_p": float(f"{t_req.pvalue:.3e}"),
            "cohens_dz": round(float(req_diff.mean() / req_diff.std(ddof=1)), 3),
            "wilcoxon_W": round(float(w_req.statistic), 1),
            "wilcoxon_p": float(f"{w_req.pvalue:.3e}"),
            "states_increased": int((req_diff > 0).sum()),
        },
        "state_paired_deficit_pct": {
            "mean_15_pct": round(float(st15["Def_Pct"].mean()), 3),
            "median_15_pct": round(float(st15["Def_Pct"].median()), 3),
            "mean_23_pct": round(float(st23["Def_Pct"].mean()), 3),
            "median_23_pct": round(float(st23["Def_Pct"].median()), 3),
            "shapiro_p": float(f"{shapiro_def.pvalue:.3e}"),
            "ttest_t": round(float(t_def.statistic), 3),
            "ttest_p": round(float(t_def.pvalue), 4),
            "cohens_dz": round(float(def_diff.mean() / def_diff.std(ddof=1)), 3),
            "wilcoxon_W": round(float(w_def.statistic), 1),
            "wilcoxon_p": round(float(w_def.pvalue), 4),
            "states_improved": int((def_diff < 0).sum()),
            "states_worsened": int((def_diff > 0).sum()),
            "states_unchanged": int((def_diff == 0).sum()),
        },
        "national_paired_months": {
            "n_months": len(matched),
            "req_15_mean_mu": round(float(n15["Requirement_MU"].mean()), 1),
            "req_23_mean_mu": round(float(n23["Requirement_MU"].mean()), 1),
            "req_growth_pct": round(
                float((n23["Requirement_MU"].mean() / n15["Requirement_MU"].mean() - 1.0) * 100.0), 2
            ),
            "req_ttest_t": round(float(t_nat_req.statistic), 3),
            "req_ttest_p": float(f"{t_nat_req.pvalue:.3e}"),
            "def_15_mean_pct": round(float(n15["Deficit_Pct"].mean()), 3),
            "def_23_mean_pct": round(float(n23["Deficit_Pct"].mean()), 3),
            "def_ttest_t": round(float(t_nat_def.statistic), 3),
            "def_ttest_p": round(float(t_nat_def.pvalue), 4),
            "def_wilcoxon_p": round(float(w_nat_def.pvalue), 4),
        },
        "seasonal_tests": seasonal_tests,
        "regional_tests": regional_tests,
        "correlations": {
            "growth_vs_deficit23_pearson_r": round(float(r_gd), 3),
            "growth_vs_deficit23_pearson_p": round(float(p_gd), 4),
            "growth_vs_deficit23_spearman_rho": round(float(rho_gd), 3),
            "growth_vs_deficit23_spearman_p": round(float(prho_gd), 4),
            "size_vs_deficit23_spearman_rho": round(float(rho_sd), 3),
            "size_vs_deficit23_spearman_p": round(float(prho_sd), 4),
        },
        "quadrant_thresholds": {
            "median_growth_pct": round(med_growth, 2),
            "deficit_cutoff_pct": def_cutoff,
            "counts": state_panel["Quadrant"].value_counts().to_dict(),
        },
    }
    return results, state_panel, reg_panel


def main() -> None:
    master = load_master()
    results, state_panel, reg_panel = run_all_tests(master)

    out_stats = DOCS_DATA_DIR / "stats_summary.json"
    out_quad = PROCESSED_DIR / "state_quadrants.csv"
    out_reg = PROCESSED_DIR / "regional_comparison.csv"

    DOCS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(out_stats, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    state_panel.round(3).to_csv(out_quad, index=False)
    reg_panel.round(3).to_csv(out_reg, index=False)

    print("=== Phase 2 Statistical Summary ===")
    d = results["state_paired_demand"]
    dfp = results["state_paired_deficit_pct"]
    nat = results["national_paired_months"]
    print(f"All-India Matched Demand : {nat['req_15_mean_mu']:,.1f} -> {nat['req_23_mean_mu']:,.1f} MU (+{nat['req_growth_pct']}%, p={nat['req_ttest_p']:.2e})")
    print(f"All-India Matched Deficit: {nat['def_15_mean_pct']:.3f}% -> {nat['def_23_mean_pct']:.3f}% (Wilcoxon p={nat['def_wilcoxon_p']:.4f})")
    print(f"State Demand (n={d['n_states']})      : {d['states_increased']}/36 grew | Wilcoxon p={d['wilcoxon_p']:.2e}, Cohen's dz={d['cohens_dz']}")
    print(f"State Deficit % (n={d['n_states']})   : {dfp['states_improved']} improved, {dfp['states_worsened']} worsened | Wilcoxon p={dfp['wilcoxon_p']:.4f}")
    print(f"Regional Deficit Kruskal : 2015-17 p={results['regional_tests']['Def_15_Pct']['kruskal_p']} | 2023-24 p={results['regional_tests']['Def_23_Pct']['kruskal_p']}")
    print(f"Quadrant Breakdown       : {results['quadrant_thresholds']['counts']}")
    print(f"\nSaved:\n  - {out_stats}\n  - {out_quad}\n  - {out_reg}")


if __name__ == "__main__":
    main()
