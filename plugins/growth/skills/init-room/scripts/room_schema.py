"""Growth Room schema: the single definition shared by the builder and the validator.

Every other skill in the growth plugin reads a Growth Room built from this schema,
so tab names, column headers and section titles here are a contract. Change them
only together with references/schema.md.
"""

TAB_ORDER = [
    "Core Strategy",
    "Founder Console",
    "Bottlenecks",
    "KPI Directory",
    "KPIs",
    "Experiments Engine",
    "Financial Control",
    "Settings",
    "KPIs with % change",
    "Impact Map",
]

# Tabs added by later skills. New rooms get them; older rooms without them still
# validate (missing optional tabs are a hint, not a structure problem), and
# room_write.py creates them in an .xlsx on the first append.
OPTIONAL_TABS = ["Feedback Log", "Tracking Plan"]
ALL_TABS = TAB_ORDER + OPTIONAL_TABS

TBD = "TBD"

# --- Tab 1. Core Strategy -------------------------------------------------

SECTION_POSITIONING = "POSITIONING"
SECTION_ICP = "ICP CLARITY (Our current hypothesis)"
SECTION_ICP_VALIDATION = "ICP Validation Table (What reality is teaching us)"
SECTION_GROWTH_ENGINE = "GROWTH ENGINE OUTPUT / MONTH"
SECTION_FUNNEL = "FUNNEL MAP"  # title row continues with " | Cohort: ... | Observation window: ..."

POSITIONING_FIELDS = [
    ("One Liner", "one_liner"),
    ("Value Proposition", "value_proposition"),
    ("Primary Problem Solved", "primary_problem"),
    ("Customer", "customer"),
]

ICP_LABELS = ["ICP A", "ICP B", "ICP C"]
ICP_HEADER = ["Field"] + ICP_LABELS
ICP_FIELDS = [
    ("ICP (Ideal Customer Profile)", "icp", True),
    ("Who we are NOT for", "not_for", True),
    ("Top Pain #1", "pain_1", True),
    ("Associated Value Prop to Top Pain / Sales Pitch", "value_prop_1", True),
    ("Top Pain #2 (optional)", "pain_2", False),
    ("Top Pain #3 (optional)", "pain_3", False),
    ("Buying Trigger", "buying_trigger", True),
    ("Where they hang out", "hangout", True),
    ("Decision Maker/Buyer", "decision_maker", True),
]

ICP_VALIDATION_COLUMNS = [
    ("Customer / Partner", "customer"),
    ("Segment", "segment"),
    ("Matches ICP?", "matches"),
    ("Why", "why"),
    ("Deal Size", "deal_size"),
    ("Evidence/Learnings", "evidence"),
    ("Notes", "notes"),
]
MATCHES_ICP_OPTIONS = [
    "YES - ICP A", "YES - ICP B", "YES - ICP C",
    "PARTIAL - ICP A", "PARTIAL - ICP B", "PARTIAL - ICP C",
    "NO",
]

GROWTH_ENGINE_COLUMNS = [
    ("Channel", "channel"),
    ("New customers / month", "new_customers_month"),
    ("CAC", "cac"),
    ("Scalability", "scalability"),
    ("Confidence", "confidence"),
    ("Status", "status"),
    ("Primary?", "primary"),
    ("Notes", "notes"),
]
LOW_MED_HIGH = ["Low", "Medium", "High"]
CHANNEL_STATUS_OPTIONS = ["Idea", "Testing", "Active", "Paused", "Stopped"]
YES_NO = ["Yes", "No"]

FUNNEL_COLUMNS = [
    "Stage (name + definition)",
    "Volume",
    "Conversion % from previous stage",
    "Target %",
    "Gap",
    "Notes (why it is happening)",
]

# --- Tab 2. Founder Console -----------------------------------------------

CONSOLE_BANDS = [
    ("{company} 12-WEEK OKRs", 1, 8),
    ("EXECUTION & ROADBLOCKS", 9, 11),
    ("MID-PROGRAM REVIEW", 12, 15),
    ("PROGRAM GRADUATION REVIEW", 16, 16),
]
CONSOLE_COLUMNS = [
    "#",
    "Focus Area",
    "Objective (O1, O2...)",
    "Key Result (KR1, KR2...)",
    "Metric & Unit",
    "Baseline (W0)",
    "Target Outcome (W12)",
    "Owner",
    "Mentor Review",
    "Strategy",
    "Challenges / Concerns",
    "Mid-Program Actual (W6)",
    "Mid-Program Progress Score",
    "Mid-Program Status",
    "Comments",
    "Final Actual (W12)",
]
CONSOLE_KEYS = [
    None, "focus_area", "objective", "key_result", "metric_unit", "baseline",
    "target", "owner", "mentor_review", "strategy", "challenges",
    "mid_actual", None, "mid_status", "comments", "final_actual",
]
CONSOLE_ROWS = 13
CONSOLE_FIRST_ROW = 3
FOCUS_AREAS = [
    "Growth & Demand Gen",
    "Sales & Monetization",
    "Product",
    "Finance & Unit Economics",
    "Fundraising & Investor Readiness",
    "Infrastructure & Tools",
    "Team",
]
REVIEW_OPTIONS = ["Not Reviewed", "Reviewed", "Changes Requested"]
MID_STATUS_OPTIONS = ["On Track", "At Risk", "Off Track", "Not assessed"]

# --- Tab 3. Bottlenecks ---------------------------------------------------

BOTTLENECK_COLUMNS = [
    "Week",
    "Biggest Bottleneck",
    "Why it matters?",
    "Action (owner: action)",
    "Solved?",
]
BOTTLENECK_KEYS = ["week", "bottleneck", "why", "action", "solved"]
SOLVED_OPTIONS = ["Not assessed", "No", "Partly", "Yes"]
PROGRAM_WEEKS = 12

# --- Tab 4. KPI Directory -------------------------------------------------

KPI_DIRECTORY_NOTE = (
    "This is a reference library, not a reporting requirement. "
    "Select only the metrics that actually explain your business."
)
KPI_DIRECTORY_COLUMNS = [
    "Category", "Metric", "Description", "Use When...", "Type", "Related Team", "Used In",
]
KPI_TYPES = ["Top Level Metric", "Why Metric", "Action Metric"]

# Category, Metric, Description, Use When..., Type, Related Team
KPI_DIRECTORY_SEED = [
    ("Key Metrics", "MRR", "Monthly recurring revenue at period end.", "You sell subscriptions or retainers.", "Top Level Metric", "Founders"),
    ("Key Metrics", "Revenue", "Recognized revenue in the period.", "Revenue is not recurring (transactions, projects).", "Top Level Metric", "Founders"),
    ("Key Metrics", "GMV", "Gross merchandise value transacted through the platform.", "You run a marketplace and take a take rate.", "Top Level Metric", "Founders"),
    ("Key Metrics", "Paying customers", "Customers with an active paid account at period end.", "Customer count drives revenue more than deal size.", "Top Level Metric", "Founders"),
    ("Key Metrics", "Weekly active users", "Unique users with a core action in the week.", "Usage leads revenue (freemium, consumer).", "Top Level Metric", "Product"),
    ("Acquisition", "Website visitors", "Unique visitors to the website.", "Inbound is a primary channel.", "Why Metric", "Marketing"),
    ("Acquisition", "Leads", "New contacts that match the ICP and gave contact info.", "You run inbound or events.", "Why Metric", "Marketing"),
    ("Acquisition", "Sales qualified opportunities", "Leads accepted by sales as a real opportunity.", "Sales capacity is the constraint.", "Why Metric", "Sales"),
    ("Acquisition", "Outbound touches", "Emails, calls and DMs sent to new ICP prospects.", "Outbound is a primary channel.", "Action Metric", "Sales"),
    ("Acquisition", "Demos booked", "First meetings scheduled with qualified prospects.", "Sales-led motion.", "Action Metric", "Sales"),
    ("Acquisition", "Lead-to-customer conversion", "New customers / leads in the same cohort.", "You need to know if the funnel or the volume is the problem.", "Why Metric", "Sales"),
    ("Acquisition", "CAC", "Sales and marketing spend / new customers in the period.", "You pay to acquire customers.", "Why Metric", "Finance"),
    ("Activation", "Activation rate", "New accounts reaching the activation event / new accounts.", "Signups do not turn into usage.", "Why Metric", "Product"),
    ("Activation", "Time to value", "Days from signup or contract to first value moment.", "Onboarding is long or manual.", "Why Metric", "Product"),
    ("Activation", "Onboarding completion", "Accounts finishing onboarding / accounts started.", "Onboarding has clear steps.", "Action Metric", "Customer Success"),
    ("Revenue / Retention", "Net revenue retention", "Revenue from a cohort now / its revenue 12 months ago.", "Expansion or churn moves revenue more than new logos.", "Why Metric", "Customer Success"),
    ("Revenue / Retention", "Logo churn", "Customers lost in the period / customers at period start.", "You have recurring customers.", "Why Metric", "Customer Success"),
    ("Revenue / Retention", "ARPA", "Average revenue per account.", "Pricing or packaging is changing.", "Why Metric", "Sales"),
    ("Revenue / Retention", "Expansion revenue", "New MRR from existing customers (upsell, seats).", "You have upsell paths.", "Why Metric", "Customer Success"),
    ("Revenue / Retention", "CAC payback (months)", "CAC / (ARPA x gross margin %).", "You need to know how fast acquisition pays back.", "Why Metric", "Finance"),
    ("Revenue / Retention", "LTV:CAC", "Customer lifetime value / CAC.", "Retention data covers at least 6 months.", "Why Metric", "Finance"),
    ("P&L", "Gross margin %", "(Revenue - cost of revenue) / revenue.", "Delivery cost is material (services, hardware, logistics).", "Why Metric", "Finance"),
    ("P&L", "Net burn", "Cash out - cash in in the month.", "You are not cash-flow positive.", "Why Metric", "Finance"),
    ("P&L", "Burn multiple", "Net burn / net new ARR.", "You are raising or planning a raise.", "Why Metric", "Finance"),
    ("P&L", "Runway (months)", "Cash balance / average monthly net burn.", "Always, once you burn cash.", "Top Level Metric", "Finance"),
    ("Team", "Headcount", "Full-time equivalents at period end.", "You are hiring.", "Why Metric", "Founders"),
    ("Team", "Revenue per employee", "Annualized revenue / headcount.", "You need to show efficiency to investors.", "Why Metric", "Finance"),
    ("Team", "Time to hire (days)", "Days from opening a role to signed offer.", "Hiring is a bottleneck.", "Action Metric", "Founders"),
    ("Partnerships", "Active partners", "Partners that referred or co-sold in the period.", "Partners are a channel.", "Why Metric", "Partnerships"),
    ("Partnerships", "Partner-sourced pipeline", "Pipeline value created by partners.", "You need to judge if partners are worth the time.", "Why Metric", "Partnerships"),
    ("Partnerships", "Partner meetings", "Meetings held with current or new partners.", "Building the partner channel.", "Action Metric", "Partnerships"),
    ("Investment", "Investor conversations", "Investors in active conversation (first meeting held).", "You are raising.", "Why Metric", "Founders"),
    ("Investment", "Investor meetings", "Investor meetings held in the period.", "You are raising.", "Action Metric", "Founders"),
    ("Investment", "Committed capital", "Signed or verbally committed amount.", "You are raising.", "Top Level Metric", "Founders"),
]

# --- Tab 5. KPIs and Tab 9. KPIs with % change ----------------------------

KPI_PERIODS = 26
KPI_FIRST_PERIOD_COL = 3  # column C
KPI_HEADER_LABELS = [
    "Period #",
    "Period start",
    "Period end",
    "Period display date",
    "Helper: period has started (1/0)",
    "Week #",
    "Week starting...",
]
KPI_TITLE_ROW = 8
# (section title, data key, max metrics)
KPI_SECTIONS = [
    ("I. Top Level Metrics (What happened?)", "top", 3),
    ("II. Why Metrics (Why did it happen?)", "why", 5),
    ("III. Action Metrics (Controllable weekly activities)", "action", 7),
]
NORTH_STAR_PREFIX = "[North Star] "
HISTORICAL_PREFIX = "Historical reference: "
PCT_CHANGE_NOTE = 'Edit the "KPIs" tab to have your metrics display here.'
PCT_AVG_HEADER = "Avg growth (last N periods)"


def kpi_section_rows():
    """Return [(section_title, key, max, title_row, [metric rows])] for the KPIs layout."""
    layout = []
    row = KPI_TITLE_ROW + 1
    for title, key, limit in KPI_SECTIONS:
        rows = list(range(row + 1, row + 1 + limit))
        layout.append((title, key, limit, row, rows))
        row = rows[-1] + 1
    return layout


# --- Tab 6. Experiments Engine --------------------------------------------

EXPERIMENT_GROUPS = [
    ("Idea Intake", [
        ("#", "id"),
        ("Launch Date", "launch_date"),
        ("Experiment Name", "name"),
        ("Metric It May Impact", "metric_impact"),
        ("KR #", "kr"),
        ("Impact ID", "impact_id"),
        ("Recommended By", "recommended_by"),
        ("Decision", "decision"),
    ]),
    ("Experiment Plan", [
        ("Hypothesis", "hypothesis"),
        ("Target Metric", "target_metric"),
        ("Predicted Results", "predicted_results"),
        ("Impact", "impact"),
        ("Confidence", "confidence"),
        ("Ease", "ease"),
        ("ICE Score", None),
        ("Priority Tier", None),
        ("Status", "status"),
        ("Owner", "owner"),
        ("Mentor Review", "mentor_review"),
    ]),
    ("Validation", [
        ("Actual", "actual"),
        ("Result", "result"),
        ("Notes / Learnings / Decision", "learnings"),
    ]),
    ("Product / Tech Readiness", [
        ("Product Work Required?", "product_work"),
        ("What Needs to Ship?", "needs_to_ship"),
        ("Product Owner", "product_owner"),
        ("Date Needed By", "date_needed"),
        ("Blockers", "blockers"),
        ("Next Step", "next_step"),
        ("Product Review", "product_review"),
        ("Product Status", "product_status"),
        ("Last Check-in", "last_checkin"),
    ]),
]
EXPERIMENT_COLUMNS = [c for _, cols in EXPERIMENT_GROUPS for c in cols]
EXPERIMENT_MIN_ROWS = 20
DECISION_OPTIONS = ["Discuss", "Approved", "Parked", "Rejected"]
EXPERIMENT_STATUS_OPTIONS = ["Planning", "Live", "Analyzing", "Done", "Stopped"]
RESULT_OPTIONS = ["Supported", "Partially supported", "Disproved", "Inconclusive"]
PRODUCT_WORK_OPTIONS = ["Yes", "No", "Unsure"]
PRODUCT_STATUS_OPTIONS = ["Not Started", "In Progress", "Shipped", "Blocked"]
SCORE_OPTIONS = [str(i) for i in range(1, 11)]
HYPOTHESIS_TEMPLATE = (
    "Because we observed [evidence], we believe [change] for [segment] will move "
    "[metric] from [baseline] to [target] within [days]."
)

def col_letter(n):
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s


def experiment_col(header):
    """Column letter of an Experiments Engine header."""
    for i, (h, _) in enumerate(EXPERIMENT_COLUMNS):
        if h == header:
            return col_letter(i + 1)
    raise KeyError(header)


def experiment_formulas(r):
    """Formula cells of Experiments Engine row r, keyed by header."""
    i, c, e = experiment_col("Impact"), experiment_col("Confidence"), experiment_col("Ease")
    s = experiment_col("ICE Score")
    return {
        "ICE Score": '=IF(COUNT({i}{r},{c}{r},{e}{r})<3,"",ROUND(AVERAGE({i}{r},{c}{r},{e}{r}),1))'.format(i=i, c=c, e=e, r=r),
        "Priority Tier": '=IF({s}{r}="","",IF({s}{r}>=8,"High",IF({s}{r}>=6,"Medium","Low")))'.format(s=s, r=r),
    }


EXPERIMENT_FIRST_ROW = 3

# Experiment read-out dates live in "Notes / Learnings / Decision" as "Read-out: YYYY-MM-DD"
# (written by growth:shape-hypothesis), since the P0 sheet has no read-out column.
READOUT_PATTERN = r"Read-out:\s*(\d{4}-\d{2}-\d{2})"
PROGRAM_DAYS = 84


def readout_date(notes):
    import datetime as _dt
    import re as _re
    m = _re.search(READOUT_PATTERN, str(notes or ""))
    if not m:
        return None
    try:
        return _dt.datetime.strptime(m.group(1), "%Y-%m-%d").date()
    except ValueError:
        return None
EXPERIMENT_KEY_HEADERS = ("Experiment Name", "Hypothesis")  # a row is used if either is filled

# --- Tab 10. Impact Map (written by growth:map-impact) --------------------

IMPACT_MAP_COLUMNS = [
    "Goal (KR#)",
    "Impact ID",
    "Actor",
    "Actor type",
    "Evidence (tab + row)",
    "Behavior change",
    "Metric",
    "Current value",
    "Status",
]
IMPACT_MAP_MIN_ROWS = 30
ACTOR_TYPES = ["Buyer", "Champion", "End user", "Blocker", "Our team"]
IMPACT_STATUS_OPTIONS = ["Draft", "Active", "Retired"]
IMPACT_ID_PREFIX = "IM-"
NOT_TRACKED = "NOT TRACKED"
HYPOTHESIS = "HYPOTHESIS"
BUILD_LADDER = [
    (1, "Talk"),
    (2, "By hand"),
    (3, "Existing tools"),
    (4, "AI prototype"),
    (5, "Limited release"),
    (6, "Full build"),
]

# --- Tab 11. Feedback Log (written by growth:tag-feedback) --------------------

FEEDBACK_LOG_COLUMNS = [
    "FB ID", "Date", "Channel", "Account", "Actor type", "ICP", "Type",
    "Impact ID", "Experiment row #", "Short excerpt",
]
FEEDBACK_ACTOR_TYPES = ["Buyer", "Champion", "End user", "Blocker"]
FEEDBACK_ICP_OPTIONS = ["A", "B", "C", "none"]
FEEDBACK_TYPES = ["Problem", "Request", "Praise", "Question", "Objection"]
FEEDBACK_ID_PREFIX = "FB-"

# --- Tab 12. Tracking Plan (written by growth:plan-tracking) -------------------

TRACKING_PLAN_COLUMNS = [
    "Event name", "When it fires", "Where it fires", "Required properties",
    "Event-specific properties", "Metrics it feeds", "Owner",
]
TRACKING_WHERE_OPTIONS = ["client", "server", "partner", "CRM"]
TRACKING_REQUIRED_PROPERTIES = [
    "account_id", "user_id", "user_role", "plan", "icp", "partner_or_channel",
    "experiment_id", "variant", "timestamp",
]
TRACKING_MAX_EVENTS = 15

OPTIONAL_TAB_COLUMNS = {
    "Feedback Log": FEEDBACK_LOG_COLUMNS,
    "Tracking Plan": TRACKING_PLAN_COLUMNS,
}

# --- Tab 7. Financial Control ---------------------------------------------

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FINANCE_INSTRUCTION = (
    "Currency: {currency} | Reporting year: {year} | Cash out is negative, confirmed zero is 0, "
    "missing data stays blank, forecasts are not actuals."
)
FINANCE_HEADER_ROW = 3
FINANCE_ROWS = [
    "Opening Cash Balance",
    "Cash In (Revenue - Collections)",
    "Cash Out (Total Spend - Burn)",
    "Net Cash Flow",
    "Closing Cash Balance",
]
FINANCE_HELPER_LABEL = "Helper: month has closing balance (do not edit)"
RUNWAY_TITLE = "Runway Summary"
RUNWAY_ROWS = [
    "Current Cash Balance",
    "Avg Monthly Cash Out",
    "Avg Monthly Net Burn",
    "Runway months (gross burn)",
    "Runway months (net burn)",
]

# --- Tab 8. Settings ------------------------------------------------------

# (label, key, default). Rows start at 2; row 1 is the header.
SETTINGS_ROWS = [
    ("First period start date", "start_date", None),
    ("Period interval (week or month)", "interval", "week"),
    ("Dates in headers show period start or end", "header_dates", "start"),
    ("Average growth over past N periods", "avg_periods", 4),
    ("Periods shown in sparkline", "sparkline_periods", 8),
    ("Sparkline option: charttype", "spark_charttype", "column"),
    ("Sparkline option: empty", "spark_empty", "zero"),
    ("Sparkline option: nan", "spark_nan", "convert"),
    ("Sparkline option: color", "spark_color", "green"),
    ("Sparkline option: negcolor", "spark_negcolor", "red"),
    ("Starting column for sparkline", "spark_start_col", "C"),
]


def settings_cell(key):
    for i, (_, k, _) in enumerate(SETTINGS_ROWS):
        if k == key:
            return "Settings!$B$%d" % (i + 2)
    raise KeyError(key)


# --- Writable tables (used by room_write.py) ------------------------------

# tab -> (header row, first data row, headers that mark a row as used)
WRITABLE_TABS = {
    "Experiments Engine": (2, EXPERIMENT_FIRST_ROW, EXPERIMENT_KEY_HEADERS),
    "Impact Map": (1, 2, ("Goal (KR#)", "Impact ID")),
    "Feedback Log": (1, 2, ("FB ID",)),
    "Tracking Plan": (1, 2, ("Event name",)),
    "Founder Console": (2, CONSOLE_FIRST_ROW, ("Key Result (KR1, KR2...)",)),
    "Bottlenecks": (1, 2, ("Biggest Bottleneck",)),
    "KPI Directory": (2, 3, ("Metric",)),
}

# tab -> {header: allowed values}
DROPDOWNS = {
    "Experiments Engine": {
        "Decision": DECISION_OPTIONS,
        "Impact": SCORE_OPTIONS,
        "Confidence": SCORE_OPTIONS,
        "Ease": SCORE_OPTIONS,
        "Status": EXPERIMENT_STATUS_OPTIONS,
        "Mentor Review": REVIEW_OPTIONS,
        "Result": RESULT_OPTIONS,
        "Product Work Required?": PRODUCT_WORK_OPTIONS,
        "Product Review": REVIEW_OPTIONS,
        "Product Status": PRODUCT_STATUS_OPTIONS,
    },
    "Impact Map": {"Actor type": ACTOR_TYPES, "Status": IMPACT_STATUS_OPTIONS},
    "Feedback Log": {"Actor type": FEEDBACK_ACTOR_TYPES, "ICP": FEEDBACK_ICP_OPTIONS, "Type": FEEDBACK_TYPES},
    "Tracking Plan": {"Where it fires": TRACKING_WHERE_OPTIONS},
    "Founder Console": {"Focus Area": FOCUS_AREAS, "Mentor Review": REVIEW_OPTIONS, "Mid-Program Status": MID_STATUS_OPTIONS},
    "Bottlenecks": {"Solved?": SOLVED_OPTIONS},
    "KPI Directory": {"Type": KPI_TYPES},
}

# A row whose value in this column already exists is skipped (no duplicates on re-runs).
UNIQUE_HEADERS = {
    "Impact Map": "Impact ID",
    "Experiments Engine": "Experiment Name",
    "Feedback Log": "FB ID",
    "Tracking Plan": "Event name",
}

FORMULA_HEADERS = {
    "Experiments Engine": ("ICE Score", "Priority Tier"),
    "Founder Console": ("Mid-Program Progress Score",),
    "KPI Directory": ("Used In",),
}

ERROR_LITERALS ={"#VALUE!", "#REF!", "#DIV/0!", "#N/A", "#NAME?", "#NUM!", "#NULL!", "#ERROR!"}
