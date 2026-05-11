# WeRize — Partner Performance Program
### Case Study | Business Analyst – Strategic Initiatives

A fully documented, data-driven Streamlit dashboard solving both parts of the WeRize BA case study:
- **Part 1** — Designing a supply-hours-based loyalty points benefit program
- **Part 2** — Building a composite quality model to identify partners requiring retraining

---

## Live App

```
streamlit run app.py
```

---

## Problem Statement

### Part 1 — Benefit Program

A hyperlocal delivery firm's success depends on fleet availability. Design a **partner benefit program** that:
- Awards points based on daily **supply hours** (time online on the platform)
- Prioritises **high-demand days**: Sun & Mon > Fri & Sat > Tue–Thu
- Rewards **weekly consistency** — not just peak-day gaming
- Keeps **Cost Per Task (CPT) impact below ₹0.90**
- Stays **simple enough** for partners earning ₹20–30K/month to understand at a glance

### Part 2 — Quality Model

Design a **partner quality scoring model** to:
- Identify low-performing partners for retraining using 10 behavioral metrics
- Define a clear, data-justified **threshold** for the retraining bucket
- Specify an **escalating plan of action** for repeat offenders

---

## Dataset

| File | Sheet | Records | Description |
|------|-------|---------|-------------|
| `partner_data.xlsx` | Sheet1 | 36,313 | Daily supply hours & tasks per partner (Jan–Apr 2019) |
| `partner_data.xlsx` | Sheet2 | 3,553 | Weekly quality metrics per partner |

**Sheet 1 columns**: `Partner ID`, `Date`, `Supply Hours`, `Tasks`

**Sheet 2 columns**: `Partner ID`, `Tasks`, `Acceptance rate`, `Cancellation rate`,
`Tasks not delivered`, `Partner Cancellation`, `Task Time`, `Interaction Rate`,
`Contact Rate`, `Rating`

---

## Solution Summary

### Part 1 — Point Structure

| Tier     | Supply Hours | Base Points | % of Fleet |
|----------|-------------|-------------|------------|
| No Points | < 4 h       | 0 pts       | 17.7%      |
| Bronze   | 4 – 6 h     | 5 pts       | 13.9%      |
| Silver   | 6 – 8 h     | 10 pts      | 16.5%      |
| Gold     | 8 – 10 h    | 15 pts      | 21.2%      |
| Platinum | 10+ h       | 20 pts      | 30.7%      |

**Day-of-week multiplier:**
- Sunday / Monday → ×1.5 (highest demand)
- Friday / Saturday → ×1.25 (elevated demand)
- Tuesday / Wednesday / Thursday → ×1.0 (baseline)

**Weekly consistency bonus:**
- 5 active days → +15 pts
- 6–7 active days → +25 pts

**Conversion:** 1 point = ₹0.01 (1 paisa)

**CPT impact:** ₹0.026 avg across 4 months — **97% below the ₹0.90 ceiling**

### Part 2 — Quality Score

Composite score (0–100) using 7 weighted metrics:

| Metric | Weight | Direction |
|--------|--------|-----------|
| Acceptance Rate | 25% | ↑ higher is better |
| Cancellation Rate | 20% | ↓ lower is better |
| Tasks Not Delivered | 15% | ↓ lower is better |
| Partner Cancellation | 15% | ↓ lower is better |
| Customer Rating | 10% | ↑ higher is better |
| Task Time | 10% | ↓ lower is better |
| Interaction Rate | 5% | ↓ lower is better |

**Threshold:** Bottom 20th percentile → Quality Score < 90.5

**Retraining bucket:** 711 partners (20% of fleet)

**Key differentiators (Retraining vs. Good Standing):**
- Acceptance Rate: 69.4% vs 94.8% (−25.4 pp gap)
- Cancellation Rate: 4.32% vs 0.80%
- Avg Task Time: 51.0 min vs 40.6 min

---

## App Structure

```
werize_app/
├── app.py              # Streamlit UI — 4 pages
├── data_processor.py   # All data logic (BenefitProgram, QualityModel classes)
├── partner_data.xlsx   # Dataset (Sheet1 + Sheet2)
├── requirements.txt    # Python dependencies
└── README.md
```

### Pages
1. **Overview** — Fleet KPIs, case context, monthly growth trend
2. **Part 1 — Benefit Program** — Full tier structure, multipliers, budget summary, CPT analysis
3. **Part 2 — Quality Model** — Composite score, weights, threshold, retraining plan, partner explorer
4. **Methodology & Assumptions** — Every modelling decision documented with data rationale

---

## Setup & Installation

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/werize-partner-program.git
cd werize-partner-program

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate          # macOS/Linux
# venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

App opens at `http://localhost:8501`

---

## Key Design Decisions

### Why supply hours (not tasks) as the incentive driver?
Tasks depend on demand assigned by the platform — a partner can't control how many orders they receive, but *can* control how long they stay online. Incentivising supply hours rewards the input the partner controls.

### Why a relative percentile threshold (not absolute score)?
As the fleet improves through the program, absolute thresholds would catch fewer and fewer partners. A percentile threshold self-adjusts — always maintaining a healthy retraining pipeline proportional to fleet size.

### Why not include Contact Rate in the quality score?
Contact Rate (partner contacting customer) can be positive (proactive updates) or negative (delivery problems). Without context on *why* the call was made, including it would add noise. It was excluded in favour of cleaner, unambiguous signals.

---

## Requirements

```
streamlit>=1.32.0
pandas>=2.0.0
plotly>=5.18.0
openpyxl>=3.1.0
numpy>=1.26.0
```

---

## Author

Submitted as part of the WeRize Business Analyst (Strategic Initiatives) assignment.
