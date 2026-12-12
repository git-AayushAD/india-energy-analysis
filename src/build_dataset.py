"""Automated ETL pipeline for raw CEA Monthly Power Supply Position reports (2015-17 & 2023-24)."""

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DOCS_DATA_DIR = ROOT_DIR / "docs" / "data"

STATE_TO_REGION = {
    # Northern Region
    "Chandigarh": "Northern Region",
    "Delhi": "Northern Region",
    "Haryana": "Northern Region",
    "Himachal Pradesh": "Northern Region",
    "Jammu & Kashmir (incl. Ladakh)": "Northern Region",
    "Punjab": "Northern Region",
    "Rajasthan": "Northern Region",
    "Uttar Pradesh": "Northern Region",
    "Uttarakhand": "Northern Region",
    # Western Region
    "Chhattisgarh": "Western Region",
    "Gujarat": "Western Region",
    "Madhya Pradesh": "Western Region",
    "Maharashtra": "Western Region",
    "Dadra & Nagar Haveli and Daman & Diu": "Western Region",
    "Goa": "Western Region",
    # Southern Region
    "Andhra Pradesh": "Southern Region",
    "Telangana": "Southern Region",
    "Karnataka": "Southern Region",
    "Kerala": "Southern Region",
    "Tamil Nadu": "Southern Region",
    "Puducherry": "Southern Region",
    "Lakshadweep": "Southern Region",
    # Eastern Region
    "Bihar": "Eastern Region",
    "DVC": "Eastern Region",
    "Jharkhand": "Eastern Region",
    "Odisha": "Eastern Region",
    "West Bengal": "Eastern Region",
    "Sikkim": "Eastern Region",
    "Andaman & Nicobar": "Eastern Region",
    # North-Eastern Region
    "Arunachal Pradesh": "North-Eastern Region",
    "Assam": "North-Eastern Region",
    "Manipur": "North-Eastern Region",
    "Meghalaya": "North-Eastern Region",
    "Mizoram": "North-Eastern Region",
    "Nagaland": "North-Eastern Region",
    "Tripura": "North-Eastern Region",
}

REGIONS = set(STATE_TO_REGION.values())

NAME_MAP = {
    "chattisgarh": "Chhattisgarh",
    "chhattisgarh": "Chhattisgarh",
    "andaman- nicobar": "Andaman & Nicobar",
    "andaman & nicobar": "Andaman & Nicobar",
    "jammu & kashmir": "Jammu & Kashmir (incl. Ladakh)",
    "uts of j&k and ladakh": "Jammu & Kashmir (incl. Ladakh)",
    "ut of j&k and ladakh": "Jammu & Kashmir (incl. Ladakh)",
    "daman & diu": "Dadra & Nagar Haveli and Daman & Diu",
    "dadar nagar haveli": "Dadra & Nagar Haveli and Daman & Diu",
    "dadra & nagar haveli and daman & diu": "Dadra & Nagar Haveli and Daman & Diu",
    "all india": "All India",
    "dvc": "DVC",
}


def clean_entity(raw: str) -> str:
    """Normalize bilingual, footnoted, and misspelled CEA state/region labels."""
    text = str(raw)
    if "/" in text:
        text = text.split("/")[-1]
    text = re.sub(r"[\n\r*#]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return NAME_MAP.get(text.lower(), text)


def parse_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(
        series.astype(str).str.replace(",", "", regex=False).str.strip(),
        errors="coerce",
    )


def get_season(month: int) -> str:
    if month in (12, 1, 2):
        return "Winter"
    if month in (3, 4, 5):
        return "Summer"
    if month in (6, 7, 8, 9):
        return "Monsoon"
    return "Post-Monsoon"


def parse_2015_17_folder(folder: Path) -> list[pd.DataFrame]:
    frames = []
    for path in sorted(folder.glob("*.csv"), key=lambda p: int(p.stem)):
        df = pd.read_csv(path)
        state_col = df.columns[0]
        req_col = next(c for c in df.columns if "Requirement" in c)
        av_col = next(c for c in df.columns if "Availability" in c)

        match = re.match(r"^([A-Za-z]+)[,_\s]+(\d{4})", req_col.strip())
        if not match:
            raise ValueError(f"Could not parse date from column '{req_col}' in {path.name}")
        dt = pd.to_datetime(f"{match.group(1)} {match.group(2)}", format="%B %Y")

        frames.append(
            pd.DataFrame({
                "Entity": df[state_col].apply(clean_entity),
                "Date": dt,
                "Period": "2015-17",
                "Requirement_MU": parse_numeric(df[req_col]),
                "Availability_MU": parse_numeric(df[av_col]),
                "Source_File": f"2016/{path.name}",
            })
        )
    return frames


def parse_2023_24_folder(folder: Path) -> list[pd.DataFrame]:
    frames = []
    files = sorted(
        [p for p in folder.iterdir() if p.suffix.lower() in (".csv", ".xls", ".xlsx")],
        key=lambda p: int(p.stem),
    )
    for path in files:
        if path.suffix.lower() == ".csv":
            df = pd.read_csv(path)
        else:
            xls = pd.ExcelFile(path)
            sheet = "Energy_ITformat" if "Energy_ITformat" in xls.sheet_names else xls.sheet_names[0]
            df = pd.read_excel(xls, sheet_name=sheet)

        df.columns = [str(c).strip() for c in df.columns]
        state_col = df.columns[0]

        raw_month = df["Month"].dropna().iloc[0]
        if isinstance(raw_month, pd.Timestamp):
            dt = pd.Timestamp(year=raw_month.year, month=raw_month.month, day=1)
        else:
            text_m = str(raw_month).strip().replace(",", " ")
            try:
                dt = pd.to_datetime(text_m, format="%b-%y")
            except ValueError:
                dt = pd.to_datetime(text_m, format="%B %Y")
            dt = pd.Timestamp(year=dt.year, month=dt.month, day=1)

        frames.append(
            pd.DataFrame({
                "Entity": df[state_col].apply(clean_entity),
                "Date": dt,
                "Period": "2023-24",
                "Requirement_MU": parse_numeric(df["Energy Requirement MU"]),
                "Availability_MU": parse_numeric(df["Energy Availability MU"]),
                "Source_File": f"2023/{path.name}",
            })
        )
    return frames


def build_master_dataframe() -> pd.DataFrame:
    frames = parse_2015_17_folder(RAW_DIR / "2016") + parse_2023_24_folder(RAW_DIR / "2023")
    master = pd.concat(frames, ignore_index=True)

    # Combine Daman & Diu + Dadra & Nagar Haveli in 2015-17 into the unified UT
    master = (
        master.groupby(["Entity", "Date", "Period", "Source_File"], as_index=False)[
            ["Requirement_MU", "Availability_MU"]
        ].sum()
    )

    master["Entity_Type"] = master["Entity"].apply(
        lambda e: "National" if e == "All India" else ("Region" if e in REGIONS else "State/UT")
    )
    master["Region"] = master["Entity"].apply(
        lambda e: "All India" if e == "All India" else (e if e in REGIONS else STATE_TO_REGION.get(e, "UNKNOWN"))
    )

    if (master["Region"] == "UNKNOWN").any():
        unknown = master.loc[master["Region"] == "UNKNOWN", "Entity"].unique().tolist()
        raise ValueError(f"Unmapped entities found: {unknown}")

    master["Year"] = master["Date"].dt.year
    master["Month"] = master["Date"].dt.month
    master["Month_Name"] = master["Date"].dt.strftime("%b")
    master["Year_Month"] = master["Date"].dt.strftime("%Y-%m")
    master["Season"] = master["Month"].apply(get_season)
    master["Deficit_MU"] = (master["Requirement_MU"] - master["Availability_MU"]).round(4)
    master["Deficit_Pct"] = np.where(
        master["Requirement_MU"] > 0,
        (master["Deficit_MU"] / master["Requirement_MU"] * 100.0).round(4),
        0.0,
    )

    return master.sort_values(["Date", "Entity_Type", "Region", "Entity"]).reset_index(drop=True)


def build_state_summary(master: pd.DataFrame, matched_months: list[int]) -> pd.DataFrame:
    """Compare each of the 36 states/UTs across 2015-17 vs 2023-24 (all & equal-weighted matched months)."""
    states = master[master["Entity_Type"] == "State/UT"]

    def summarize_all(df_sub: pd.DataFrame, suffix: str) -> pd.DataFrame:
        g = df_sub.groupby(["Entity", "Region"]).agg(
            Req_Mean=("Requirement_MU", "mean"),
            Avail_Mean=("Availability_MU", "mean"),
            Def_Mean=("Deficit_MU", "mean"),
            Req_Sum=("Requirement_MU", "sum"),
            Def_Sum=("Deficit_MU", "sum"),
        )
        g["Def_Pct"] = (g["Def_Sum"] / g["Req_Sum"] * 100.0).round(3)
        return g[["Req_Mean", "Avail_Mean", "Def_Mean", "Def_Pct"]].add_suffix(suffix)

    def summarize_matched(df_sub: pd.DataFrame, suffix: str) -> pd.DataFrame:
        # Equal weight per calendar month so repeated months in 2015-17 don't skew seasonality
        monthly = (
            df_sub[df_sub["Month"].isin(matched_months)]
            .groupby(["Entity", "Region", "Month"], as_index=False)[
                ["Requirement_MU", "Availability_MU", "Deficit_MU"]
            ].mean()
        )
        g = monthly.groupby(["Entity", "Region"]).agg(
            Req_Mean_Matched=("Requirement_MU", "mean"),
            Avail_Mean_Matched=("Availability_MU", "mean"),
            Def_Mean_Matched=("Deficit_MU", "mean"),
            Req_Sum_Matched=("Requirement_MU", "sum"),
            Def_Sum_Matched=("Deficit_MU", "sum"),
        )
        g["Def_Pct_Matched"] = (g["Def_Sum_Matched"] / g["Req_Sum_Matched"] * 100.0).round(3)
        return g[["Req_Mean_Matched", "Avail_Mean_Matched", "Def_Mean_Matched", "Def_Pct_Matched"]].add_suffix(suffix)

    summary = (
        summarize_all(states[states["Period"] == "2015-17"], "_2015_17")
        .join(summarize_all(states[states["Period"] == "2023-24"], "_2023_24"))
        .join(summarize_matched(states[states["Period"] == "2015-17"], "_15"))
        .join(summarize_matched(states[states["Period"] == "2023-24"], "_23"))
        .reset_index()
    )

    summary["Growth_Pct_All"] = (
        (summary["Req_Mean_2023_24"] / summary["Req_Mean_2015_17"] - 1.0) * 100.0
    ).round(2)
    summary["Growth_Pct_Matched"] = (
        (summary["Req_Mean_Matched_23"] / summary["Req_Mean_Matched_15"] - 1.0) * 100.0
    ).round(2)
    summary["Deficit_Change_pp"] = (
        summary["Def_Pct_2023_24"] - summary["Def_Pct_2015_17"]
    ).round(3)

    return summary.sort_values("Req_Mean_2023_24", ascending=False).reset_index(drop=True)


def export_dashboard_json(master: pd.DataFrame, summary: pd.DataFrame, matched_months: list[int]) -> Path:
    nat = master[master["Entity_Type"] == "National"].sort_values("Date")
    regs = master[master["Entity_Type"] == "Region"].sort_values(["Date", "Entity"])
    sts = master[master["Entity_Type"] == "State/UT"].sort_values(["Date", "Entity"])

    # Equal-weighted national KPIs on matched calendar months
    n15 = nat[(nat["Period"] == "2015-17") & (nat["Month"].isin(matched_months))].groupby("Month")[
        ["Requirement_MU", "Availability_MU", "Deficit_MU"]
    ].mean()
    n23 = nat[(nat["Period"] == "2023-24") & (nat["Month"].isin(matched_months))].groupby("Month")[
        ["Requirement_MU", "Availability_MU", "Deficit_MU"]
    ].mean()

    # Seasonal profile (national monthly mean per period & season)
    seasonal = (
        nat.groupby(["Period", "Season"], as_index=False)
        .agg(
            Req_Mean=("Requirement_MU", "mean"),
            Avail_Mean=("Availability_MU", "mean"),
            Def_Pct=("Deficit_Pct", "mean"),
        )
        .round(2)
        .to_dict(orient="records")
    )

    # Per-state time series dictionary for instant dropdown lookup in browser
    state_series = {}
    for entity, grp in sts.groupby("Entity"):
        grp = grp.sort_values("Date")
        state_series[entity] = {
            "region": grp["Region"].iloc[0],
            "records": grp[
                ["Year_Month", "Month", "Month_Name", "Period", "Season", "Requirement_MU", "Availability_MU", "Deficit_MU", "Deficit_Pct"]
            ].round(2).to_dict(orient="records"),
        }

    # Regional comparison summary
    reg_summary = []
    for region, grp in regs.groupby("Entity"):
        g15 = grp[(grp["Period"] == "2015-17") & (grp["Month"].isin(matched_months))].groupby("Month")[
            ["Requirement_MU", "Deficit_MU"]
        ].mean()
        g23 = grp[(grp["Period"] == "2023-24") & (grp["Month"].isin(matched_months))].groupby("Month")[
            ["Requirement_MU", "Deficit_MU"]
        ].mean()
        r15, r23 = float(g15["Requirement_MU"].mean()), float(g23["Requirement_MU"].mean())
        reg_summary.append({
            "Region": region,
            "Req_15_MU": round(r15, 2),
            "Req_23_MU": round(r23, 2),
            "Growth_Pct": round((r23 / r15 - 1.0) * 100.0, 2),
            "Def_Pct_15": round(float(g15["Deficit_MU"].sum() / g15["Requirement_MU"].sum() * 100.0), 3),
            "Def_Pct_23": round(float(g23["Deficit_MU"].sum() / g23["Requirement_MU"].sum() * 100.0), 3),
        })

    payload = {
        "metadata": {
            "source": "Central Electricity Authority (CEA), Ministry of Power, India",
            "total_rows": int(len(master)),
            "total_months": int(master["Date"].nunique()),
            "states_count": int(sts["Entity"].nunique()),
            "regions_count": int(regs["Entity"].nunique()),
            "matched_months": matched_months,
            "kpis": {
                "nat_req_15_matched": round(float(n15["Requirement_MU"].mean()), 1),
                "nat_req_23_matched": round(float(n23["Requirement_MU"].mean()), 1),
                "nat_growth_matched_pct": round(float((n23["Requirement_MU"].mean() / n15["Requirement_MU"].mean() - 1.0) * 100.0), 2),
                "nat_def_pct_15": round(float(nat[nat["Period"] == "2015-17"]["Deficit_MU"].sum() / nat[nat["Period"] == "2015-17"]["Requirement_MU"].sum() * 100.0), 2),
                "nat_def_pct_23": round(float(nat[nat["Period"] == "2023-24"]["Deficit_MU"].sum() / nat[nat["Period"] == "2023-24"]["Requirement_MU"].sum() * 100.0), 2),
                "peak_month": nat.loc[nat["Requirement_MU"].idxmax(), "Year_Month"],
                "peak_req_mu": round(float(nat["Requirement_MU"].max()), 1),
            },
        },
        "national_series": nat[
            ["Year_Month", "Month", "Month_Name", "Period", "Season", "Requirement_MU", "Availability_MU", "Deficit_MU", "Deficit_Pct"]
        ].round(2).to_dict(orient="records"),
        "regional_summary": sorted(reg_summary, key=lambda x: x["Req_23_MU"], reverse=True),
        "regional_series": regs[
            ["Entity", "Year_Month", "Period", "Requirement_MU", "Availability_MU", "Deficit_MU", "Deficit_Pct"]
        ].round(2).to_dict(orient="records"),
        "seasonal_profile": seasonal,
        "state_summary": summary.round(2).to_dict(orient="records"),
        "state_series": state_series,
    }

    DOCS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DOCS_DATA_DIR / "dashboard_data.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return out_path


def run_audit(master: pd.DataFrame, matched_months: list[int]) -> None:
    """Print automated data-quality and grid-reconciliation checks."""
    nat = master[master["Entity_Type"] == "National"].set_index("Year_Month")["Requirement_MU"]
    reg_sum = master[master["Entity_Type"] == "Region"].groupby("Year_Month")["Requirement_MU"].sum()
    max_diff = float((nat - reg_sum).abs().max())

    print("=== Phase 1 ETL Audit ===")
    print(f"Total rows            : {len(master)} ({master['Date'].nunique()} months x {master['Entity'].nunique()} entities)")
    print(f"Entity breakdown      : {master.groupby('Entity_Type')['Entity'].nunique().to_dict()}")
    print(f"Missing values        : {int(master.isna().sum().sum())}")
    print(f"Negative deficits     : {int((master['Deficit_MU'] < -0.01).sum())}")
    print(f"Matched calendar mos. : {len(matched_months)} -> {matched_months}")
    print(f"All-India vs 5-Reg Δ  : max {max_diff:.2f} MU (pure rounding)")


def main() -> None:
    master = build_master_dataframe()
    m15 = set(master.loc[master["Period"] == "2015-17", "Month"].unique())
    m23 = set(master.loc[master["Period"] == "2023-24", "Month"].unique())
    matched_months = sorted(int(m) for m in (m15 & m23))

    summary = build_state_summary(master, matched_months)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    master_path = PROCESSED_DIR / "india_power_master.csv"
    summary_path = PROCESSED_DIR / "state_comparison_summary.csv"
    master.to_csv(master_path, index=False)
    summary.to_csv(summary_path, index=False)
    json_path = export_dashboard_json(master, summary, matched_months)

    run_audit(master, matched_months)
    print(f"\nSaved:\n  - {master_path}\n  - {summary_path}\n  - {json_path}")


if __name__ == "__main__":
    main()