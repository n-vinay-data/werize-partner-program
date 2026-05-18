"""
data_processor.py
-----------------
All data loading, cleaning, and modelling logic for the WeRize Partner
Performance Program case study.

Two independent modules:
  1. BenefitProgram  – Part 1: supply-hours-based point structure
  2. QualityModel    – Part 2: composite quality scoring & retraining flag
"""

import pandas as pd
import numpy as np


# ──────────────────────────────────────────────────────────────────────────────
# CONSTANTS — Benefit Program Design Parameters
# ──────────────────────────────────────────────────────────────────────────────

TIER_CONFIG = {
    # (min_hours, max_hours, tier_name, base_points)
    "No Points": (0,   4,   "No Points", 0),
    "Bronze":    (4,   6,   "Bronze",    5),
    "Silver":    (6,   8,   "Silver",    10),
    "Gold":      (8,   10,  "Gold",      15),
    "Platinum":  (10,  999, "Platinum",  20),
}

# Day-of-week multiplier (business rule: Sun/Mon highest demand)
DAY_MULTIPLIER = {
    "Sunday":    1.5,
    "Monday":    1.5,
    "Friday":    1.25,
    "Saturday":  1.25,
    "Tuesday":   1.0,
    "Wednesday": 1.0,
    "Thursday":  1.0,
}

# Weekly consistency bonus points
CONSISTENCY_BONUS = {
    5: 15,   # active 5 days → +15 pts
    6: 25,   # active 6 days → +25 pts
    7: 25,   # active 7 days → +25 pts (same cap)
}

# 1 point = 1 paisa = ₹0.01
POINT_VALUE_RS = 0.01

# Quality model threshold percentile
QUALITY_THRESHOLD_PERCENTILE = 20   # bottom 20% → retraining

# Metric weights for composite quality score
QUALITY_WEIGHTS = {
    "Acceptance rate":       (+1, 0.25),   # +1 = higher is better
    "Cancellation rate":     (-1, 0.20),   # -1 = lower is better
    "Tasks not delivered":   (-1, 0.15),
    "Partner Cancellation":  (-1, 0.15),
    "Rating":                (+1, 0.10),
    "Task Time":             (-1, 0.10),
    "Interaction Rate":      (-1, 0.05),
}


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _assign_tier(hours: float) -> str:
    if hours < 4:   return "No Points"
    if hours < 6:   return "Bronze"
    if hours < 8:   return "Silver"
    if hours < 10:  return "Gold"
    return "Platinum"


def _tier_points(tier: str) -> int:
    return TIER_CONFIG[tier][3]


def _normalize_0_100(series: pd.Series, cap_pct: float = None) -> pd.Series:
    """Min-max normalize a Series to [0, 100].
    If cap_pct is set, winsorises at that percentile before normalising
    to handle outliers (e.g. Task Time has max 759 min vs p95 of 66.9 min).
    Returns 50 if constant."""
    if cap_pct is not None:
        cap = series.quantile(cap_pct)
        series = series.clip(upper=cap)
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series(50.0, index=series.index)
    return (series - mn) / (mx - mn) * 100.0


# ──────────────────────────────────────────────────────────────────────────────
# DATA LOADING
# ──────────────────────────────────────────────────────────────────────────────

def load_data(filepath: str = "partner_data.xlsx"):
    """Load both sheets and return raw DataFrames."""
    sheet1 = pd.read_excel(filepath, sheet_name="Sheet1")
    sheet2 = pd.read_excel(filepath, sheet_name="Sheet2")
    return sheet1, sheet2


# ──────────────────────────────────────────────────────────────────────────────
# PART 1 — BENEFIT PROGRAM
# ──────────────────────────────────────────────────────────────────────────────

class BenefitProgram:
    """
    Encapsulates all logic for the supply-hours benefit/points program.

    Usage:
        bp = BenefitProgram(sheet1_df)
        summary   = bp.monthly_budget_summary()
        tier_dist = bp.tier_distribution()
        dow_df    = bp.dow_analysis()
    """

    def __init__(self, df_raw: pd.DataFrame):
        self.df = self._prepare(df_raw)

    # ── internal prep ────────────────────────────────────────────────────────

    def _prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Temporal features
        df["DayOfWeek"]  = df["Date"].dt.day_name()
        df["Month"]      = df["Date"].dt.to_period("M").astype(str)
        df["Week"]       = df["Date"].dt.isocalendar().week.astype(int)
        df["Year"]       = df["Date"].dt.isocalendar().year.astype(int)
        df["MonthLabel"] = df["Date"].dt.strftime("%b %Y")

        # Tier & base points
        df["Tier"]        = df["Supply Hours"].apply(_assign_tier)
        df["BasePoints"]  = df["Tier"].apply(_tier_points)
        df["DayMult"]     = df["DayOfWeek"].map(DAY_MULTIPLIER)
        df["DailyPoints"] = df["BasePoints"] * df["DayMult"]

        # Weekly consistency bonus — apportioned across days so cross-month weeks
        # are correctly split between months (matches GSheet logic)
        weekly = (
            df.groupby(["Partner ID", "Year", "Week"])
            .agg(ActiveDays=("Date", "nunique"))
            .reset_index()
        )
        weekly["ConsistencyBonus"] = weekly["ActiveDays"].apply(
            lambda d: CONSISTENCY_BONUS.get(min(d, 7), 0) if d >= 5 else 0
        )
        self._weekly = weekly

        # Merge back to daily and apportion bonus per row
        df = df.merge(
            weekly[["Partner ID", "Year", "Week", "ActiveDays", "ConsistencyBonus"]],
            on=["Partner ID", "Year", "Week"], how="left"
        )
        # Apportioned = bonus / active days → sums correctly within any month window
        df["ConsBonusApportioned"] = df["ConsistencyBonus"] / df["ActiveDays"]
        df["TotalPoints"]          = df["DailyPoints"] + df["ConsBonusApportioned"]
        df["TotalAmount"]          = df["TotalPoints"] * POINT_VALUE_RS

        return df

    # ── public APIs ──────────────────────────────────────────────────────────

    def monthly_budget_summary(self) -> pd.DataFrame:
        """CPT budget table for all 4 months."""
        pm = (
            self.df.groupby(["Partner ID", "Month", "MonthLabel"])
            .agg(
                TotalAmount=("TotalAmount", "sum"),
                TotalTasks=("Tasks", "sum"),
                DaysActive=("Date", "nunique"),
            )
            .reset_index()
        )
        pm["IncentiveRs"] = pm["TotalAmount"]

        # Aggregate per month
        month_tasks = self.df.groupby("Month")["Tasks"].sum()
        month_incen = pm.groupby("Month")["IncentiveRs"].sum()
        month_label = self.df.groupby("Month")["MonthLabel"].first()
        month_part  = pm.groupby("Month")["Partner ID"].nunique()

        summary = pd.DataFrame({
            "Month":           month_label,
            "Total Tasks":     month_tasks,
            "Active Partners": month_part,
            "Incentive (₹)":   month_incen.round(0).astype(int),
            "CPT Impact (₹)":  (month_incen / month_tasks).round(4),
        }).reset_index(drop=True)
        summary["Within Limit"] = summary["CPT Impact (₹)"] < 0.9
        return summary

    def tier_distribution(self) -> pd.DataFrame:
        """Count of partner-days per tier."""
        order  = ["No Points", "Bronze", "Silver", "Gold", "Platinum"]
        counts = self.df["Tier"].value_counts().reindex(order, fill_value=0)
        total  = counts.sum()
        return pd.DataFrame({
            "Tier":       order,
            "Days":       counts.values,
            "Pct":        (counts.values / total * 100).round(1),
            "BasePoints": [_tier_points(t) for t in order],
            "HoursRange": ["< 4 h", "4–6 h", "6–8 h", "8–10 h", "10+ h"],
        })

    def dow_analysis(self) -> pd.DataFrame:
        """Average supply hours & tasks per day of week."""
        order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        g = (
            self.df.groupby("DayOfWeek")
            .agg(AvgHours=("Supply Hours","mean"), TotalTasks=("Tasks","sum"))
            .reindex(order)
            .reset_index()
        )
        g["Multiplier"] = g["DayOfWeek"].map(DAY_MULTIPLIER)
        return g

    def monthly_trend(self) -> pd.DataFrame:
        order = ["2019-01","2019-02","2019-03","2019-04"]
        g = (
            self.df.groupby("Month")
            .agg(TotalTasks=("Tasks","sum"), Partners=("Partner ID","nunique"),
                 AvgHours=("Supply Hours","mean"))
            .reindex(order)
            .reset_index()
        )
        g["MonthLabel"] = ["Jan 2019","Feb 2019","Mar 2019","Apr 2019"]
        return g

    def partner_level_sample(self, n: int = 10) -> pd.DataFrame:
        """Sample partner summary for example payout table."""
        pm = (
            self.df.groupby("Partner ID")
            .agg(
                AvgDailyHours=("Supply Hours", "mean"),
                TotalTasks=("Tasks", "sum"),
                DaysActive=("Date", "nunique"),
                TotalPoints=("TotalPoints", "sum"),
                Payout_Rs=("TotalAmount", "sum"),
            )
            .reset_index()
        )
        pm["Payout_Rs"] = pm["Payout_Rs"].round(2)
        pm["AvgTier"]   = pm["AvgDailyHours"].apply(_assign_tier)
        return pm.nlargest(n, "TotalPoints")[
            ["Partner ID","AvgDailyHours","TotalTasks","DaysActive","TotalPoints","Payout_Rs","AvgTier"]
        ].reset_index(drop=True)

    def raw_kpis(self) -> dict:
        return {
            "total_partners":    self.df["Partner ID"].nunique(),
            "total_tasks":       int(self.df["Tasks"].sum()),
            "total_records":     len(self.df),
            "avg_supply_hours":  round(self.df["Supply Hours"].mean(), 2),
            "median_supply_hrs": round(self.df["Supply Hours"].median(), 2),
            "avg_tasks_per_day": round(self.df["Tasks"].mean(), 1),
            "date_range":        f"{self.df['Date'].min().date()} → {self.df['Date'].max().date()}",
            "pct_platinum":      round((self.df["Tier"] == "Platinum").mean() * 100, 1),
        }


# ──────────────────────────────────────────────────────────────────────────────
# PART 2 — QUALITY MODEL
# ──────────────────────────────────────────────────────────────────────────────

class QualityModel:
    """
    Composite quality scoring model for delivery partner retraining identification.

    Usage:
        qm = QualityModel(sheet2_df)
        scored  = qm.scored_df()
        summary = qm.bucket_summary()
        thresh  = qm.threshold
    """

    def __init__(self, df_raw: pd.DataFrame):
        self._raw   = df_raw.copy()
        self._df    = self._score(df_raw)
        self.threshold = float(
            np.percentile(
                self._df["QualityScore"].dropna(),
                QUALITY_THRESHOLD_PERCENTILE,
            )
        )

    # ── internal ─────────────────────────────────────────────────────────────

    def _score(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        # Handle 'NA' strings in Rating
        df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")
        df["Rating"] = df["Rating"].fillna(df["Rating"].mean())

        score = pd.Series(0.0, index=df.index)
        for col, (direction, weight) in QUALITY_WEIGHTS.items():
            if col not in df.columns:
                continue
            # Task Time has extreme outliers (max 759 min vs p95 of 66.9 min)
            # Winsorise at 95th percentile before normalising
            cap = 0.95 if col == "Task Time" else None
            normed = _normalize_0_100(df[col], cap_pct=cap)
            if direction == +1:
                score += weight * normed
            else:
                score += weight * (100.0 - normed)

        df["QualityScore"] = score.round(2)
        return df

    # ── public APIs ──────────────────────────────────────────────────────────

    def scored_df(self) -> pd.DataFrame:
        """Full dataset with QualityScore and Bucket columns."""
        df = self._df.copy()
        df["Bucket"] = df["QualityScore"].apply(
            lambda s: "🔴 Retraining" if s < self.threshold else "🟢 Good Standing"
        )
        return df

    def bucket_summary(self) -> pd.DataFrame:
        """Aggregated stats per bucket for comparison."""
        df = self.scored_df()
        grp = (
            df.groupby("Bucket")
            .agg(
                Partners=("Partner ID", "count"),
                AvgScore=("QualityScore", "mean"),
                AvgAcceptance=("Acceptance rate", "mean"),
                AvgCancellation=("Cancellation rate", "mean"),
                AvgTaskTime=("Task Time", "mean"),
                AvgRating=("Rating", "mean"),
                AvgNotDelivered=("Tasks not delivered", "mean"),
                AvgPartnerCancel=("Partner Cancellation", "mean"),
            )
            .round(2)
            .reset_index()
        )
        return grp

    def score_distribution(self) -> pd.DataFrame:
        """Histogram buckets for score distribution chart."""
        scores = self._df["QualityScore"].dropna()
        counts, edges = np.histogram(scores, bins=15)
        return pd.DataFrame({
            "RangeStart": edges[:-1].round(1),
            "RangeEnd":   edges[1:].round(1),
            "Count":      counts,
            "Label":      [f"{a:.0f}–{b:.0f}" for a, b in zip(edges[:-1], edges[1:])],
        })

    def weight_table(self) -> pd.DataFrame:
        """Metric weight breakdown for display."""
        rows = []
        for col, (direction, weight) in QUALITY_WEIGHTS.items():
            rows.append({
                "Metric":    col,
                "Direction": "↑ Higher is better" if direction == 1 else "↓ Lower is better",
                "Weight":    f"{int(weight*100)}%",
                "Weight_num": weight,
                "Rationale": {
                    "Acceptance rate":      "Core reliability metric — refusals destroy supply promise",
                    "Cancellation rate":    "Post-acceptance cancel harms customers & requires re-assignment",
                    "Tasks not delivered":  "Failed deliveries damage NPS and require costly recovery",
                    "Partner Cancellation": "Partner-induced failures signal behavioral/motivational issues",
                    "Rating":               "Direct proxy for customer experience quality",
                    "Task Time":            "Delivery speed matters; moderated for route complexity variance",
                    "Interaction Rate":     "Frequent support contact signals confusion or process gaps",
                }.get(col, ""),
            })
        return pd.DataFrame(rows)

    def raw_kpis(self) -> dict:
        df = self.scored_df()
        ret = df[df["Bucket"] == "🔴 Retraining"]
        good = df[df["Bucket"] == "🟢 Good Standing"]
        return {
            "total_partners":    len(df),
            "retraining_count":  len(ret),
            "good_count":        len(good),
            "threshold":         round(self.threshold, 1),
            "avg_score":         round(df["QualityScore"].mean(), 1),
            "ret_pct":           round(len(ret)/len(df)*100, 1),
            "good_pct":          round(len(good)/len(df)*100, 1),
            "ret_avg_acceptance":  round(ret["Acceptance rate"].mean(), 1),
            "good_avg_acceptance": round(good["Acceptance rate"].mean(), 1),
            "ret_avg_rating":    round(ret["Rating"].mean(), 2),
            "good_avg_rating":   round(good["Rating"].mean(), 2),
            "ret_avg_cancel":    round(ret["Cancellation rate"].mean(), 2),
            "good_avg_cancel":   round(good["Cancellation rate"].mean(), 2),
            "ret_avg_tasktime":  round(ret["Task Time"].mean(), 1),
            "good_avg_tasktime": round(good["Task Time"].mean(), 1),
        }