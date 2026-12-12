/* India Power Grid & Energy Analysis — Interactive Plotly.js Dashboard */

const QUADRANT_COLORS = {
  "High Growth + Grid Stress": "#d62728",
  "High Growth + Resilient": "#198754",
  "Moderate Growth + Chronic Deficit": "#e67e22",
  "Stable & Balanced": "#0969da",
};

const QUADRANT_PILLS = {
  "High Growth + Grid Stress": "pill-stress",
  "High Growth + Resilient": "pill-resilient",
  "Moderate Growth + Chronic Deficit": "pill-chronic",
  "Stable & Balanced": "pill-stable",
};

const PLOT_CONFIG = { responsive: true, displaylogo: false };

let DASH = null;
let STATS = null;
let ENRICHED_STATES = [];

const $ = (id) => document.getElementById(id);

function fmtNum(val, decimals = 1) {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  return Number(val).toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function classifyQuadrant(growth, def23, medGrowth, defCutoff) {
  const hiG = growth >= medGrowth;
  const hiD = def23 >= defCutoff;
  if (hiG && hiD) return "High Growth + Grid Stress";
  if (hiG && !hiD) return "High Growth + Resilient";
  if (!hiG && hiD) return "Moderate Growth + Chronic Deficit";
  return "Stable & Balanced";
}

function renderKPIs() {
  const k = DASH.metadata.kpis;
  const d = STATS.state_paired_demand;

  $("kpi-growth").textContent = `+${k.nat_growth_matched_pct.toFixed(2)}%`;
  $("kpi-demand-sub").textContent = `${(k.nat_req_15_matched / 1000).toFixed(1)} BU → ${(k.nat_req_23_matched / 1000).toFixed(1)} BU avg/month`;

  $("kpi-deficit").textContent = `${k.nat_def_pct_15.toFixed(2)}% → ${k.nat_def_pct_23.toFixed(2)}%`;
  $("kpi-deficit-sub").textContent = `Matched Wilcoxon p = ${STATS.national_paired_months.def_wilcoxon_p}`;

  $("kpi-peak").textContent = `${(k.peak_req_mu / 1000).toFixed(1)} BU`;
  $("kpi-peak-sub").textContent = `Recorded in ${k.peak_month} (${fmtNum(k.peak_req_mu, 0)} MU)`;

  $("kpi-states").textContent = `${d.states_increased} / ${d.n_states}`;
  $("kpi-states-sub").textContent = `${STATS.state_paired_deficit_pct.states_improved} states also cut deficit %`;
}

function renderNationalCharts() {
  const nat = DASH.national_series;
  const p15 = nat.filter((r) => r.Period === "2015-17");
  const p23 = nat.filter((r) => r.Period === "2023-24");

  Plotly.newPlot(
    "chart-nat-demand",
    [
      {
        x: p15.map((r) => r.Year_Month),
        y: p15.map((r) => +(r.Requirement_MU / 1000).toFixed(2)),
        name: "2015–17 Requirement",
        mode: "lines+markers",
        line: { color: "#0969da", width: 2.5 },
      },
      {
        x: p15.map((r) => r.Year_Month),
        y: p15.map((r) => +(r.Availability_MU / 1000).toFixed(2)),
        name: "2015–17 Availability",
        mode: "lines",
        line: { color: "#0969da", width: 1.5, dash: "dot" },
      },
      {
        x: p23.map((r) => r.Year_Month),
        y: p23.map((r) => +(r.Requirement_MU / 1000).toFixed(2)),
        name: "2023–24 Requirement",
        mode: "lines+markers",
        line: { color: "#d62728", width: 2.5 },
      },
      {
        x: p23.map((r) => r.Year_Month),
        y: p23.map((r) => +(r.Availability_MU / 1000).toFixed(2)),
        name: "2023–24 Availability",
        mode: "lines",
        line: { color: "#d62728", width: 1.5, dash: "dot" },
      },
    ],
    {
      title: "All-India Monthly Requirement & Availability (BU)",
      xaxis: { title: "Month", type: "category", tickangle: -40 },
      yaxis: { title: "Energy (Billion Units / TWh)" },
      legend: { orientation: "h", y: -0.28 },
      margin: { t: 44, r: 16, b: 85, l: 55 },
    },
    PLOT_CONFIG
  );

  Plotly.newPlot(
    "chart-nat-deficit",
    [
      {
        x: nat.map((r) => r.Year_Month),
        y: nat.map((r) => r.Deficit_Pct),
        type: "bar",
        marker: {
          color: nat.map((r) => (r.Period === "2015-17" ? "#0969da" : "#d62728")),
        },
        hovertemplate: "%{x}<br>Deficit: %{y:.2f}%<extra></extra>",
      },
    ],
    {
      title: "All-India Monthly Energy Deficit (%)",
      xaxis: { title: "Month", type: "category", tickangle: -40 },
      yaxis: { title: "Energy Deficit (%)" },
      margin: { t: 44, r: 16, b: 70, l: 55 },
    },
    PLOT_CONFIG
  );
}

function renderRegionalCharts() {
  const regs = DASH.regional_summary;
  const labels = regs.map((r) => r.Region.replace(" Region", ""));

  Plotly.newPlot(
    "chart-reg-load",
    [
      {
        x: labels,
        y: regs.map((r) => +(r.Req_15_MU / 1000).toFixed(2)),
        name: "2015–17 Avg",
        type: "bar",
        marker: { color: "#4c78a8" },
      },
      {
        x: labels,
        y: regs.map((r) => +(r.Req_23_MU / 1000).toFixed(2)),
        name: "2023–24 Avg",
        type: "bar",
        marker: { color: "#e45756" },
        text: regs.map((r) => `+${r.Growth_Pct.toFixed(1)}%`),
        textposition: "outside",
      },
    ],
    {
      title: "Regional Avg Monthly Demand (Matched 10 Months, BU)",
      barmode: "group",
      yaxis: { title: "Requirement (BU / TWh)", rangemode: "tozero" },
      legend: { orientation: "h", y: -0.22 },
      margin: { t: 44, r: 16, b: 60, l: 55 },
    },
    PLOT_CONFIG
  );

  Plotly.newPlot(
    "chart-reg-deficit",
    [
      {
        x: labels,
        y: regs.map((r) => r.Def_Pct_15),
        name: "2015–17 Deficit %",
        type: "bar",
        marker: { color: "#4c78a8" },
      },
      {
        x: labels,
        y: regs.map((r) => r.Def_Pct_23),
        name: "2023–24 Deficit %",
        type: "bar",
        marker: { color: "#e45756" },
      },
    ],
    {
      title: "Regional Weighted Energy Deficit (%)",
      barmode: "group",
      yaxis: { title: "Energy Deficit (%)" },
      legend: { orientation: "h", y: -0.22 },
      margin: { t: 44, r: 16, b: 60, l: 55 },
    },
    PLOT_CONFIG
  );
}

function renderStateExplorer(stateName) {
  const entry = DASH.state_series[stateName];
  const summary = ENRICHED_STATES.find((s) => s.Entity === stateName);
  if (!entry || !summary) return;

  $("st-region").textContent = summary.Region;
  $("st-req15").textContent = `${fmtNum(summary.Req_Mean_Matched_15, 1)} MU`;
  $("st-req23").textContent = `${fmtNum(summary.Req_Mean_Matched_23, 1)} MU`;
  $("st-growth").textContent = `+${summary.Growth_Pct_Matched.toFixed(2)}%`;
  $("st-growth").className = "pos-growth";
  $("st-def").textContent = `${summary.Def_Pct_Matched_15.toFixed(2)}% → ${summary.Def_Pct_Matched_23.toFixed(2)}%`;

  const recs = entry.records;
  const r15 = recs.filter((r) => r.Period === "2015-17");
  const r23 = recs.filter((r) => r.Period === "2023-24");

  Plotly.newPlot(
    "chart-state-demand",
    [
      {
        x: r15.map((r) => r.Year_Month),
        y: r15.map((r) => r.Requirement_MU),
        name: "2015–17 Requirement",
        mode: "lines+markers",
        line: { color: "#0969da", width: 2.3 },
      },
      {
        x: r15.map((r) => r.Year_Month),
        y: r15.map((r) => r.Availability_MU),
        name: "2015–17 Availability",
        mode: "lines",
        line: { color: "#0969da", width: 1.4, dash: "dot" },
      },
      {
        x: r23.map((r) => r.Year_Month),
        y: r23.map((r) => r.Requirement_MU),
        name: "2023–24 Requirement",
        mode: "lines+markers",
        line: { color: "#d62728", width: 2.3 },
      },
      {
        x: r23.map((r) => r.Year_Month),
        y: r23.map((r) => r.Availability_MU),
        name: "2023–24 Availability",
        mode: "lines",
        line: { color: "#d62728", width: 1.4, dash: "dot" },
      },
    ],
    {
      title: `${stateName} — Monthly Requirement vs. Availability (MU)`,
      xaxis: { type: "category", tickangle: -40 },
      yaxis: { title: "Energy (MU)" },
      legend: { orientation: "h", y: -0.3 },
      margin: { t: 44, r: 16, b: 85, l: 60 },
    },
    PLOT_CONFIG
  );

  Plotly.newPlot(
    "chart-state-deficit",
    [
      {
        x: recs.map((r) => r.Year_Month),
        y: recs.map((r) => r.Deficit_Pct),
        type: "bar",
        marker: {
          color: recs.map((r) => (r.Period === "2015-17" ? "#0969da" : "#d62728")),
        },
        hovertemplate: "%{x}<br>Deficit: %{y:.2f}%<extra></extra>",
      },
    ],
    {
      title: `${stateName} — Monthly Energy Deficit (%)`,
      xaxis: { type: "category", tickangle: -40 },
      yaxis: { title: "Deficit (%)" },
      margin: { t: 44, r: 16, b: 70, l: 55 },
    },
    PLOT_CONFIG
  );
}

function renderQuadrantChart(regionFilter = "ALL") {
  const medG = STATS.quadrant_thresholds.median_growth_pct;
  const defC = STATS.quadrant_thresholds.deficit_cutoff_pct;
  const filtered =
    regionFilter === "ALL"
      ? ENRICHED_STATES
      : ENRICHED_STATES.filter((s) => s.Region === regionFilter);

  const quadrants = Object.keys(QUADRANT_COLORS);
  const traces = quadrants.map((q) => {
    const grp = filtered.filter((s) => s.Quadrant === q);
    return {
      name: `${q} (${grp.length})`,
      x: grp.map((s) => s.Growth_Pct_Matched),
      y: grp.map((s) => s.Def_Pct_Matched_23),
      text: grp.map((s) => s.Entity),
      customdata: grp.map((s) => [s.Region, fmtNum(s.Req_Mean_Matched_23, 0), s.Def_Pct_Matched_15.toFixed(2)]),
      mode: "markers+text",
      textposition: "top center",
      textfont: { size: 10 },
      marker: {
        color: QUADRANT_COLORS[q],
        size: grp.map((s) => Math.max(10, Math.min(42, Math.sqrt(s.Req_Mean_Matched_23) * 0.34))),
        opacity: 0.82,
        line: { color: "#1b2430", width: 1 },
      },
      hovertemplate:
        "<b>%{text}</b> (%{customdata[0]})<br>" +
        "Matched Growth: +%{x:.1f}%<br>" +
        "2023–24 Deficit: %{y:.2f}% (was %{customdata[2]}%)<br>" +
        "2023–24 Avg Demand: %{customdata[1]} MU<extra></extra>",
    };
  });

  Plotly.newPlot(
    "chart-quadrant",
    traces,
    {
      title: "State Grid-Stress Quadrant Map (Hover or Zoom for Details)",
      xaxis: { title: "Matched Demand Growth: 2015–17 to 2023–24 (%)", zeroline: false },
      yaxis: { title: "2023–24 Energy Deficit (%)", zeroline: false },
      shapes: [
        { type: "line", x0: medG, x1: medG, y0: 0, y1: 1, yref: "paper", line: { color: "#64748b", dash: "dash", width: 1.3 } },
        { type: "line", x0: 0, x1: 1, xref: "paper", y0: defC, y1: defC, line: { color: "#64748b", dash: "dash", width: 1.3 } },
      ],
      legend: { orientation: "h", y: -0.18 },
      margin: { t: 46, r: 20, b: 80, l: 60 },
    },
    PLOT_CONFIG
  );
}

function renderMoversChart() {
  const sorted = [...ENRICHED_STATES].sort((a, b) => a.Def_Change_Matched - b.Def_Change_Matched);
  const movers = [...sorted.slice(0, 6), ...sorted.slice(-5)];

  Plotly.newPlot(
    "chart-movers",
    [
      {
        y: movers.map((m) => m.Entity),
        x: movers.map((m) => m.Def_Change_Matched),
        type: "bar",
        orientation: "h",
        marker: {
          color: movers.map((m) => (m.Def_Change_Matched < 0 ? "#198754" : "#d62728")),
        },
        text: movers.map((m) => `${m.Def_Change_Matched >= 0 ? "+" : ""}${m.Def_Change_Matched.toFixed(2)} pp`),
        textposition: "outside",
        hovertemplate: "<b>%{y}</b><br>Δ Deficit: %{x:+.2f} pp<extra></extra>",
      },
    ],
    {
      title: "Biggest Deficit Movers (Matched Months): Turnarounds (Green) vs. Worsening Stress (Red)",
      xaxis: { title: "Change in Energy Deficit (Percentage Points)", zeroline: true },
      margin: { t: 44, r: 60, b: 50, l: 195 },
    },
    PLOT_CONFIG
  );
}

function renderStatsTable() {
  const d = STATS.state_paired_demand;
  const dfp = STATS.state_paired_deficit_pct;
  const nat = STATS.national_paired_months;
  const reg = STATS.regional_tests;
  const sea = STATS.seasonal_tests;

  const rows = [
    [
      "All-India Demand Growth (10 matched mos.)",
      `${fmtNum(nat.req_15_mean_mu, 1)} MU`,
      `${fmtNum(nat.req_23_mean_mu, 1)} MU (+${nat.req_growth_pct}%)`,
      `Paired t = ${nat.req_ttest_t}`,
      nat.req_ttest_p.toExponential(2),
      "Reject H₀ (Significant surge)",
    ],
    [
      "All-India Deficit % Drop (10 matched mos.)",
      `${nat.def_15_mean_pct.toFixed(3)}%`,
      `${nat.def_23_mean_pct.toFixed(3)}%`,
      `Paired t = ${nat.def_ttest_t} | Wilcoxon`,
      nat.def_wilcoxon_p.toFixed(4),
      "Reject H₀ (Significant drop)",
    ],
    [
      "State-Level Demand Growth (n = 36)",
      `Med ${fmtNum(d.median_15_mu, 1)} MU`,
      `Med ${fmtNum(d.median_23_mu, 1)} MU (36/36 grew)`,
      `Wilcoxon W = ${d.wilcoxon_W} (d_z = ${d.cohens_dz})`,
      d.wilcoxon_p.toExponential(2),
      "Reject H₀ (Universal growth)",
    ],
    [
      "State-Level Deficit % Change (n = 36)",
      `Med ${dfp.median_15_pct.toFixed(3)}%`,
      `Med ${dfp.median_23_pct.toFixed(3)}% (22 improved)`,
      `Wilcoxon W = ${dfp.wilcoxon_W}`,
      dfp.wilcoxon_p.toFixed(4),
      "Reject H₀ (Significant drop)",
    ],
    [
      "Regional Disparity in State Deficits (2023–24)",
      `H = ${reg.Def_15_Pct.kruskal_H} (p = ${reg.Def_15_Pct.kruskal_p})`,
      `H = ${reg.Def_23_Pct.kruskal_H}`,
      "Kruskal-Wallis (5 grids)",
      reg.Def_23_Pct.kruskal_p.toFixed(4),
      "Reject H₀ (Persistent gap)",
    ],
    [
      "Seasonal Variation (All-India 4 Seasons)",
      `F = ${sea["2015-17"].anova_F} (p = ${sea["2015-17"].anova_p})`,
      `F = ${sea["2023-24"].anova_F} (p = ${sea["2023-24"].anova_p})`,
      "One-Way ANOVA",
      `${sea["2015-17"].anova_p} / ${sea["2023-24"].anova_p}`,
      "Sig. in 2015–17; Monsoon peak in 2023",
    ],
  ];

  $("stats-table-body").innerHTML = rows
    .map((r) => `<tr>${r.map((cell, idx) => `<td>${idx === 0 ? `<strong>${cell}</strong>` : cell}</td>`).join("")}</tr>`)
    .join("");
}

function renderStatesTable() {
  const query = $("state-search").value.trim().toLowerCase();
  const sortKey = $("state-sort").value;

  const filtered = ENRICHED_STATES.filter(
    (s) => s.Entity.toLowerCase().includes(query) || s.Region.toLowerCase().includes(query)
  );

  filtered.sort((a, b) => {
    if (sortKey === "Entity") return a.Entity.localeCompare(b.Entity);
    return b[sortKey] - a[sortKey];
  });

  $("states-table-body").innerHTML = filtered
    .map((s) => {
      const deltaCls = s.Def_Change_Matched < 0 ? "neg-delta" : s.Def_Change_Matched > 0 ? "pos-delta" : "";
      const deltaStr = `${s.Def_Change_Matched >= 0 ? "+" : ""}${s.Def_Change_Matched.toFixed(2)}`;
      return `
        <tr>
          <td><strong>${s.Entity}</strong></td>
          <td>${s.Region.replace(" Region", "")}</td>
          <td>${fmtNum(s.Req_Mean_Matched_15, 1)}</td>
          <td>${fmtNum(s.Req_Mean_Matched_23, 1)}</td>
          <td class="pos-growth">+${s.Growth_Pct_Matched.toFixed(2)}%</td>
          <td>${s.Def_Pct_Matched_15.toFixed(2)}%</td>
          <td>${s.Def_Pct_Matched_23.toFixed(2)}%</td>
          <td class="${deltaCls}">${deltaStr}</td>
          <td><span class="pill ${QUADRANT_PILLS[s.Quadrant]}">${s.Quadrant}</span></td>
        </tr>`;
    })
    .join("");
}

async function init() {
  try {
    const [dashRes, statsRes] = await Promise.all([
      fetch("./data/dashboard_data.json"),
      fetch("./data/stats_summary.json"),
    ]);
    if (!dashRes.ok || !statsRes.ok) {
      throw new Error("Could not load JSON data files from docs/data/.");
    }
    DASH = await dashRes.json();
    STATS = await statsRes.json();

    const medG = STATS.quadrant_thresholds.median_growth_pct;
    const defC = STATS.quadrant_thresholds.deficit_cutoff_pct;

    ENRICHED_STATES = DASH.state_summary.map((s) => ({
      ...s,
      Def_Change_Matched: +(s.Def_Pct_Matched_23 - s.Def_Pct_Matched_15).toFixed(3),
      Quadrant: classifyQuadrant(s.Growth_Pct_Matched, s.Def_Pct_Matched_23, medG, defC),
    }));

    // Populate dropdowns
    const sortedStates = [...ENRICHED_STATES].map((s) => s.Entity).sort();
    $("state-select").innerHTML = sortedStates
      .map((st) => `<option value="${st}" ${st === "Maharashtra" ? "selected" : ""}>${st}</option>`)
      .join("");

    const regions = [...new Set(ENRICHED_STATES.map((s) => s.Region))].sort();
    $("region-filter").innerHTML += regions.map((r) => `<option value="${r}">${r}</option>`).join("");

    renderKPIs();
    renderNationalCharts();
    renderRegionalCharts();
    renderStateExplorer("Maharashtra");
    renderQuadrantChart("ALL");
    renderMoversChart();
    renderStatsTable();
    renderStatesTable();

    $("state-select").addEventListener("change", (e) => renderStateExplorer(e.target.value));
    $("region-filter").addEventListener("change", (e) => renderQuadrantChart(e.target.value));
    $("state-search").addEventListener("input", renderStatesTable);
    $("state-sort").addEventListener("change", renderStatesTable);
  } catch (err) {
    const box = $("load-error");
    box.textContent = `Dashboard error: ${err.message} (Run locally via 'python -m http.server 5500' inside docs/, not by double-clicking index.html.)`;
    box.classList.remove("hidden");
  }
}

document.addEventListener("DOMContentLoaded", init);
