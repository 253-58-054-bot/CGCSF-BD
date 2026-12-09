"""
Corporate Governance, Capital Structure, and Firm Performance in Bangladesh
Interactive Streamlit dashboard (light theme, high-contrast).

Files needed in the same folder:
  - dse_panel_clean.csv                              (real data, required)
  - SYNTHETIC_practice_panel_2014-2025_60_rows.csv   (made-up example data, optional)
  - .streamlit/config.toml                           (light theme)
"""

import os

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Page setup and styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Governance & Firm Performance | DSE Bangladesh",
    page_icon="📊",
    layout="wide",
)

# Colours. Every colour below has at least 3:1 contrast against white, and the
# four-colour set was checked for colour-blind separation.
MNC_COLOUR = "#1F4E79"    # deep blue   (8.7:1 on white)
LOCAL_COLOUR = "#C55A11"  # burnt orange (4.3:1 on white)
GROUP_COLOURS = {"MNC": MNC_COLOUR, "Local": LOCAL_COLOUR}
FOUR_COLOURS = ["#1F4E79", "#C55A11", "#2A9D8F", "#6A4CE2"]  # blue, orange, teal, violet
EXAMPLE_GREYS = ["#3F3F3F", "#8C8C8C"]                        # synthetic-data charts
EXAMPLE_GREYS_3 = ["#262626", "#5E5E5E", "#8C8C8C"]
DIVERGING = [[0.0, LOCAL_COLOUR], [0.5, "#F0F0F0"], [1.0, MNC_COLOUR]]  # -1 orange, 0 grey, +1 blue
SEQUENTIAL = [[0.0, "#DCE6F1"], [1.0, MNC_COLOUR]]

TEXT = "#1A1A1A"
TEXT_2 = "#3A3A3A"   # secondary text (10.9:1 on the page background)
GRID = "#D9D9D9"
AXIS = "#7A7A7A"

st.markdown(
    f"""
    <style>
    .stApp {{ background-color: #FAF9F6; }}
    .block-container {{ padding-top: 2rem; max-width: 1300px; }}
    h1, h2, h3, h4 {{ color: {TEXT}; }}
    div[data-testid="stMetric"] {{
        background: #FFFFFF; border: 1px solid #BFBFBF; border-radius: 12px;
        padding: 14px 16px;
    }}
    div[data-testid="stMetricLabel"] p {{ color: {TEXT_2}; font-size: 0.9rem; font-weight: 600; }}
    div[data-testid="stMetricValue"] {{ color: {TEXT}; }}
    div[data-testid="stMetricDelta"], div[data-testid="stMetricDelta"] div {{ color: {TEXT_2} !important; }}
    div[data-testid="stMetricDelta"] svg {{ fill: {TEXT_2} !important; }}
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{
        color: {TEXT_2} !important; opacity: 1 !important; }}
    div[data-testid="stPlotlyChart"] {{
        background: #FFFFFF; border: 1px solid #BFBFBF; border-radius: 12px; padding: 6px;
    }}
    button[data-baseweb="tab"] p, [data-testid="stTab"] p {{ color: {TEXT_2}; font-weight: 600; }}
    button[data-baseweb="tab"][aria-selected="true"] p,
    [data-testid="stTab"][aria-selected="true"] p {{ color: {MNC_COLOUR}; }}
    .rq-line {{ color: {TEXT_2}; font-style: italic; font-size: 1.02rem; margin-bottom: 0.6rem; }}
    .chart-note {{ color: {TEXT_2}; font-size: 0.95rem; line-height: 1.45; margin: -0.3rem 0 1.4rem 0.2rem; }}
    section[data-testid="stSidebar"] {{ background-color: #FFFFFF; border-right: 1px solid #BFBFBF; }}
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
def style(fig, height=400, legend_below=False):
    fig.update_layout(
        template="plotly_white", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=95, b=10),
        font=dict(color=TEXT, size=13), title_font=dict(size=16, color=TEXT),
        legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0,
                    font=dict(color=TEXT)),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color=TEXT, bordercolor=AXIS),
        bargap=0.25,
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=AXIS, showline=True, tickfont=dict(color=TEXT_2),
                     title_font=dict(color=TEXT_2), zerolinecolor=AXIS)
    fig.update_yaxes(gridcolor=GRID, linecolor=AXIS, showline=True, tickfont=dict(color=TEXT_2),
                     title_font=dict(color=TEXT_2), zerolinecolor=AXIS)
    fig.for_each_annotation(lambda a: a.update(font=dict(color=TEXT, size=13)))
    if legend_below or len(fig.layout.annotations):  # small multiples: panel titles sit on top, so the legend goes below
        fig.update_layout(legend=dict(yanchor="top", y=-0.16), margin=dict(t=70, b=60))
    # Value labels sit outside the bars in dark text, never on top of a coloured fill.
    # A thin white outline separates neighbouring bars and stacked segments.
    for tr in fig.data:
        if tr.type == "bar":
            tr.update(marker_line_color="#FFFFFF", marker_line_width=1.5)
            if tr.texttemplate or tr.text is not None:
                if fig.layout.barmode != "stack":
                    tr.update(textposition="outside", cliponaxis=False, textfont=dict(color=TEXT))
        elif tr.type == "scatter" and tr.mode and "markers" in tr.mode:
            tr.update(marker_line_color="#FFFFFF", marker_line_width=1)
    return fig


def show(fig, note, height=400, legend_below=False):
    st.plotly_chart(style(fig, height, legend_below), width="stretch")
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

metric_label = st.sidebar.selectbox("Metric for ranking, heatmap and trend charts", list(METRICS.keys()))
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
    "**Research question:** Do ownership concentration and leverage explain differences in profitability (ROA) "
    "and market value (Tobin's Q) between MNC and local firms listed on the Dhaka Stock Exchange (DSE), 2021–2025?  \n"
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
        "- **Correlation (r)**: runs from −1 to +1. Near 0 means no straight-line relationship; "
        "with only 11 firms, treat anything below about 0.3 in size as weak.\n"
        "- **MNC**: a multinational subsidiary listed on the DSE. **Local**: a Bangladeshi-owned firm."
    )

if d.empty:
    st.info("No data matches these filters. Select at least one industry and one firm in the sidebar.")
    st.stop()

tab_names = ["Overview", "Performance", "Capital structure", "Ownership", "Firm profile", "Macro context"]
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
        comp = (d.groupby("industry")["firm_code"].nunique().reset_index(name="Firms")
                  .sort_values("Firms"))
        fig = px.bar(comp, x="Firms", y="industry", orientation="h", text="Firms",
                     title="Sample composition by industry", labels=LABELS,
                     color_discrete_sequence=[MNC_COLOUR])
        fig.update_xaxes(dtick=1)
        top = comp.iloc[-1]
        show(fig, f"Each bar is the number of firms in an industry. The largest group is "
                  f"<b>{top['industry']}</b> with {top['Firms']} firm(s).")
    with c2:
        comp2 = d.groupby("ownership_type")["firm_code"].nunique().reset_index(name="Firms")
        fig = px.bar(comp2, x="ownership_type", y="Firms", color="ownership_type", text="Firms",
                     color_discrete_map=GROUP_COLOURS, title="Number of firms by ownership type",
                     labels=LABELS)
        fig.update_layout(showlegend=False)
        show(fig, "The sample mixes multinational subsidiaries and local firms, so the two groups can be "
                  "compared throughout the dashboard.")

    # NEW: correlation matrix
    corr_cols = ["tobins_q", "roa_pct", "debt_to_equity", "leverage_liab_to_assets",
                 "firm_size_ln_assets", "eps"]
    cm = d[corr_cols].corr().rename(index=LABELS, columns=LABELS)
    if cm.notna().sum().sum() > len(corr_cols):
        fig = px.imshow(cm, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale=DIVERGING,
                        aspect="auto", title="How the key measures move together (correlation)")
        fig.update_traces(textfont=dict(size=13))
        fig.update_layout(coloraxis_colorbar=dict(title="r", tickfont=dict(color=TEXT_2)))
        fig.update_xaxes(showline=False, side="bottom")
        fig.update_yaxes(showline=False)
        show(fig, "Each cell is the correlation between two measures across the selected firm-years. "
                  "Blue means they rise together, orange means one falls as the other rises, and grey means "
                  "little relationship. With this few firms, read these as patterns to look into, not proof.",
             height=470)


# ---------------------------------------------------------------------------
# Tab 2: Performance
# ---------------------------------------------------------------------------
with tab["Performance"]:
    st.markdown("<div class='rq-line'>RQ1: How does firm performance differ between MNCs and local firms?</div>",
                unsafe_allow_html=True)

    # ROA and Tobin's Q are in different units, so each gets its own chart and axis.
    perf = (d.groupby("ownership_type")[["roa_pct", "tobins_q"]].mean()
              .reindex(["MNC", "Local"]).dropna(how="all").reset_index())
    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(perf, x="ownership_type", y="roa_pct", color="ownership_type", text_auto=".1f",
                     color_discrete_map=GROUP_COLOURS, title="Average ROA (%): MNC vs Local", labels=LABELS)
        fig.update_layout(showlegend=False)
        show(fig, "Taller bars mean more profit per taka of assets.", height=360)
    with c2:
        fig = px.bar(perf, x="ownership_type", y="tobins_q", color="ownership_type", text_auto=".2f",
                     color_discrete_map=GROUP_COLOURS, title="Average Tobin's Q: MNC vs Local", labels=LABELS)
        fig.update_layout(showlegend=False)
        show(fig, "Taller bars mean investors value the firm more highly relative to its assets.", height=360)
    m_roa, l_roa = group_mean(d, "roa_pct", "MNC"), group_mean(d, "roa_pct", "Local")
    m_q, l_q = group_mean(d, "tobins_q", "MNC"), group_mean(d, "tobins_q", "Local")
    if not any(np.isnan([m_roa, l_roa, m_q, l_q])):
        st.markdown(f"<div class='chart-note'>In this selection, MNCs average an ROA of <b>{m_roa:.1f}%</b> "
                    f"against <b>{l_roa:.1f}%</b> for local firms, and a Tobin's Q of <b>{m_q:.2f}</b> against "
                    f"<b>{l_q:.2f}</b>.</div>", unsafe_allow_html=True)

    # NEW: distributions, so outliers are visible behind the averages
    dist = d.melt(id_vars=["firm_code", "year", "ownership_type"], value_vars=["roa_pct", "tobins_q"],
                  var_name="measure", value_name="value").dropna()
    dist["measure"] = dist["measure"].map(LABELS)
    fig = px.box(dist, x="ownership_type", y="value", color="ownership_type", facet_col="measure",
                 points="all", hover_data=["firm_code", "year"], color_discrete_map=GROUP_COLOURS,
                 category_orders={"ownership_type": ["MNC", "Local"]},
                 title="Spread of ROA and Tobin's Q: MNC vs Local", labels={**LABELS, "value": ""})
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_layout(showlegend=False)
    show(fig, "Each dot is one firm-year; the box covers the middle half of values and the line inside is the "
              "median. Averages can be pulled up by a few very high values (for example MARICO's ROA above 40% "
              "and Unilever's Q above 8), so compare the medians as well as the bars above.", height=430)

    c1, c2 = st.columns(2)
    with c1:
        rank = (d.groupby(["firm_code", "ownership_type"])[metric].mean()
                  .reset_index().dropna().sort_values(metric))
        fig = px.bar(rank, x=metric, y="firm_code", color="ownership_type", orientation="h",
                     color_discrete_map=GROUP_COLOURS, text_auto=".2f",
                     title=f"Firms ranked by average {metric_label}", labels=LABELS)
        fig.update_yaxes(categoryorder="total ascending")
        if len(rank):
            lo, hi = min(0, rank[metric].min()), max(0, rank[metric].max())
            fig.update_xaxes(range=[lo * 1.18, hi * 1.18 if hi > 0 else 0.1])
        best = rank.iloc[-1] if len(rank) else None
        show(fig, f"Each bar is a firm's average over the selected years. The highest is "
                  f"<b>{best['firm_code']}</b> ({best[metric]:.2f})." if best is not None else
                  "Each bar is a firm's average over the selected years.", height=450)
    with c2:
        by_firm = st.checkbox("Show individual firms instead of group averages", value=False)
        if by_firm:
            fig = px.line(d.sort_values("year"), x="year", y=metric, color="firm_code", markers=True,
                          line_dash="ownership_type", title=f"{metric_label} over time, by firm",
                          labels=LABELS)
            note = ("Each line is one firm (solid = MNC, dashed = Local); hover to see which. "
                    "Untick the box to return to the MNC vs Local averages.")
        else:
            trend = d.groupby(["year", "ownership_type"])[metric].mean().reset_index()
            fig = px.line(trend, x="year", y=metric, color="ownership_type", markers=True,
                          color_discrete_map=GROUP_COLOURS,
                          title=f"Average {metric_label} over time: MNC vs Local", labels=LABELS)
            fig.update_traces(line_width=2.5, marker_size=9)
            note = ("Each line is the yearly average for one group. Note: MARICO, BERGERPBL, RENATA, "
                    "OLYMPIC and WALTONHIL have data from 2022 only, so 2021 averages use fewer firms.")
        fig.update_xaxes(dtick=1)
        show(fig, note, height=450)

    # NEW: firm x year heatmap of the chosen metric
    hm = d.pivot_table(index="firm_code", columns="year", values=metric)
    if not hm.empty:
        hm = hm.loc[hm.mean(axis=1).sort_values().index]
        fig = px.imshow(hm, text_auto=".2f", aspect="auto", color_continuous_scale=SEQUENTIAL,
                        title=f"{metric_label} by firm and year", labels={"x": "Year", "y": "Firm",
                                                                         "color": metric_label})
        fig.update_xaxes(dtick=1, showline=False, side="bottom")
        fig.update_yaxes(showline=False)
        show(fig, "Darker cells mean higher values. Read across a row to follow one firm over time, or down a "
                  "column to compare firms in the same year. Blank cells are years with no data.",
             height=max(320, 38 * len(hm) + 120))

    # NEW: profitability vs market value
    pv = d.groupby(["firm_code", "ownership_type"])[["roa_pct", "tobins_q"]].mean().dropna().reset_index()
    if len(pv) >= 2:
        fig = px.scatter(pv, x="roa_pct", y="tobins_q", color="ownership_type", text="firm_code",
                         color_discrete_map=GROUP_COLOURS, title="Do more profitable firms get a higher market value?",
                         labels=LABELS)
        fig.update_traces(textposition="top center", marker_size=13, textfont=dict(color=TEXT, size=12))
        r = safe_corr(pv["roa_pct"], pv["tobins_q"])
        show(fig, "Each dot is one firm's average over the selected years. Firms towards the top right are "
                  "both profitable and highly valued by investors."
                  + (f" Correlation across firms = <b>{r:.2f}</b>." if not np.isnan(r) else ""), height=460)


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
                     trendline_color_override="#262626",
                     title="Debt-to-equity vs Tobin's Q", labels=LABELS)
    fig.update_traces(marker_opacity=0.8, selector=dict(mode="markers"))
    note = "Each bubble is one firm-year; bigger bubbles are larger firms."
    if trend_ok:
        r = safe_corr(sc["debt_to_equity"], sc["tobins_q"])
        if not np.isnan(r):
            direction = "falls" if r < 0 else "rises"
            note += (f" The dark line is the overall trend: firm value {direction} as debt increases "
                     f"(correlation = <b>{r:.2f}</b>).")
        note += (" No firm in the sample has a debt-to-equity ratio above 1.5, so a high-debt tipping point "
                 "cannot be observed.")
    show(fig, note, height=460)

    c1, c2 = st.columns(2)
    with c1:
        # NEW: leverage over time
        lev = d.groupby(["year", "ownership_type"])["leverage_liab_to_assets"].mean().reset_index()
        fig = px.line(lev, x="year", y="leverage_liab_to_assets", color="ownership_type", markers=True,
                      color_discrete_map=GROUP_COLOURS, title="Average liabilities-to-assets over time",
                      labels=LABELS)
        fig.update_traces(line_width=2.5, marker_size=9)
        fig.update_xaxes(dtick=1)
        show(fig, "Share of assets financed by liabilities of any kind (not just borrowing). "
                  "0.5 means half the assets are financed by liabilities.", height=400)
    with c2:
        # NEW: debt vs profitability
        dr = d.dropna(subset=["debt_to_equity", "roa_pct"])
        ok = len(dr) >= 3 and dr["debt_to_equity"].nunique() > 1
        fig = px.scatter(dr, x="debt_to_equity", y="roa_pct", color="ownership_type",
                         hover_data=["firm_code", "year"], color_discrete_map=GROUP_COLOURS,
                         trendline="ols" if ok else None, trendline_scope="overall",
                         trendline_color_override="#262626",
                         title="Debt-to-equity vs ROA", labels=LABELS)
        fig.update_traces(marker_size=10, selector=dict(mode="markers"))
        r = safe_corr(dr["debt_to_equity"], dr["roa_pct"]) if ok else np.nan
        show(fig, "Each dot is one firm-year. This checks whether firms that borrow more earn less on their "
                  "assets." + (f" Correlation = <b>{r:.2f}</b>." if not np.isnan(r) else ""), height=400)

    fig = px.box(d, x="industry", y="debt_to_equity", color="ownership_type", points="all",
                 hover_data=["firm_code", "year"], color_discrete_map=GROUP_COLOURS,
                 title="Debt-to-equity by industry", labels=LABELS)
    show(fig, "The box shows the middle 50% of values and the line inside is the median; dots are individual "
              "firm-years. Industries with taller boxes vary more in how much debt they use.")


# ---------------------------------------------------------------------------
# Tab 4: Ownership
# ---------------------------------------------------------------------------
with tab["Ownership"]:
    st.markdown("<div class='rq-line'>RQ2: Is ownership concentration associated with firm value?</div>",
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
                     color_discrete_sequence=FOUR_COLOURS,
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
                         trendline="ols", trendline_scope="overall", trendline_color_override="#262626",
                         title="Sponsor/director ownership vs Tobin's Q", labels=LABELS)
        fig.update_traces(marker_size=10, selector=dict(mode="markers"))
        show(fig, f"Each dot is one firm-year. The correlation between ownership concentration and "
                  f"Tobin's Q is <b>{r:.2f}</b> (positive means more concentrated ownership goes with higher value). "
                  f"Most high-ownership firms are MNCs, so this partly reflects the MNC effect rather than "
                  f"ownership alone.")
    else:
        st.info("Select firms with different ownership levels to see the ownership vs Tobin's Q chart.")

    # NEW: public float vs value
    pf = (d.groupby(["firm_code", "ownership_type"])[["public_pct_2026", "roa_pct"]].mean()
            .dropna().reset_index())
    if len(pf) >= 2:
        fig = px.scatter(pf, x="public_pct_2026", y="roa_pct", color="ownership_type", text="firm_code",
                         color_discrete_map=GROUP_COLOURS, title="General-public shareholding vs ROA (firm averages)",
                         labels={**LABELS, "public_pct_2026": "General public ownership (%)"})
        fig.update_traces(textposition="top center", marker_size=13, textfont=dict(color=TEXT, size=12))
        show(fig, "One dot per firm. Firms on the right have more shares in the hands of ordinary investors "
                  "(a larger free float); this shows whether that goes with higher or lower profitability.",
             height=440)


# ---------------------------------------------------------------------------
# Tab 5: Firm profile (NEW)
# ---------------------------------------------------------------------------
with tab["Firm profile"]:
    st.markdown("<div class='rq-line'>Look at one firm in detail and compare it with the rest of the selection.</div>",
                unsafe_allow_html=True)
    firm_list = sorted(d["firm_code"].unique())
    pick = st.selectbox("Firm", firm_list, format_func=lambda c: f"{c} – {d.loc[d.firm_code == c, 'firm_name'].iloc[0]}")
    f = d[d["firm_code"] == pick].sort_values("year")
    rest = d[d["firm_code"] != pick]

    info = f.iloc[0]
    st.markdown(f"**{info['firm_name']}** · {info['ownership_type']} · {info['industry']} · "
                f"fiscal year ends in {info['fiscal_year_end_month']}")

    k1, k2, k3, k4 = st.columns(4)
    for box, col, lab, dig, unit in [(k1, "roa_pct", "Average ROA", 1, "%"), (k2, "tobins_q", "Average Tobin's Q", 2, ""),
                                     (k3, "debt_to_equity", "Average debt-to-equity", 2, ""),
                                     (k4, "eps", "Average EPS (BDT)", 2, "")]:
        fv, rv = f[col].mean(), rest[col].median()
        box.metric(lab, fmt(fv, dig, unit),
                   delta=None if pd.isna(rv) or pd.isna(fv) else f"{fv - rv:+.{dig}f}{unit} vs median of others",
                   delta_color="off")

    prof_cols = ["roa_pct", "tobins_q", "debt_to_equity", "eps"]
    fl = f.melt(id_vars="year", value_vars=prof_cols, var_name="measure", value_name="value")
    fl["series"] = pick
    med = rest.groupby("year")[prof_cols].median().reset_index().melt(
        id_vars="year", var_name="measure", value_name="value")
    med["series"] = "Median of other selected firms"
    both = pd.concat([fl, med])
    both["measure"] = both["measure"].map(LABELS)
    fig = px.line(both, x="year", y="value", color="series", facet_col="measure", facet_col_wrap=2,
                  markers=True, line_dash="series",
                  color_discrete_map={pick: GROUP_COLOURS.get(info["ownership_type"], MNC_COLOUR),
                                      "Median of other selected firms": "#5E5E5E"},
                  line_dash_map={pick: "solid", "Median of other selected firms": "dot"},
                  title=f"{pick} over time compared with the other selected firms",
                  labels={"value": "", "year": "Year", "measure": ""},
                  facet_row_spacing=0.14, facet_col_spacing=0.08)
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.update_xaxes(dtick=1)
    fig.update_traces(line_width=2.5, marker_size=8)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    show(fig, "Solid line = the chosen firm; dotted grey line = the median of the other firms in your sidebar "
              "selection. Each small chart has its own scale.", height=560)


# ---------------------------------------------------------------------------
# Tab 6: Macro context
# ---------------------------------------------------------------------------
with tab["Macro context"]:
    st.markdown("<div class='rq-line'>RQ4: What was the economic environment during the study period?</div>",
                unsafe_allow_html=True)

    macro_cols = {"gdp_growth_pct": "GDP growth", "inflation_pct": "Inflation",
                  "lending_interest_rate_pct": "Lending interest rate", "unemployment_pct": "Unemployment"}
    macro = (df[df["year"].between(years[0], years[1])]
               .groupby("year")[list(macro_cols)].first().rename(columns=macro_cols).reset_index())
    macro_long = macro.melt(id_vars="year", var_name="Indicator", value_name="Percent")
    fig = px.line(macro_long, x="year", y="Percent", color="Indicator", markers=True, symbol="Indicator",
                  title="Bangladesh macroeconomic indicators (%)", labels={"year": "Year"},
                  color_discrete_sequence=FOUR_COLOURS)
    fig.update_traces(line_width=2.5, marker_size=9)
    fig.update_xaxes(dtick=1)
    show(fig, "Source: World Bank. Inflation rose to over 10% in 2024 while GDP growth slowed to about 3.5% "
              "in 2025, a tougher environment that coincides with weaker profits for several firms.",
         height=420)

    # NEW: firm results next to the macro backdrop (separate panels, no shared axis)
    yr = d.groupby("year")[["roa_pct", "tobins_q"]].median().reset_index()
    yr = yr.merge(macro[["year", "Inflation", "Lending interest rate"]], on="year", how="left")
    yl = yr.melt(id_vars="year", var_name="measure", value_name="value")
    yl["measure"] = yl["measure"].replace({"roa_pct": "Median ROA (%) of selected firms",
                                           "tobins_q": "Median Tobin's Q of selected firms",
                                           "Inflation": "Inflation (%)",
                                           "Lending interest rate": "Lending interest rate (%)"})
    fig = px.line(yl, x="year", y="value", facet_col="measure", facet_col_wrap=2, markers=True,
                  color_discrete_sequence=[MNC_COLOUR], labels={"value": "", "year": "Year"},
                  title="Firm results and the economy, year by year",
                  facet_row_spacing=0.16, facet_col_spacing=0.08)
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.update_xaxes(dtick=1)
    fig.update_traces(line_width=2.5, marker_size=8)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    show(fig, "Each small chart has its own scale. Line them up by year to see whether firm results weakened "
              "as inflation and borrowing costs rose. Medians are used so one unusual firm doesn't drive the line. "
              "With five years, this shows timing only, not cause.", height=520)


# ---------------------------------------------------------------------------
# Tab 7: Governance preview (synthetic example data only)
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
                         color_discrete_sequence=EXAMPLE_GREYS)
            show(fig, "Example: average board size and the share of independent directors in each sector.")
        with c2:
            fig = px.scatter(s, x="board_independence_pct", y="tobins_q", color="sector", symbol="sector",
                             trendline="ols", trendline_scope="overall", trendline_color_override="#262626",
                             title="Board independence vs Tobin's Q (example)",
                             labels={"board_independence_pct": "Board independence (%)",
                                     "tobins_q": "Tobin's Q", "sector": "Sector"},
                             color_discrete_sequence=EXAMPLE_GREYS_3)
            fig.update_traces(marker_size=9, selector=dict(mode="markers"))
            show(fig, "Example: with real data, this chart will show whether more independent boards "
                      "go with higher firm value.", legend_below=True)

        aud = s.groupby("auditor")["roa_pct"].mean().reset_index()
        fig = px.bar(aud, x="auditor", y="roa_pct", text_auto=".1f",
                     title="Average ROA: Big 4 vs non-Big 4 auditor (example)",
                     labels={"auditor": "", "roa_pct": "ROA (%)"}, color_discrete_sequence=[EXAMPLE_GREYS[0]])
        show(fig, "Example: compares profitability of firms audited by a Big 4 firm with the rest.")


# ---------------------------------------------------------------------------
# Tab 8: Data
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
