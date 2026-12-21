import os
import plotly.graph_objects as go
import streamlit as st
from pypdf import PdfReader
from engine import get_band_label, run_full_audit

st.set_page_config(
    page_title="PPN 026 & Digital Procurement Readiness Auditor",
    layout="wide",
)

# Theme-aware executive styling (adapts cleanly to Dark Mode & Light Mode)
st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; max-width: 1120px; }
    div[data-testid="stMetric"] {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(148, 163, 184, 0.35);
        border-radius: 8px;
        padding: 1rem 1.25rem;
    }
    div[data-testid="stMetricLabel"] p {
        font-size: 0.9rem;
        opacity: 0.85;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.75rem;
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

WEAK_SAMPLE = (
    "We commit to delivering £1.2m in Social Value across this £8.5m 3-year central government "
    "engineering contract. We will create 6 new local roles, offer 4 apprenticeships, and encourage "
    "our 18 Tier-2 SME subcontractors to hire from disadvantaged groups across the UK. Our Bid Manager "
    "will email an Excel spreadsheet to subcontractors every quarter to track progress, with payment "
    "retention for late returns."
)

STRONG_SAMPLE = (
    "Across this £8.5m 3-year central government engineering contract, our Operations Delivery Lead "
    "(taking over from the Bid Team at contract signature) will deliver verified outcomes under PPN 026 "
    "MACs 1a, 1b, 1c, 2a, and 2c. We will create 6 permanent roles paid at or above the Real Living Wage "
    "with flexible shift options, plus 4 Level 3 accredited apprenticeships with clear progression pathways. "
    "Partnering with two named local authorities and a regional care-leaver charity, at least 50% of "
    "placements will target 16-24 NEETs, care leavers, and candidates with disabilities. Rather than "
    "imposing standalone portals or payment retentions on our 18 Tier-2 SMEs, we will run a 90-day / 5-event "
    "pilot using a simple 3-field monthly intake form that feeds via API into our core SAP ERP for "
    "auditable PA23 Section 71 annual KPI reporting, supported by quarterly joint review workshops and "
    "a 30-day collaborative remediation window for data discrepancies."
)


def get_api_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.getenv("GEMINI_API_KEY", "")


def get_band_color(score):
    if score >= 80:
        return "#059669"
    if score >= 60:
        return "#2563EB"
    if score >= 40:
        return "#D97706"
    return "#DC2626"


def build_speedometer(display_score, baseline_score):
    band_short = get_band_label(display_score).split(" (")[0]
    bar_color = get_band_color(display_score)
    simulating = display_score != baseline_score

    indicator_kwargs = {
        "mode": "gauge+number+delta" if simulating else "gauge+number",
        "value": display_score,
        "number": {"suffix": " / 100", "font": {"size": 40}},
        "title": {"text": band_short, "font": {"size": 15}},
        "gauge": {
            "axis": {"range": [0, 100], "tickwidth": 1},
            "bar": {"color": bar_color, "thickness": 0.36},
            "bgcolor": "rgba(148,163,184,0.12)",
            "borderwidth": 1,
            "bordercolor": "rgba(148,163,184,0.35)",
            "steps": [
                {"range": [0, 40], "color": "rgba(220,38,38,0.18)"},
                {"range": [40, 60], "color": "rgba(217,119,6,0.18)"},
                {"range": [60, 80], "color": "rgba(37,99,235,0.18)"},
                {"range": [80, 100], "color": "rgba(5,150,105,0.18)"},
            ],
            "threshold": {
                "line": {"color": "#10B981", "width": 4},
                "thickness": 0.85,
                "value": 80,
            },
        },
    }
    if simulating:
        indicator_kwargs["delta"] = {
            "reference": baseline_score,
            "increasing": {"color": "#059669"},
            "decreasing": {"color": "#DC2626"},
        }

    fig = go.Figure(go.Indicator(**indicator_kwargs))
    fig.update_layout(
        height=280,
        margin=dict(l=24, r=24, t=42, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


if "bid_input" not in st.session_state:
    st.session_state.bid_input = WEAK_SAMPLE
if "run_count" not in st.session_state:
    st.session_state.run_count = 0
if "audit_run_id" not in st.session_state:
    st.session_state.audit_run_id = 0

st.title("PPN 026 & Digital Procurement Readiness Auditor")
st.caption(
    "Pre-submission diagnostic for UK PPN 026 (Jan 2027), Procurement Act 2023 Section 71, "
    "ERP auditability, and SME supply-chain delivery."
)

with st.sidebar:
    st.subheader("Supply & Technology Context")
    supply_complexity = st.selectbox(
        "Supply Market Complexity",
        ["Low", "High"],
        help="Low = abundant suppliers. High = scarce or specialist supply.",
    )
    tech_maturity = st.selectbox(
        "Technology Maturity",
        ["New", "Known"],
        help="New = emerging or unproven internally. Known = established ERP/platform.",
    )
    st.divider()
    st.caption(f"Demo audits used this session: **{st.session_state.run_count} / 5**")
    st.caption("Do not upload confidential client tenders on this public demo.")

c1, c2, c3 = st.columns([1.2, 1.2, 2.6])
with c1:
    if st.button("Load Weak Sample Bid", use_container_width=True):
        st.session_state.bid_input = WEAK_SAMPLE
with c2:
    if st.button("Load Strong Sample Bid", use_container_width=True):
        st.session_state.bid_input = STRONG_SAMPLE
with c3:
    pdf_file = st.file_uploader(
        "Upload a Bid / Policy PDF (optional)",
        type=["pdf"],
        label_visibility="collapsed",
    )
    if pdf_file is not None:
        reader = PdfReader(pdf_file)
        extracted = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        if extracted:
            st.session_state.bid_input = extracted[:12000]
            st.success(f"Loaded {len(reader.pages)} page(s) from {pdf_file.name}")

bid_text = st.text_area(
    "Social Value Method Statement or Procurement Plan",
    key="bid_input",
    height=180,
)

api_key = get_api_key()
limit_hit = st.session_state.run_count >= 5

if st.button("Run Readiness Audit", type="primary", disabled=limit_hit or not bid_text.strip()):
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Add it in Streamlit Cloud Secrets (or your local .env file).")
    else:
        with st.status("Running readiness diagnostic...", expanded=True) as status:
            try:
                result = run_full_audit(
                    api_key=api_key,
                    bid_text=bid_text,
                    supply_complexity=supply_complexity,
                    tech_maturity=tech_maturity,
                    progress=lambda msg: status.write(msg),
                )
                st.session_state.run_count += 1
                st.session_state.audit_run_id += 1
                st.session_state.last_result = result
                status.update(label="Audit complete", state="complete", expanded=False)
            except Exception as err:
                status.update(label="Audit failed", state="error")
                st.error(str(err))

if "last_result" in st.session_state:
    r = st.session_state.last_result
    run_id = st.session_state.audit_run_id
    action_plan = r.get("action_plan", [])

    # Live calculation of ticked simulator actions before rendering gauge
    simulated_gain = sum(
        item["gain"]
        for item in action_plan
        if st.session_state.get("sim_" + str(run_id) + "_" + item["field"], False)
    )
    projected_score = min(100, r["total"] + simulated_gain)

    st.divider()

    g_col, m_col = st.columns([1.45, 1.0], gap="medium")
    with g_col:
        st.plotly_chart(
            build_speedometer(projected_score, r["total"]),
            use_container_width=True,
            theme="streamlit",
        )
        if simulated_gain > 0:
            st.caption(
                f"Simulating **+{simulated_gain} pts** over audited baseline ({r['total']} / 100). "
                "Green marker = 80 Bid-Ready threshold."
            )
        else:
            st.caption("Green marker = 80 / 100 Bid-Ready threshold. Tick fixes in Tab 1 to simulate your uplift.")
    with m_col:
        st.metric("Audited Baseline Score", f"{r['total']} / 100")
        st.metric("Projected Score (Simulator)", f"{projected_score} / 100", f"+{simulated_gain} pts" if simulated_gain else None)
        st.metric("Automated Quality Check", "Refined & Verified" if r["rework_triggered"] else "Verified First Pass")

    st.info(f"**Recommended Rollout Strategy:** {r['fixed_strategy']}")
    st.warning(f"**#1 Priority Fix Before Submitting:** {r['priority_fix']}")

    t1, t2, t3, t4 = st.tabs([
        "1. Score Lift Plan & Breakdown",
        "2. Executive Summary & Thematic Review",
        "3. AI Quality Gate & Audit Trail",
        "4. Export Brief",
    ])

    with t1:
        st.subheader("Credit-Score Action Plan (Simulate Fixes Live)")
        st.caption(
            "Claims without proof earn partial credit (STATED). Tick any action below to see "
            "its exact point uplift reflected live on the speedometer above."
        )

        if not action_plan:
            st.success("Every evidence check is verified at full credit (100 / 100).")
        else:
            top_3_gain = sum(item["gain"] for item in action_plan[:3])
            st.write(
                f"**Quick win:** Closing your top 3 gaps adds **+{top_3_gain} pts** "
                f"(`{r['total']} -> {min(100, r['total'] + top_3_gain)} / 100`)."
            )
            for item in action_plan:
                tag = "PARTIAL" if item["status"] == "STATED" else "MISSING"
                cb_label = (
                    f"**+{item['gain']} pts** — {item['title']} "
                    f"`{tag}: {item['earned']}/{item['max_pts']}` — {item['action']}"
                )
                st.checkbox(
                    cb_label,
                    key="sim_" + str(run_id) + "_" + item["field"],
                )

        st.divider()
        st.subheader("Category Breakdown")
        for label, pts in r["scores"].items():
            max_pts = int(label.split("(/")[1].replace(")", ""))
            st.write(f"**{label}** — `{pts} / {max_pts}`")
            st.progress(pts / max_pts)

        if "checklist" in r:
            with st.expander("View Full 18-Point Evidence Rubric (ABSENT / STATED / VERIFIED)"):
                for item in r["checklist"]:
                    st.write(
                        f"`{item['status']:<8}` **{item['earned']}/{item['max_pts']} pts** — "
                        f"**{item['title']}** (`{item['metric_id']}`)"
                    )

    with t2:
        col_a, col_b = st.columns(2, gap="medium")
        with col_a:
            with st.container(border=True):
                st.subheader("High-Level Compliance Summary")
                st.caption("UK PPN 026 & Procurement Act 2023 Section 71")
                st.divider()
                st.markdown(r["summary_report"])
        with col_b:
            with st.container(border=True):
                st.subheader("Thematic Delivery & Governance Review")
                st.caption("Operations, ERP Readiness, Risk & Commercial Terms")
                st.divider()
                st.markdown(r["thematic_report"])

    with t3:
        st.caption("Technical transparency log: deterministic routing + 3-agent self-correcting verification.")
        st.subheader("Quality Gate Verification History")
        for entry in r["critic_history"]:
            st.markdown(entry)
        st.subheader("Model Execution & Failover Trace")
        for line in r["trace_log"]:
            st.code(line, language="text")

    with t4:
        action_lines = "\n".join(
            f"- **+{i['gain']} pts** ({i['status']} {i['earned']}/{i['max_pts']}): {i['title']} — {i['action']}"
            for i in action_plan
        )
        report_md = (
            f"# PPN 026 & Digital Procurement Readiness Brief\n\n"
            f"- **Overall Readiness Score:** {r['total']} / 100 ({r['band']})\n"
            f"- **Recommended Rollout Strategy:** {r['fixed_strategy']}\n"
            f"- **#1 Priority Fix:** {r['priority_fix']}\n\n"
            f"## Prioritised Score-Lift Action Plan\n{action_lines or 'No remaining evidence gaps.'}\n\n"
            f"## High-Level Compliance Summary\n{r['summary_report']}\n\n"
            f"## Thematic Delivery & Governance Review\n{r['thematic_report']}\n"
        )
        st.download_button(
            "Download Executive Brief (.md)",
            data=report_md,
            file_name="ppn026_readiness_brief.md",
            mime="text/markdown",
        )
