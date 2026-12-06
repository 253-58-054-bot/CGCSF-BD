"""
Corporate Governance, Capital Structure, and Firm Performance in Bangladesh
Interactive Streamlit dashboard (light theme).

Files needed in the same folder:
  - dse_panel_clean.csv                              (real data, required)
  - SYNTHETIC_practice_panel_2014-2025_60_rows.csv   (made-up example data, optional)
  - .streamlit/config.toml                           (light theme)
"""

import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Page setup and styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Governance & Firm Performance | DSE Bangladesh",
    page_icon="📊",
    layout="wide",
)

MNC_COLOUR = "#1F4E79"    # deep blue
LOCAL_COLOUR = "#C55A11"  # burnt orange
GROUP_COLOURS = {"MNC": MNC_COLOUR, "Local": LOCAL_COLOUR}
OWNERSHIP_COLOURS = ["#1F4E79", "#4F81BD", "#C55A11", "#A6A6A6"]

st.markdown(
    """
    <style>
    .stApp { background-color: #FAF9F6; }
    .block-container { padding-top: 2rem; max-width: 1300px; }
    h1, h2, h3 { color: #222222; }
    div[data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #E5E5E5; border-radius: 12px;
        padding: 14px 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
    div[data-testid="stMetricLabel"] p { color: #666666; font-size: 0.85rem; }
    div[data-testid="stPlotlyChart"] {
        background: #FFFFFF; border: 1px solid #E5E5E5; border-radius: 12px; padding: 6px;
    }
    .rq-line { color: #666666; font-style: italic; margin-bottom: 0.6rem; }
    .chart-note { color: #555555; font-size: 0.9rem; margin: -0.3rem 0 1.4rem 0.2rem; }
    section[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E5E5E5; }
    </style>
    """,
    unsafe_allow_html=True,
)

REAL_FILE = "dse_panel_clean.csv"
SYNTH_FILE = "SYNTHETIC_practice_panel_2014-2025_60_rows.csv"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
@st.cache_data
def load_real() -> pd.DataFrame:
    df = pd.read_csv(REAL_FILE)
    if "ownership_type" not in df.columns:
        df["ownership_type"] = np.where(df["sector"].str.startswith("MNC"), "MNC", "Local")
    if "industry" not in df.columns:
        df["industry"] = df["sector"].str.split(" - ").str[1]
    if "roa_pct" not in df.columns:
        df["roa_pct"] = df["roa"] * 100
    return df


@st.cache_data
def load_synthetic() -> pd.DataFrame:
    s = pd.read_csv(SYNTH_FILE)
    s["roa_pct"] = s["roa"] * 100
    s["auditor"] = np.where(s["big4_auditor"] == 1, "Big 4 auditor", "Non-Big 4 auditor")
    return s


if not os.path.exists(REAL_FILE):
    st.error(f"Data file '{REAL_FILE}' was not found. Upload it to the same folder as this app.")
    st.stop()

df = load_real()
synthetic_available = os.path.exists(SYNTH_FILE)

METRICS = {
    "Tobin's Q": "tobins_q",
    "ROA (%)": "roa_pct",
    "Debt-to-equity": "debt_to_equity",
    "Liabilities-to-assets": "leverage_liab_to_assets",
    "EPS (BDT)": "eps",
    "Firm size (ln total assets)": "firm_size_ln_assets",
}
LABELS = {v: k for k, v in METRICS.items()}
LABELS.update({
    "year": "Year", "firm_code": "Firm", "ownership_type": "Ownership type", "industry": "Industry",
    "total_assets_mn": "Total assets (BDT mn)", "sponsor_director_pct_2026": "Sponsor/director ownership (%)",
})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def style(fig, height=400):
    fig.update_layout(
        template="plotly_white", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=55, b=10),
        font=dict(color="#222222"), title_font=dict(size=16),
        legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
    )
    fig.update_xaxes(gridcolor="#EEEEEE")
    fig.update_yaxes(gridcolor="#EEEEEE")
    return fig


def show(fig, note, height=400):
    st.plotly_chart(style(fig, height), width="stretch")
    st.markdown(f"<div class='chart-note'>{note}</div>", unsafe_allow_html=True)


def group_mean(data, col, group):
    vals = data.loc[data["ownership_type"] == group, col].dropna()
    return vals.mean() if len(vals) else np.nan


def gap_text(data, col, unit="", digits=2):
    m, l = group_mean(data, col, "MNC"), group_mean(data, col, "Local")
    if np.isnan(m) or np.isnan(l):
        return None
    return f"MNC {m - l:+.{digits}f}{unit} vs Local"


def safe_corr(a, b):
    if a.nunique() < 2 or b.nunique() < 2:
        return np.nan
    return a.corr(b)


def fmt(x, digits=2, unit=""):
    return "n/a" if pd.isna(x) else f"{x:.{digits}f}{unit}"


# ---------------------------------------------------------------------------
# Sidebar filters (real data only)
# ---------------------------------------------------------------------------
st.sidebar.title("Filters")
st.sidebar.caption("These filters apply to every tab except the governance preview.")

own = st.sidebar.radio("Ownership type", ["All", "MNC", "Local"], horizontal=True)
industries_all = sorted(df["industry"].dropna().unique())
industries = st.sidebar.multiselect("Industry", industries_all, default=industries_all)

firm_pool = df[df["industry"].isin(industries)]
if own != "All":
    firm_pool = firm_pool[firm_pool["ownership_type"] == own]
firm_options = sorted(firm_pool["firm_code"].unique())
firms = st.sidebar.multiselect("Firms", firm_options, default=firm_options)

years_all = sorted(int(y) for y in df["year"].unique())
years = st.sidebar.slider("Year range", min(years_all), max(years_all), (min(years_all), max(years_all)))

metric_label = st.sidebar.selectbox("Metric for ranking and trend charts", list(METRICS.keys()))
metric = METRICS[metric_label]

d = df[
    df["firm_code"].isin(firms)
    & df["industry"].isin(industries)
    & df["year"].between(years[0], years[1])
]
if own != "All":
    d = d[d["ownership_type"] == own]

st.sidebar.markdown("---")
st.sidebar.caption(f"Showing **{len(d)}** firm-years from **{d['firm_code'].nunique()}** firms.")


# ---------------------------------------------------------------------------
# Header and introduction
# ---------------------------------------------------------------------------
st.title("Corporate Governance, Capital Structure, and Firm Performance in Bangladesh")
st.markdown(
    "**Research question:** Do corporate governance and capital structure explain firm performance "
    "on the Dhaka Stock Exchange (DSE)?  \n"
    "**Sample:** 11 DSE-listed firms (6 multinationals and 5 local manufacturers), 2021–2025, "
    "50 firm-year observations.  \n"
    "**How to use:** choose an ownership type, industries, firms and years in the sidebar. "
    "Every chart and figure updates automatically."
)

with st.expander("Key terms"):
    st.markdown(
        "- **Tobin's Q**: market value of the firm divided by its total assets. Above 1 means investors "
        "value the firm above the book value of its assets.\n"
        "- **ROA (Return on Assets)**: net profit divided by total assets, shown in %. It measures how "
        "much profit each taka of assets earns.\n"
        "- **Debt-to-equity**: total borrowings divided by shareholders' equity. Higher means more debt financing.\n"
        "- **Liabilities-to-assets**: total liabilities divided by total assets.\n"
        "- **Firm size**: natural logarithm of total assets (BDT million).\n"
        "- **Sponsor/director ownership**: share of the company held by its sponsors and directors "
        "(for MNCs, mainly the foreign parent company).\n"
        "- **MNC**: a multinational subsidiary listed on the DSE. **Local**: a Bangladeshi-owned firm."
    )

if d.empty:
    st.info("No data matches these filters. Select at least one industry and one firm in the sidebar.")
    st.stop()

tab_names = ["Overview", "Performance", "Capital structure", "Ownership", "Macro context"]
if synthetic_available:
    tab_names.append("Governance preview (example)")
tab_names.append("Data")
tabs = st.tabs(tab_names)
tab = dict(zip(tab_names, tabs))


# ---------------------------------------------------------------------------
# Tab 1: Overview
# ---------------------------------------------------------------------------
with tab["Overview"]:
    st.markdown("<div class='rq-line'>A summary of the sample and the headline performance figures.</div>",
                unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Firm-years selected", len(d), delta=f"{d['firm_code'].nunique()} firms", delta_color="off")
    k2.metric("Average ROA", fmt(d["roa_pct"].mean(), 1, "%"),
              delta=gap_text(d, "roa_pct", " pp", 1) if own == "All" else None, delta_color="off")
    k3.metric("Average Tobin's Q", fmt(d["tobins_q"].mean()),
              delta=gap_text(d, "tobins_q") if own == "All" else None, delta_color="off")
    k4.metric("Average debt-to-equity", fmt(d["debt_to_equity"].mean()),
              delta=gap_text(d, "debt_to_equity") if own == "All" else None, delta_color="off")
    st.markdown("<div class='chart-note'>The small line under each figure shows the difference between "
                "MNCs and local firms (when both are selected). pp = percentage points.</div>",
                unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        comp = d.groupby("industry")["firm_code"].nunique().reset_index(name="Firms")
        fig = px.pie(comp, names="industry", values="Firms", hole=0.55,
                     title="Sample composition by industry",
                     color_discrete_sequence=px.colors.qualitative.Safe)
        fig.update_traces(textinfo="label+value", textposition="outside")
        fig.update_layout(showlegend=False)
        top = comp.sort_values("Firms", ascending=False).iloc[0]
        show(fig, f"Each slice is the number of firms in an industry. The largest group is "
                  f"<b>{top['industry']}</b> with {top['Firms']} firm(s). A donut chart is used here because "
                  f"it shows parts of a whole.")
    with c2:
        comp2 = d.groupby("ownership_type")["firm_code"].nunique().reset_index(name="Firms")
        fig = px.bar(comp2, x="ownership_type", y="Firms", color="ownership_type", text="Firms",
                     color_discrete_map=GROUP_COLOURS, title="Number of firms by ownership type",
                     labels=LABELS)
        fig.update_layout(showlegend=False)
        show(fig, "The sample mixes multinational subsidiaries and local firms, so the two groups can be "
                  "compared throughout the dashboard.")


# ---------------------------------------------------------------------------
# Tab 2: Performance
# ---------------------------------------------------------------------------
with tab["Performance"]:
    st.markdown("<div class='rq-line'>RQ1: How does firm performance differ between MNCs and local firms?</div>",
                unsafe_allow_html=True)

    perf = (d.groupby("ownership_type")[["roa_pct", "tobins_q"]].mean()
              .reindex(["MNC", "Local"]).dropna(how="all").reset_index())
    perf_long = perf.melt(id_vars="ownership_type", var_name="measure", value_name="value")
    perf_long["measure"] = perf_long["measure"].map({"roa_pct": "ROA (%)", "tobins_q": "Tobin's Q"})
    fig = px.bar(perf_long, x="measure", y="value", color="ownership_type", barmode="group",
                 text_auto=".2f", color_discrete_map=GROUP_COLOURS,
                 title="Average ROA and Tobin's Q: MNC vs Local",
                 labels={"measure": "", "value": "Average value", "ownership_type": "Ownership type"})
    note = "Taller bars mean better average performance."
    m_roa, l_roa = group_mean(d, "roa_pct", "MNC"), group_mean(d, "roa_pct", "Local")
    m_q, l_q = group_mean(d, "tobins_q", "MNC"), group_mean(d, "tobins_q", "Local")
    if not any(np.isnan([m_roa, l_roa, m_q, l_q])):
        note += (f" In this selection, MNCs average an ROA of <b>{m_roa:.1f}%</b> against "
                 f"<b>{l_roa:.1f}%</b> for local firms, and a Tobin's Q of <b>{m_q:.2f}</b> against "
                 f"<b>{l_q:.2f}</b>.")
    show(fig, note)

    c1, c2 = st.columns(2)
    with c1:
        rank = (d.groupby(["firm_code", "ownership_type"])[metric].mean()
                  .reset_index().dropna().sort_values(metric))
        fig = px.bar(rank, x=metric, y="firm_code", color="ownership_type", orientation="h",
                     color_discrete_map=GROUP_COLOURS, text_auto=".2f",
                     title=f"Firms ranked by average {metric_label}", labels=LABELS)
        fig.update_yaxes(categoryorder="total ascending")
        best = rank.iloc[-1] if len(rank) else None
        show(fig, f"Each bar is a firm's average over the selected years. The highest is "
                  f"<b>{best['firm_code']}</b> ({best[metric]:.2f})." if best is not None else
                  "Each bar is a firm's average over the selected years.", height=450)
    with c2:
        by_firm = st.checkbox("Show individual firms instead of group averages", value=False)
        if by_firm:
            fig = px.line(d.sort_values("year"), x="year", y=metric, color="firm_code", markers=True,
                          title=f"{metric_label} over time, by firm", labels=LABELS)
            note = "Each line is one firm. Untick the box to return to the MNC vs Local averages."
        else:
            trend = d.groupby(["year", "ownership_type"])[metric].mean().reset_index()
            fig = px.line(trend, x="year", y=metric, color="ownership_type", markers=True,
                          color_discrete_map=GROUP_COLOURS,
                          title=f"Average {metric_label} over time: MNC vs Local", labels=LABELS)
            note = ("Each line is the yearly average for one group. Note: MARICO, BERGERPBL, RENATA, "
                    "OLYMPIC and WALTONHIL have data from 2022 only, so 2021 averages use fewer firms.")
        fig.update_xaxes(dtick=1)
        show(fig, note, height=420)


# ---------------------------------------------------------------------------
# Tab 3: Capital structure
# ---------------------------------------------------------------------------
with tab["Capital structure"]:
    st.markdown("<div class='rq-line'>RQ3: Is higher debt linked to lower firm value?</div>",
                unsafe_allow_html=True)

    sc = d.dropna(subset=["debt_to_equity", "tobins_q", "total_assets_mn"])
    trend_ok = len(sc) >= 3 and sc["debt_to_equity"].nunique() > 1
    fig = px.scatter(sc, x="debt_to_equity", y="tobins_q", color="ownership_type",
                     size="total_assets_mn", size_max=40, hover_data=["firm_code", "year"],
                     color_discrete_map=GROUP_COLOURS,
                     trendline="ols" if trend_ok else None, trendline_scope="overall",
                     trendline_color_override="#444444",
                     title="Debt-to-equity vs Tobin's Q", labels=LABELS)
    note = "Each bubble is one firm-year; bigger bubbles are larger firms."
    if trend_ok:
        r = safe_corr(sc["debt_to_equity"], sc["tobins_q"])
        if not np.isnan(r):
            direction = "falls" if r < 0 else "rises"
            note += (f" The grey line is the overall trend: firm value {direction} as debt increases "
                     f"(correlation = <b>{r:.2f}</b>).")
        note += (" No firm in the sample has a debt-to-equity ratio above 1.5, so a high-debt tipping point "
                 "cannot be observed.")
    show(fig, note, height=460)

    fig = px.box(d, x="industry", y="debt_to_equity", color="ownership_type", points="all",
                 hover_data=["firm_code", "year"], color_discrete_map=GROUP_COLOURS,
                 title="Debt-to-equity by industry", labels=LABELS)
    show(fig, "The box shows the middle 50% of values and the line inside is the median; dots are individual "
              "firm-years. Industries with taller boxes vary more in how much debt they use.")


# ---------------------------------------------------------------------------
# Tab 4: Ownership
# ---------------------------------------------------------------------------
with tab["Ownership"]:
    st.markdown("<div class='rq-line'>RQ1: Does ownership structure relate to firm value?</div>",
                unsafe_allow_html=True)

    own_cols = {"sponsor_director_pct_2026": "Sponsor/director", "institute_pct_2026": "Institutions",
                "foreign_pct_2026": "Foreign investors", "public_pct_2026": "General public"}
    om = (d.groupby("firm_code")[list(own_cols)].first().dropna(how="all")
            .rename(columns=own_cols).reset_index())
    if om.empty:
        st.info("No ownership data is available for the selected firms.")
    else:
        om = om.sort_values("Sponsor/director")
        om_long = om.melt(id_vars="firm_code", var_name="Holder", value_name="Share (%)")
        fig = px.bar(om_long, x="Share (%)", y="firm_code", color="Holder", orientation="h",
                     color_discrete_sequence=OWNERSHIP_COLOURS,
                     title="Ownership mix by firm", labels={"firm_code": "Firm"})
        fig.update_layout(barmode="stack")
        show(fig, "Each bar adds up to about 100% of the company's shares. Ownership is a 2026 snapshot "
                  "applied to all years. LHBL is missing because its shareholding data could not be retrieved.",
             height=450)

    sc = d.dropna(subset=["sponsor_director_pct_2026", "tobins_q"])
    r = safe_corr(sc["sponsor_director_pct_2026"], sc["tobins_q"]) if len(sc) else np.nan
    if len(sc) >= 3 and not np.isnan(r):
        fig = px.scatter(sc, x="sponsor_director_pct_2026", y="tobins_q", color="ownership_type",
                         hover_data=["firm_code", "year"], color_discrete_map=GROUP_COLOURS,
                         trendline="ols", trendline_scope="overall", trendline_color_override="#444444",
                         title="Sponsor/director ownership vs Tobin's Q", labels=LABELS)
        show(fig, f"Each dot is one firm-year. The correlation between ownership concentration and "
                  f"Tobin's Q is <b>{r:.2f}</b> (positive means more concentrated ownership goes with higher value). Most high-ownership firms are MNCs, so this partly "
                  f"reflects the MNC effect rather than ownership alone.")
    else:
        st.info("Select firms with different ownership levels to see the ownership vs Tobin's Q chart.")


# ---------------------------------------------------------------------------
# Tab 5: Macro context
# ---------------------------------------------------------------------------
with tab["Macro context"]:
    st.markdown("<div class='rq-line'>RQ4: What was the economic environment during the study period?</div>",
                unsafe_allow_html=True)

    macro_cols = {"gdp_growth_pct": "GDP growth", "inflation_pct": "Inflation",
                  "lending_interest_rate_pct": "Lending interest rate", "unemployment_pct": "Unemployment"}
    macro = (df[df["year"].between(years[0], years[1])]
               .groupby("year")[list(macro_cols)].first().rename(columns=macro_cols).reset_index())
    macro_long = macro.melt(id_vars="year", var_name="Indicator", value_name="Percent")
    fig = px.line(macro_long, x="year", y="Percent", color="Indicator", markers=True,
                  title="Bangladesh macroeconomic indicators (%)", labels={"year": "Year"},
                  color_discrete_sequence=["#1F4E79", "#C55A11", "#6A8E3A", "#7F7F7F"])
    fig.update_xaxes(dtick=1)
    show(fig, "Source: World Bank. Inflation rose to over 10% in 2024 while GDP growth slowed to about 3.5% "
              "in 2025, a tougher environment that coincides with weaker profits for several firms.",
         height=420)


# ---------------------------------------------------------------------------
# Tab 6: Governance preview (synthetic example data only)
# ---------------------------------------------------------------------------
if synthetic_available:
    with tab["Governance preview (example)"]:
        st.warning("**Example only – synthetic data, not real findings.** These charts use made-up practice "
                   "data to show what the governance analysis will look like once real board and audit-committee "
                   "data are collected from annual reports. Do not cite these numbers.")
        s = load_synthetic()

        c1, c2 = st.columns(2)
        with c1:
            gb = s.groupby("sector")[["board_size", "board_independence_pct"]].mean().reset_index()
            gb_long = gb.melt(id_vars="sector", var_name="measure", value_name="value")
            gb_long["measure"] = gb_long["measure"].map(
                {"board_size": "Board size (members)", "board_independence_pct": "Board independence (%)"})
            fig = px.bar(gb_long, x="sector", y="value", color="measure", barmode="group", text_auto=".1f",
                         title="Board size and independence by sector (example)",
                         labels={"sector": "Sector", "value": "Average", "measure": ""},
                         color_discrete_sequence=["#7F7F7F", "#BFBFBF"])
            show(fig, "Example: average board size and the share of independent directors in each sector.")
        with c2:
            fig = px.scatter(s, x="board_independence_pct", y="tobins_q", color="sector",
                             trendline="ols", trendline_scope="overall", trendline_color_override="#444444",
                             title="Board independence vs Tobin's Q (example)",
                             labels={"board_independence_pct": "Board independence (%)",
                                     "tobins_q": "Tobin's Q", "sector": "Sector"},
                             color_discrete_sequence=["#7F7F7F", "#A6A6A6", "#595959"])
            show(fig, "Example: with real data, this chart will show whether more independent boards "
                      "go with higher firm value.")

        aud = s.groupby("auditor")["roa_pct"].mean().reset_index()
        fig = px.bar(aud, x="auditor", y="roa_pct", text_auto=".1f",
                     title="Average ROA: Big 4 vs non-Big 4 auditor (example)",
                     labels={"auditor": "", "roa_pct": "ROA (%)"}, color_discrete_sequence=["#8C8C8C"])
        show(fig, "Example: compares profitability of firms audited by a Big 4 firm with the rest.")


# ---------------------------------------------------------------------------
# Tab 7: Data
# ---------------------------------------------------------------------------
with tab["Data"]:
    st.markdown("<div class='rq-line'>The filtered real data behind every chart.</div>", unsafe_allow_html=True)
    show_cols = ["firm_code", "firm_name", "ownership_type", "industry", "year", "roa_pct", "tobins_q",
                 "debt_to_equity", "leverage_liab_to_assets", "firm_size_ln_assets", "eps",
                 "total_assets_mn", "sponsor_director_pct_2026"]
    show_cols = [c for c in show_cols if c in d.columns]
    table = d[show_cols].rename(columns={**LABELS, "firm_name": "Firm name"})
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button("Download filtered data (CSV)", d.to_csv(index=False),
                       "dse_filtered_data.csv", "text/csv")

st.markdown("---")
st.caption("Sources: stockanalysis.com (S&P Global Market Intelligence), AmarStock, World Bank. "
           "Year = calendar year in which each firm's fiscal year ends. Ownership is a 2026 snapshot.")
