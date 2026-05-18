"""
app.py — WeRize Partner Performance Program
============================================
Streamlit dashboard presenting solutions to both parts of the case study.

Run locally:
    streamlit run app.py

Dataset required:
    partner_data.xlsx  (in the same directory)
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from data_processor import (
    BenefitProgram,
    QualityModel,
    load_data,
    TIER_CONFIG,
    DAY_MULTIPLIER,
    QUALITY_WEIGHTS,
    POINT_VALUE_RS,
    QUALITY_THRESHOLD_PERCENTILE,
)

# ──────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="WeRize | Partner Performance Program",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────────────
# THEME / CUSTOM CSS  (minimal — keeps Streamlit native feel)
# ──────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* tighten metric cards */
[data-testid="metric-container"] {
    background: #1e2433;
    border: 1px solid #2d3550;
    border-radius: 10px;
    padding: 16px 20px;
}
/* section divider */
.section-rule {
    border: none;
    border-top: 1px solid #2d3550;
    margin: 32px 0 24px;
}
/* callout boxes */
.callout-info  { background:#1a2744; border-left:4px solid #4b8ef5;
                 padding:14px 18px; border-radius:6px; margin:12px 0; font-size:14px; }
.callout-ok    { background:#0f2e1e; border-left:4px solid #27ae60;
                 padding:14px 18px; border-radius:6px; margin:12px 0; font-size:14px; }
.callout-warn  { background:#2b1f0e; border-left:4px solid #e67e22;
                 padding:14px 18px; border-radius:6px; margin:12px 0; font-size:14px; }
/* code-like inline spans */
code { background:#1e2433; padding:2px 6px; border-radius:4px; font-size:13px; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# COLOUR PALETTE  (consistent across all charts)
# ──────────────────────────────────────────────────────────────────────────────

TIER_COLORS = {
    "No Points": "#4a5568",
    "Bronze":    "#cd7f32",
    "Silver":    "#a8b2c0",
    "Gold":      "#f0c040",
    "Platinum":  "#8b7cf6",
}
BRAND_ORANGE = "#e8663d"
BRAND_GREEN  = "#27ae60"
BRAND_BLUE   = "#4b8ef5"
CHART_BG     = "rgba(0,0,0,0)"
CHART_PAPER  = "rgba(0,0,0,0)"

def _fig_defaults(fig):
    """Apply consistent dark theme to any plotly figure."""
    fig.update_layout(
        paper_bgcolor=CHART_PAPER,
        plot_bgcolor=CHART_BG,
        font=dict(color="#c8d0e0", family="DM Sans, sans-serif", size=12),
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
    )
    fig.update_xaxes(gridcolor="#1e2a3a", linecolor="#2d3550")
    fig.update_yaxes(gridcolor="#1e2a3a", linecolor="#2d3550")
    return fig


# ──────────────────────────────────────────────────────────────────────────────
# DATA  (cached so re-runs don't reload Excel)
# ──────────────────────────────────────────────────────────────────────────────

@st.cache_data(show_spinner="Loading partner data…")
def get_data():
    sheet1, sheet2 = load_data("partner_data.xlsx")
    bp = BenefitProgram(sheet1)
    qm = QualityModel(sheet2)
    return bp, qm

bp, qm = get_data()

# ──────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ──────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/8/81/"
        "LinkedIn_icon.svg/72px-LinkedIn_icon.svg.png",
        width=30,
    )
    st.markdown("## WeRize Case Study")
    st.markdown("**Business Analyst — Strategic Initiatives**")
    st.markdown("---")
    page = st.radio(
        "Navigate",
        [
            "🏠  Overview",
            "📦  Part 1 — Benefit Program",
            "🔬  Part 2 — Quality Model",
            "📋  Methodology & Assumptions",
        ],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.caption("Dataset: Jan–Apr 2019 | 36,313 records")
    st.caption("1,524 partners · 422,545 tasks")
    st.caption("Sheet2: 3,553 partner quality records")


# ──────────────────────────────────────────────────────────────────────────────
# HELPER — display a dataframe with clean formatting
# ──────────────────────────────────────────────────────────────────────────────

def show_df(df, **kwargs):
    st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

if page == "🏠  Overview":

    st.title("Partner Performance Program")
    st.markdown(
        "**WeRize Case Study** · Business Analyst — Strategic Initiatives · "
        "Dataset: Jan – Apr 2019"
    )

    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

    # ── Context ──────────────────────────────────────────────────────────────
    with st.expander("📌  Case Study Context & Problem Statement", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
**Part 1 — Benefit Program (Supply Hours Incentive)**

A hyperlocal delivery firm needs to design a **loyalty-points benefit program** that:
- Rewards delivery partners based on their daily *supply hours* (time online)
- Incentivizes availability on high-demand days (Sun & Mon > Fri & Sat > Tue–Thu)
- Encourages *consistent* weekly presence, not just peak-day grinding
- Keeps the Cost-Per-Task (CPT) impact **below ₹0.90**
- Stays **simple enough** for partners earning ₹20–30K/month to understand
            """)
        with col2:
            st.markdown("""
**Part 2 — Partner Quality Model (Retraining Identification)**

The firm needs a **data-driven model** to identify low-performing partners for retraining:
- Build a composite quality score from 10 behavioral metrics
- Define a clear threshold below which partners enter the **retraining bucket**
- Provide a plan of action for repeat offenders
- Back every weight and threshold decision with reasoning from the data
            """)

    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

    # ── Fleet KPIs ───────────────────────────────────────────────────────────
    st.subheader("Fleet Snapshot — Sheet 1 (Benefit Program Data)")
    kpi1 = bp.raw_kpis()
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Partners",    f"{kpi1['total_partners']:,}")
    c2.metric("Total Tasks",       f"{kpi1['total_tasks']:,}")
    c3.metric("Total Records",     f"{kpi1['total_records']:,}")
    c4.metric("Avg Supply Hrs/Day",f"{kpi1['avg_supply_hours']} h")
    c5.metric("Avg Tasks/Day",     f"{kpi1['avg_tasks_per_day']}")
    c6.metric("Platinum Partners", f"{kpi1['pct_platinum']}%")

    st.caption(f"Date range: {kpi1['date_range']}")

    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

    st.subheader("Partner Quality Snapshot — Sheet 2 (Quality Model Data)")
    kpi2 = qm.raw_kpis()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Partners Evaluated", f"{kpi2['total_partners']:,}")
    c2.metric("Retraining Bucket",  f"{kpi2['retraining_count']:,}",
              delta=f"{kpi2['ret_pct']}% of fleet", delta_color="inverse")
    c3.metric("Good Standing",      f"{kpi2['good_count']:,}",
              delta=f"{kpi2['good_pct']}%")
    c4.metric("Avg Quality Score",  f"{kpi2['avg_score']} / 100")
    c5.metric("Retraining Threshold", f"< {kpi2['threshold']}")

    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

    # ── Monthly trend mini-chart ──────────────────────────────────────────────
    st.subheader("Monthly Growth — Tasks & Active Partners")
    trend = bp.monthly_trend()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=trend["MonthLabel"], y=trend["TotalTasks"],
               name="Total Tasks", marker_color=BRAND_ORANGE, opacity=0.85),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=trend["MonthLabel"], y=trend["Partners"],
                   name="Active Partners", mode="lines+markers",
                   line=dict(color=BRAND_BLUE, width=2.5),
                   marker=dict(size=8)),
        secondary_y=True,
    )
    fig.update_yaxes(title_text="Total Tasks", secondary_y=False)
    fig.update_yaxes(title_text="Active Partners", secondary_y=True)
    st.plotly_chart(_fig_defaults(fig), use_container_width=True)

    st.markdown(
        '<div class="callout-ok">✅  Tasks grew <b>+37.8%</b> from Jan to Apr 2019, '
        'demonstrating a fast-scaling fleet. The benefit program must accommodate this '
        'growth without exploding costs.</div>',
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: PART 1 — BENEFIT PROGRAM
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📦  Part 1 — Benefit Program":

    st.title("Part 1 — Benefit Program Design")
    st.markdown(
        "A **supply-hours-based loyalty points system** that rewards availability, "
        "prioritises high-demand days, and encourages weekly consistency — "
        "all while keeping CPT well below ₹0.90."
    )

    # ── 1. Design Principles ──────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("1. Design Principles")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**🎯 Single Metric**\n\nPoints tied only to *supply hours* — one number partners can see live in their app. No confusing formulas for a ₹20–30K/month earning audience.")
    with col2:
        st.info("**📅 Demand-Aligned**\n\nDay-of-week multipliers nudge partners toward high-demand days (Sun/Mon) without mandating availability — preserving partner autonomy.")
    with col3:
        st.info("**🔄 Consistency Rewarded**\n\nWeekly bonus points prevent partners from gaming the system by working only peak days. Steady availability = better service for the firm.")

    # ── 2. Tier Structure ─────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("2. Daily Point Tiers")

    st.markdown(
        "Partners earn **base points per day** based on how many hours they stay online. "
        "Tiers are named (Bronze → Platinum) to create aspirational identity without complexity."
    )

    tier_df = bp.tier_distribution()

    # Styled tier table
    tier_display = tier_df.rename(columns={
        "Tier": "Tier", "HoursRange": "Supply Hours", "BasePoints": "Base Points",
        "Days": "Partner-Days Observed", "Pct": "% of All Records",
    })
    show_df(tier_display)

    # Tier distribution chart
    fig = px.bar(
        tier_df, x="Tier", y="Days",
        color="Tier",
        color_discrete_map=TIER_COLORS,
        text="Pct",
        labels={"Days": "Partner-Days", "Tier": ""},
        title="Distribution of Partner-Days Across Supply Hour Tiers",
    )
    fig.update_traces(texttemplate="%{text}%", textposition="outside")
    st.plotly_chart(_fig_defaults(fig), use_container_width=True)

    st.markdown(
        '<div class="callout-info">ℹ️  <b>30.7%</b> of all partner-days fall in the Platinum tier (10+ hours), '
        'making it the most common — indicating partners are already highly engaged. '
        'The program reinforces and rewards this existing behaviour.</div>',
        unsafe_allow_html=True,
    )

    # ── 3. Day-of-Week Multiplier ─────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("3. Day-of-Week Multiplier")

    st.markdown(
        "Points earned each day are multiplied based on business demand. "
        "Partners see the final points earned in their app — the multiplier is invisible."
    )

    mult_data = pd.DataFrame([
        {"Day": "Sunday",    "Multiplier": 1.5,  "Demand Level": "🔴 Highest", "Example (Gold = 15 pts)": "15 × 1.5 = 22.5 pts"},
        {"Day": "Monday",    "Multiplier": 1.5,  "Demand Level": "🔴 Highest", "Example (Gold = 15 pts)": "15 × 1.5 = 22.5 pts"},
        {"Day": "Friday",    "Multiplier": 1.25, "Demand Level": "🟡 High",    "Example (Gold = 15 pts)": "15 × 1.25 = 18.75 pts"},
        {"Day": "Saturday",  "Multiplier": 1.25, "Demand Level": "🟡 High",    "Example (Gold = 15 pts)": "15 × 1.25 = 18.75 pts"},
        {"Day": "Tuesday",   "Multiplier": 1.0,  "Demand Level": "⚪ Standard","Example (Gold = 15 pts)": "15 × 1.0 = 15 pts"},
        {"Day": "Wednesday", "Multiplier": 1.0,  "Demand Level": "⚪ Standard","Example (Gold = 15 pts)": "15 × 1.0 = 15 pts"},
        {"Day": "Thursday",  "Multiplier": 1.0,  "Demand Level": "⚪ Standard","Example (Gold = 15 pts)": "15 × 1.0 = 15 pts"},
    ])
    show_df(mult_data)

    # Supply hours by day chart
    dow = bp.dow_analysis()
    fig2 = px.bar(
        dow, x="DayOfWeek", y="AvgHours",
        color="Multiplier",
        color_continuous_scale=["#4a5568", "#e8663d"],
        text=dow["AvgHours"].round(2),
        labels={"DayOfWeek": "Day", "AvgHours": "Avg Supply Hours"},
        title="Average Supply Hours by Day of Week (observed data)",
        category_orders={"DayOfWeek": ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]},
    )
    fig2.update_traces(texttemplate="%{text}h", textposition="outside")
    st.plotly_chart(_fig_defaults(fig2), use_container_width=True)

    st.markdown(
        '<div class="callout-info">ℹ️  Average supply hours are <b>relatively uniform</b> across days '
        '(7.7–7.9 h), so the multiplier system targets latent demand differences rather than '
        'correcting observed supply gaps — a proactive incentive design.</div>',
        unsafe_allow_html=True,
    )

    # ── 4. Weekly Consistency Bonus ───────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("4. Weekly Consistency Bonus")

    st.markdown(
        "Partners who remain active for **5 or more days in a calendar week** earn a "
        "bonus added to their weekly total. This discourages cherry-picking high-multiplier days."
    )

    cons_data = pd.DataFrame([
        {"Active Days in Week": "1 – 4 days", "Bonus Points": 0,  "Bonus Value (₹)": "₹0.00", "Label": "—"},
        {"Active Days in Week": "5 days",     "Bonus Points": 15, "Bonus Value (₹)": "₹0.15", "Label": "✅ Consistent Partner"},
        {"Active Days in Week": "6 – 7 days", "Bonus Points": 25, "Bonus Value (₹)": "₹0.25", "Label": "⭐ Star Partner"},
    ])
    show_df(cons_data)

    # ── 5. Full Formula ───────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("5. Full Points Formula")

    st.code("""
# ── DAILY ──────────────────────────────────────────────────────────────────
Daily Points  =  Tier_Base_Points  ×  Day_Multiplier

Tiers:  < 4 h → 0 pts  |  4–6 h → 5 pts  |  6–8 h → 10 pts
        8–10 h → 15 pts |  10+ h → 20 pts

Day multipliers:  Sun/Mon → ×1.5  |  Fri/Sat → ×1.25  |  Tue–Thu → ×1.0

# ── WEEKLY ─────────────────────────────────────────────────────────────────
Weekly Points  =  Σ(Daily Points)  +  Consistency_Bonus

Consistency:  5 active days → +15 pts  |  6–7 active days → +25 pts

# ── MONTHLY PAYOUT ─────────────────────────────────────────────────────────
Payout (₹)  =  Total_Monthly_Points  ×  0.01     # 1 pt = 1 paisa

# ── WORKED EXAMPLE (Gold-tier partner, 6 days active in a week) ────────────
Days:     Mon(×1.5) + Wed(×1.0) + Thu(×1.0) + Fri(×1.25) + Sat(×1.25) + Sun(×1.5)
Points:   22.5 + 15 + 15 + 18.75 + 18.75 + 22.5  +  25 (consistency bonus)
        = 137.5 pts  →  ₹1.38 bonus that week
    """, language="python")

    # ── 6. Budget Summary ─────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("6. Budget Summary — CPT Impact (4 Months)")

    budget = bp.monthly_budget_summary()
    show_df(budget.drop(columns=["Within Limit"]))

    # CPT bar chart
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(
        x=budget["Month"],
        y=budget["CPT Impact (₹)"],
        marker_color=BRAND_GREEN,
        name="CPT Impact",
        text=budget["CPT Impact (₹)"].apply(lambda v: f"₹{v:.4f}"),
        textposition="outside",
    ))
    fig3.add_hline(y=0.90, line_dash="dash", line_color="red",
                   annotation_text="₹0.90 Limit", annotation_position="top right")
    fig3.update_layout(
        title="CPT Impact per Month vs. ₹0.90 Ceiling",
        yaxis_title="₹ per Task",
        yaxis_range=[0, 1.1],
    )
    st.plotly_chart(_fig_defaults(fig3), use_container_width=True)

    st.markdown(
        '<div class="callout-ok">✅  <b>CPT impact averages ₹0.026 per task</b> — just 2.9% of the '
        '₹0.90 ceiling. This creates significant headroom to scale point values upward (up to ~34×) '
        'if behavioural data shows the incentive needs more pull.</div>',
        unsafe_allow_html=True,
    )

    # ── 7. Sample Partner Payouts ─────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("7. Sample Partner Payout — Top 10 Earners")

    sample = bp.partner_level_sample(10)
    sample.columns = [
        "Partner ID", "Avg Daily Hours", "Total Tasks",
        "Days Active", "Total Points", "Payout (₹)", "Avg Tier"
    ]
    sample["Avg Daily Hours"] = sample["Avg Daily Hours"].round(2)
    show_df(sample)

    st.caption(
        "Payout calculated at ₹0.01 per point. "
        "The maximum monthly payout in the dataset is ~₹14.90, "
        "a meaningful reward without distorting regular earnings."
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: PART 2 — QUALITY MODEL
# ══════════════════════════════════════════════════════════════════════════════

elif page == "🔬  Part 2 — Quality Model":

    st.title("Part 2 — Partner Quality Model")
    st.markdown(
        "A **weighted composite quality score** built from 10 behavioral and operational "
        "metrics. Partners in the bottom 20th percentile are flagged for retraining."
    )

    kpi2 = qm.raw_kpis()

    # ── Fleet KPIs ────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Partners Evaluated", f"{kpi2['total_partners']:,}")
    c2.metric("🔴 Retraining",  f"{kpi2['retraining_count']:,}",
              delta=f"{kpi2['ret_pct']}%", delta_color="inverse")
    c3.metric("🟢 Good Standing", f"{kpi2['good_count']:,}",
              delta=f"{kpi2['good_pct']}%")
    c4.metric("Avg Quality Score", f"{kpi2['avg_score']}")
    c5.metric("Threshold (Bottom 20%)", f"< {kpi2['threshold']}")

    # ── 1. Metric Weights ─────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("1. Metric Weights & Rationale")

    st.markdown(
        "Each metric is **min-max normalised to 0–100**. For negative metrics "
        "(lower = better), the score contribution is `weight × (100 − normalised_value)`. "
        "Weights reflect operational impact severity."
    )

    wt = qm.weight_table()
    show_df(wt[["Metric","Direction","Weight","Rationale"]])

    # Weight bar chart
    fig_w = px.bar(
        wt.sort_values("Weight_num"),
        x="Weight_num", y="Metric",
        orientation="h",
        color="Direction",
        color_discrete_map={
            "↑ Higher is better": BRAND_GREEN,
            "↓ Lower is better":  BRAND_ORANGE,
        },
        labels={"Weight_num": "Weight", "Metric": ""},
        title="Metric Weights in Composite Quality Score",
        text=wt.sort_values("Weight_num")["Weight"],
    )
    fig_w.update_traces(textposition="outside")
    st.plotly_chart(_fig_defaults(fig_w), use_container_width=True)

    # ── 2. Formula ────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("2. Quality Score Formula")

    st.code("""
# Step 1: Normalise every metric to [0, 100]
norm(x) = (x - min(x)) / (max(x) - min(x)) * 100

# Step 2: Composite score
Quality Score =
    0.25 × norm(Acceptance Rate)              # ↑ good
  + 0.20 × (100 − norm(Cancellation Rate))    # ↓ bad
  + 0.15 × (100 − norm(Tasks Not Delivered))  # ↓ bad
  + 0.15 × (100 − norm(Partner Cancellation)) # ↓ bad
  + 0.10 × norm(Rating)                       # ↑ good
  + 0.10 × (100 − norm(Task Time))            # ↓ bad
  + 0.05 × (100 − norm(Interaction Rate))     # ↓ bad

# Step 3: Flag for retraining
# Task Time is winsorised at 95th percentile (66.9 min) before normalising
# to remove the effect of extreme outliers (max observed: 759 min)
Bucket = "Retraining"   if Quality Score < 84.2   (bottom 20th percentile)
       = "Good Standing" otherwise
    """, language="python")

    # ── 3. Threshold ──────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("3. Threshold — Bottom 20th Percentile")

    st.markdown(
        f"The **20th percentile (score < {kpi2['threshold']})** is used as the retraining threshold. "
        "This flags **711 partners** — aggressive enough to catch real underperformers, "
        "not so wide it overwhelms the retraining team. "
        "Note: Task Time is winsorised at its 95th percentile (66.9 min) before normalising "
        "to prevent the extreme outlier (759 min) from distorting all partner scores."
    )

    # Score distribution
    dist = qm.score_distribution()
    fig_d = px.bar(
        dist, x="Label", y="Count",
        labels={"Label": "Quality Score Range", "Count": "Partners"},
        title="Quality Score Distribution (3,553 Partners)",
        color="Count",
        color_continuous_scale=["#e8663d", "#27ae60"],
    )
    # Add vertical threshold line — position calculated from histogram bins
    threshold_val = kpi2["threshold"]
    # Find which bin the threshold falls in
    threshold_bin = 0
    for idx, row in dist.iterrows():
        if row["RangeStart"] <= threshold_val <= row["RangeEnd"]:
            threshold_bin = idx
            break
    fig_d.add_vline(
        x=threshold_bin,
        line_dash="dash", line_color="red",
    )
    fig_d.add_annotation(
        x=threshold_bin, y=dist["Count"].max() * 0.9,
        text=f"Threshold {threshold_val}", showarrow=False,
        font=dict(color="red", size=11),
    )
    st.plotly_chart(_fig_defaults(fig_d), use_container_width=True)

    st.markdown(
        '<div class="callout-info">ℹ️  The score distribution is <b>left-skewed</b> — '
        'most partners cluster between 85–95, indicating a generally healthy fleet. '
        'The retraining bucket captures the meaningful tail of underperformers. '
        'Task Time outliers (max 759 min) are winsorised at the 95th percentile (66.9 min) '
        'before scoring to prevent one extreme value from distorting all partner scores.</div>',
        unsafe_allow_html=True,
    )

    # ── 4. Retraining vs Good — Comparison ───────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("4. Retraining vs. Good Standing — Key Metric Comparison")

    comparison = pd.DataFrame({
        "Metric": [
            "Avg Quality Score",
            "Acceptance Rate (%)",
            "Cancellation Rate (%)",
            "Task Time (min)",
            "Customer Rating (/ 5)",
        ],
        "🔴 Retraining Group": [
            f"< {kpi2['threshold']}",
            f"{kpi2['ret_avg_acceptance']}%",
            f"{kpi2['ret_avg_cancel']}%",
            f"{kpi2['ret_avg_tasktime']} min",
            f"{kpi2['ret_avg_rating']}",
        ],
        "🟢 Good Standing": [
            f"≥ {kpi2['threshold']}",
            f"{kpi2['good_avg_acceptance']}%",
            f"{kpi2['good_avg_cancel']}%",
            f"{kpi2['good_avg_tasktime']} min",
            f"{kpi2['good_avg_rating']}",
        ],
        "Gap": [
            "—",
            f"−{round(kpi2['good_avg_acceptance'] - kpi2['ret_avg_acceptance'], 1)} pp",
            f"+{round(kpi2['ret_avg_cancel'] - kpi2['good_avg_cancel'], 2)} pp",
            f"+{round(kpi2['ret_avg_tasktime'] - kpi2['good_avg_tasktime'], 1)} min",
            f"−{round(kpi2['good_avg_rating'] - kpi2['ret_avg_rating'], 2)}",
        ],
    })
    show_df(comparison)

    # Radar chart comparing the two groups
    bucket_df = qm.bucket_summary()
    categories = [
        "AvgAcceptance","AvgCancellation","AvgTaskTime","AvgRating","AvgNotDelivered"
    ]
    labels = ["Acceptance Rate","Cancellation Rate","Task Time","Rating","Not Delivered"]

    fig_radar = go.Figure()
    colors = {
        "🔴 Retraining":    ("rgb(232,102,61)",  "rgba(232,102,61,0.25)"),
        "🟢 Good Standing": ("rgb(39,174,96)",   "rgba(39,174,96,0.15)"),
    }
    for _, row in bucket_df.iterrows():
        bucket = row["Bucket"]
        vals   = [float(row[c]) for c in categories]
        vals  += vals[:1]
        line_clr, fill_clr = colors.get(bucket, ("rgb(170,170,170)", "rgba(170,170,170,0.1)"))
        fig_radar.add_trace(go.Scatterpolar(
            r=vals, theta=labels + [labels[0]],
            fill="toself", name=bucket,
            line_color=line_clr,
            fillcolor=fill_clr,
        ))
    fig_radar.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, color="#4a5568"),
            angularaxis=dict(color="#6b7a99"),
        ),
        title="Retraining vs. Good Standing — Key Metrics Radar",
    )
    st.plotly_chart(_fig_defaults(fig_radar), use_container_width=True)

    # ── 5. Plan of Action ─────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("5. Plan of Action for Repeat Retraining Partners")

    st.markdown(
        "Partners who fall into the retraining bucket in **consecutive evaluation cycles** "
        "follow an escalating intervention path:"
    )

    action_data = pd.DataFrame([
        {
            "Occurrence":     "1st time in retraining bucket",
            "Action":         "📚 Mandatory digital retraining module",
            "Timeline":       "Complete within 7 days",
            "Incentive Impact": "No change — incentive program continues",
            "Outcome Goal":   "Self-correction with awareness",
        },
        {
            "Occurrence":     "2nd consecutive time",
            "Action":         "📞 1-on-1 call with city operations team + personalised improvement plan",
            "Timeline":       "Within 3 days of flag",
            "Incentive Impact": "Points frozen until retraining complete",
            "Outcome Goal":   "Identify root cause (navigation, health, motivation)",
        },
        {
            "Occurrence":     "3rd consecutive time",
            "Action":         "⏸️ Temporary platform suspension (7 days) + field visit if feasible",
            "Timeline":       "Immediate",
            "Incentive Impact": "Points forfeited for suspension period",
            "Outcome Goal":   "Forced reset; avoid long-term platform quality drag",
        },
        {
            "Occurrence":     "4th time (cumulative, not necessarily consecutive)",
            "Action":         "🚫 Offboarding from platform",
            "Timeline":       "After notice period",
            "Incentive Impact": "Final settlement of earned points",
            "Outcome Goal":   "Protect customer NPS and fleet quality at scale",
        },
    ])
    show_df(action_data)

    st.markdown(
        '<div class="callout-warn">⚠️  <b>Key nuance:</b> Retraining evaluation should use a '
        'rolling 4-week window, not a point-in-time snapshot. A partner who recovers after one '
        'bad week should not be penalised twice. The escalation clock resets after a partner '
        'exits the retraining bucket for 2 consecutive cycles.</div>',
        unsafe_allow_html=True,
    )

    # ── 6. Scored Partner Explorer ────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("6. Scored Partner Data Explorer")

    scored = qm.scored_df()[[
        "Partner ID","Tasks","Acceptance rate","Cancellation rate",
        "Task Time","Rating","QualityScore","Bucket"
    ]].rename(columns={
        "Acceptance rate":  "Acceptance %",
        "Cancellation rate":"Cancellation %",
        "Task Time":        "Avg Task Time (min)",
        "QualityScore":     "Quality Score",
    })

    bucket_filter = st.selectbox(
        "Filter by bucket:",
        ["All", "🔴 Retraining", "🟢 Good Standing"],
    )
    if bucket_filter != "All":
        scored = scored[scored["Bucket"] == bucket_filter]

    show_df(
        scored.sort_values("Quality Score").reset_index(drop=True),
        column_config={
            "Quality Score": st.column_config.ProgressColumn(
                "Quality Score", min_value=60, max_value=100, format="%.1f"
            ),
        },
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: METHODOLOGY & ASSUMPTIONS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📋  Methodology & Assumptions":

    st.title("Methodology & Assumptions")
    st.markdown(
        "Full transparency on every modelling choice — "
        "from data cleaning to weight selection."
    )

    # ── Part 1 ────────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("Part 1 — Benefit Program")

    with st.expander("Data Cleaning & Preparation", expanded=False):
        st.markdown("""
- **Date parsing**: Excel serial dates converted via `pandas` to `datetime` objects.
- **No nulls** in Sheet 1 — all 36,313 records were complete.
- **Outlier supply hours**: Max observed = 46 hours (data artifact — possibly a partner 
  who stayed online across midnight). Handled by capping at the Platinum tier (10+ h) — 
  all values above 10 earn 20 base points, so extreme values don't distort payouts.
- **Week boundaries**: ISO week calendar used (`dt.isocalendar().week`) to avoid 
  month-boundary edge cases for the consistency bonus.
        """)

    with st.expander("Why these tier breakpoints (4 / 6 / 8 / 10 hours)?", expanded=False):
        st.markdown("""
Breakpoints were chosen by analysing the **supply hours distribution**:

| Percentile | Supply Hours |
|------------|-------------|
| 10th       | 2.4 h       |
| 25th       | 5.3 h       |
| 50th       | 8.2 h       |
| 75th       | 10.6 h      |
| 90th       | 12.3 h      |

- **4 hours** = below 25th percentile — casual presence, minimal reward.
- **6 hours** = near 25th percentile — moderate engagement.
- **8 hours** = near the median — a meaningful full-session threshold.
- **10 hours** = near the 75th percentile — power partner recognition.

This distributes the tiers across the natural spread of the data, avoiding 
thresholds that would trap most partners in one bucket.
        """)

    with st.expander("Why 1 point = 1 paisa (₹0.01)?", expanded=False):
        st.markdown("""
The conversion rate was calibrated to keep **average monthly payout at ~₹2–4 per partner** — 
a meaningful but non-distorting top-up to ₹20,000–30,000 monthly earnings.

The CPT constraint (< ₹0.90) allows up to ~₹34 conversion per point at current task volumes. 
Starting at ₹0.01 gives maximum room to scale reward value as we measure behavioural impact 
over the first 2–3 months.
        """)

    with st.expander("Why day-of-week multipliers instead of flat bonuses?", expanded=False):
        st.markdown("""
A flat "Sunday bonus of ₹50" is simpler but has two problems:
1. It encourages binary gaming — partners show up Sunday for the bonus and disappear.
2. It doesn't stack with the tier system — a Silver partner Sunday and a Platinum partner Sunday 
   get the same flat bonus, which is unfair.

**Multiplicative design** keeps the effort-reward proportionality intact. 
A Platinum (20 pts) Sunday partner earns 20 × 1.5 = 30 pts. 
A Bronze (5 pts) Sunday partner earns 5 × 1.5 = 7.5 pts. 
Both are rewarded for availability on a high-demand day, in proportion to how long they stayed.
        """)

    # ── Part 2 ────────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("Part 2 — Quality Model")

    with st.expander("Handling 'NA' ratings", expanded=False):
        st.markdown("""
Some partners had `NA` in the Rating column — likely because they had too few 
interactions for a statistically reliable average (Streamlit surfaces this as `NaN`).

**Treatment**: `NA` ratings were imputed with the **fleet average rating (4.70 / 5)**.

Rationale: Treating `NA` as 0 would unfairly penalise new or low-volume partners. 
Imputing with the mean is conservative — these partners neither benefit nor suffer from 
the rating component. A better long-term fix would be to exclude Rating from the score 
if a partner has < 5 interactions.
        """)

    with st.expander("Why min-max normalisation instead of z-scores?", expanded=False):
        st.markdown("""
**Min-max normalisation** (scaling to [0, 100]) was chosen over z-scores because:

1. The final score needs to be **interpretable** — "93 out of 100" is meaningful to 
   operations managers; a z-score of 0.47 is not.
2. Min-max is **bounded** — it guarantees the quality score stays in [0, 100] regardless 
   of metric scale differences. Z-scores can produce unbounded values.
3. The metrics don't follow normal distributions, so z-scores lose their probabilistic 
   interpretation anyway.

**Limitation**: Min-max is sensitive to outliers at the tails. For production use, 
consider winsorising at the 1st and 99th percentile before normalising.
        """)

    with st.expander("Why the 20th percentile as the retraining threshold?", expanded=False):
        st.markdown("""
The threshold was chosen as a **relative percentile rather than an absolute score** because:

- The fleet is generally healthy (mean score = 93.0). An absolute threshold like "score < 70" 
  would catch very few partners and miss meaningful underperformers.
- A relative threshold adjusts automatically as the fleet improves — maintaining a consistent 
  retraining pipeline even after programme-driven quality improvements.

**Why 20%?**
- 10% (355 partners) would under-resource retraining — too few to build a systematic programme.
- 30% (1,066 partners) would overwhelm operations — retraining loses meaning at this scale.
- **20% (711 partners)** is operationally tractable and data-justified: 
  the 20th percentile sits at a natural inflection point in the score distribution 
  where acceptance rates drop sharply (from ~95% to ~69%).
        """)

    with st.expander("Weight selection — how were the 7 metric weights chosen?", expanded=False):
        st.markdown("""
Weights were assigned using a **severity-of-impact hierarchy**:

| Priority | Criterion | Metric(s) |
|----------|-----------|-----------|
| 1st | Does it break the core promise to the customer? | Acceptance Rate (25%) |
| 2nd | Does it cause direct operational cost (re-assignment)? | Cancellation Rate (20%) |
| 3rd | Does it result in a failed order outcome? | Tasks Not Delivered (15%), Partner Cancellation (15%) |
| 4th | Does the customer directly experience it? | Rating (10%) |
| 5th | Does it affect throughput? | Task Time (10%) |
| 6th | Is it a signal of inefficiency (not a direct failure)? | Interaction Rate (5%) |

Contact Rate was excluded from the model because it captures partner-initiated customer 
contact, which can be both good (proactive updates) and bad (delivery issues). Including 
it would require directional judgement that varies by context.

**Validation**: The weight choices were cross-checked by confirming the retraining bucket 
shows materially worse values on every key metric — which they do (acceptance rate 69.4% vs 
94.8%, cancellation 4.32% vs 0.80%). This gives confidence the composite score is 
discriminating meaningfully.
        """)

    # ── Data Dictionary ───────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("Data Dictionary")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Sheet 1 — Supply Hours (Benefit Program)**")
        dd1 = pd.DataFrame([
            {"Column": "Partner ID",    "Type": "int",      "Description": "Unique delivery partner identifier"},
            {"Column": "Date",          "Type": "date",     "Description": "Calendar date of the record"},
            {"Column": "Supply Hours",  "Type": "float",    "Description": "Hours partner was online/available on the platform"},
            {"Column": "Tasks",         "Type": "int",      "Description": "Number of deliveries completed that day"},
        ])
        show_df(dd1)
    with col2:
        st.markdown("**Sheet 2 — Partner Quality Metrics**")
        dd2 = pd.DataFrame([
            {"Column": "Partner ID",         "Description": "Unique partner identifier"},
            {"Column": "Tasks",              "Description": "Total deliveries completed in the week"},
            {"Column": "Acceptance rate",    "Description": "Tasks accepted / tasks assigned (%)"},
            {"Column": "Cancellation rate",  "Description": "Tasks cancelled / tasks accepted (%)"},
            {"Column": "Tasks not delivered","Description": "% of accepted tasks not delivered"},
            {"Column": "Partner Cancellation","Description":"% of tasks with partner-initiated cancel"},
            {"Column": "Task Time",          "Description": "Avg delivery time (minutes)"},
            {"Column": "Interaction Rate",   "Description": "% tasks where partner called support"},
            {"Column": "Contact Rate",       "Description": "% tasks where partner called customer"},
            {"Column": "Rating",             "Description": "Avg customer rating (1–5 scale)"},
        ])
        show_df(dd2)

    # ── Tech Stack ────────────────────────────────────────────────────────────
    st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
    st.subheader("Tech Stack")
    col1, col2, col3, col4 = st.columns(4)
    col1.success("**Streamlit**\nApp framework")
    col2.info("**Pandas / NumPy**\nData processing & modelling")
    col3.warning("**Plotly**\nInteractive charts")
    col4.success("**openpyxl**\nExcel ingestion")