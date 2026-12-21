import os
import streamlit as st
from pypdf import PdfReader
from engine import run_full_audit

st.set_page_config(
    page_title="PPN 026 & Digital Procurement Readiness Auditor",
    layout="wide",
)

# Minimalist monochrome / slate executive styling
st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; max-width: 1080px; }
    h1, h2, h3 { color: #0F172A; letter-spacing: -0.02em; }
    .stMetric { border: 1px solid #CBD5E1; border-radius: 6px; padding: 0.75rem; background: #F8FAFC; }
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


if "bid_input" not in st.session_state:
    st.session_state.bid_input = WEAK_SAMPLE
if "run_count" not in st.session_state:
    st.session_state.run_count = 0

st.title("PPN 026 & Digital Procurement Readiness Auditor")
st.caption(
    "Self-Correcting Multi-Agent Diagnostic — UK PPN 026 (Jan 2027) × PA23 Section 71 × "
    "Peer-Reviewed SRSCM / SDEI & Tech Adoption Frameworks"
)

with st.sidebar:
    st.subheader("Supply & Tech Context")
    supply_complexity = st.selectbox(
        "Supply Complexity (Kraljic X-Axis)",
        ["Low", "High"],
        help="Low = abundant suppliers (Non-Critical/Leverage). High = scarce/specialist supply (Bottleneck/Strategic).",
    )
    tech_maturity = st.selectbox(
        "Technology Boundary",
        ["New", "Known"],
        help="New = emerging/unproven internally. Known = established ERP/platform.",
    )
    st.divider()
    st.caption(f"Demo audits used this session: **{st.session_state.run_count} / 5**")
    st.caption("Do not upload confidential client tenders on the public free demo.")

# Input controls: quick samples + optional PDF upload
c1, c2, c3 = st.columns([1.2, 1.2, 2.6])
with c1:
    if st.button("Load Weak Sample Bid", use_container_width=True):
        st.session_state.bid_input = WEAK_SAMPLE
with c2:
    if st.button("Load Strong Sample Bid", use_container_width=True):
        st.session_state.bid_input = STRONG_SAMPLE
with c3:
    pdf_file = st.file_uploader("Or upload a Bid / Policy PDF (optional)", type=["pdf"], label_visibility="collapsed")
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

if st.button("Run 3-Agent Readiness Audit", type="primary", disabled=limit_hit or not bid_text.strip()):
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Add it in Streamlit Cloud Secrets (or your local .env file).")
    else:
        with st.status("Running multi-agent workflow...", expanded=True) as status:
            try:
                result = run_full_audit(
                    api_key=api_key,
                    bid_text=bid_text,
                    supply_complexity=supply_complexity,
                    tech_maturity=tech_maturity,
                    progress=lambda msg: status.write(msg),
                )
                st.session_state.run_count += 1
                st.session_state.last_result = result
                status.update(label="Audit complete", state="complete", expanded=False)
            except Exception as err:
                status.update(label="Audit failed", state="error")
                st.error(str(err))

if "last_result" in st.session_state:
    r = st.session_state.last_result
    st.divider()

    m1, m2, m3 = st.columns(3)
    m1.metric("Readiness Score", f"{r['total']} / 100")
    m2.metric("PA23 s.71 KPI Band", r["band"].split(" (")[0])
    m3.metric("Quality Gate", "Rework -> Pass" if r["rework_triggered"] else "First-Time Pass")

    st.info(f"**Fixed Python Strategy (Zero AI):** {r['fixed_strategy']}")
    st.warning(f"**#1 Priority Fix Before Submitting:** {r['priority_fix']}")

    t1, t2, t3, t4 = st.tabs([
        "1. Score Breakdown",
        "2. PPN 026 & Ops Findings",
        "3. Quality Gate & System Trace",
        "4. Export Brief",
    ])

    with t1:
        for label, pts in r["scores"].items():
            max_pts = int(label.split("(/")[1].replace(")", ""))
            st.write(f"**{label}** — `{pts} / {max_pts}`")
            st.progress(pts / max_pts)

    with t2:
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Agent 1: PPN 026 & SROP")
            st.markdown(r["agent_1"])
        with col_b:
            st.subheader("Agent 2: Operations, Pitfalls & Clauses")
            st.markdown(r["agent_2"])

    with t3:
        st.subheader("Agent 3: Quality Gate History")
        for entry in r["critic_history"]:
            st.markdown(entry)
        st.subheader("Execution & Failover Trace")
        for line in r["trace_log"]:
            st.code(line, language="text")

    with t4:
        report_md = (
            f"# PPN 026 & Digital Procurement Readiness Brief\n\n"
            f"- **Total Score:** {r['total']} / 100 ({r['band']})\n"
            f"- **Fixed Strategy:** {r['fixed_strategy']}\n"
            f"- **#1 Priority Fix:** {r['priority_fix']}\n\n"
            f"## Agent 1 — Regulatory & SROP\n{r['agent_1']}\n\n"
            f"## Agent 2 — Operations, Pitfalls & Contract Clauses\n{r['agent_2']}\n"
        )
        st.download_button(
            "Download Executive Brief (.md)",
            data=report_md,
            file_name="ppn026_readiness_brief.md",
            mime="text/markdown",
        )
