import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pypdf import PdfReader
from annex_verifier import apply_annex_results, get_demo_annex_pdfs, verify_annex_pack
from engine import get_band_label, run_full_audit
from tracker import render_evm_tracker

MAX_ANNEX_FILES = 5
MAX_ANNEX_BYTES = 5 * 1024 * 1024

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

NHS_SAMPLE = (
    "Across this £11.2m, 4-year public hospital facilities maintenance contract covering 12 specialist "
    "Tier-2 SME subcontractors, we will deliver auditable outcomes under UK PPN 026 (Outcome 1: 1a, 1b, "
    "1c; Outcome 2: 2a, 2b, 2c). No unverified headline proxy £ social value figures are claimed. A "
    "ringfenced £185,000 social value delivery budget covers 0.5 FTE Operations Delivery Lead allocation "
    "(£105,000), SME onboarding and workshops (£32,000), and mentoring/workplace adjustments (£48,000), "
    "plus £48,000 from our existing Apprenticeship Levy account.\n\n"
    "We will create 8 permanent, full-time technician roles (starting by 1 June 2027, within 60 days of "
    "award), tracked via monthly HR attrition reviews against a 90% 12-month retention target. All directly "
    "employed roles pay at or above the current Real Living Wage—verified through our active Living Wage "
    "Foundation accreditation and quarterly automated payroll checks—with guaranteed minimum hours and "
    "flexible shift-swap options. We will also deliver 5 Level 3 Engineering Technician apprenticeships "
    "accredited by City & Guilds, with dated progression reviews at Months 6, 12, and 24 leading to "
    "permanent Level 4 technician grade eligibility.\n\n"
    "At least 50% of total opportunities (minimum 7 of 13 placements) are ringfenced for 16-24 NEETs, "
    "care leavers, and candidates with disabilities or long-term health conditions. Signed Memoranda of "
    "Understanding (dated November 2026) are in place with Westshire Borough Council Employment Hub, "
    "Bridgelink Care-Leaver Foundation, and Northfield Technical College for pre-vetted referrals and "
    "workplace mentoring. Monthly KPI tracking measures strict additionality against our verified "
    "pre-contract baseline: 0 existing roles assigned to this depot, 0 active Tier-2 apprenticeship "
    "placements, and 2% legacy priority-cohort representation.\n\n"
    "Pre-award Bid Manager involvement ends at contract signature (1 April 2027), with formal handover "
    "to our named Operations Delivery Lead (Deputy: Regional Contract Manager) under a signed RACI matrix. "
    "Our company retains prime-contractor accountability; if a Tier-2 subcontractor drops out or misses a "
    "milestone, unfilled placements transfer directly into our main depot intake within 45 days. Manual "
    "emailed Excel spreadsheets are replaced by direct integration into our core SAP S/4HANA ERP via an "
    "API capturing 4 mandatory fields (Role ID, Cohort Code, Wage Band Confirmation, Verified Hours/Month) "
    "with automated completeness and duplicate-ID checks plus immutable, timestamped audit logs. UAT "
    "completes by 15 May 2027 ahead of go-live on 1 June 2027. Annual Procurement Act 2023 Section 71 "
    "KPIs will be published in the Cabinet Office CSV/PDF schema, backed by payroll/enrolment evidence "
    "packs and an annual independent review by Harbour Assurance LLP.\n\n"
    "To protect SME capacity, we explicitly avoid duplicate standalone supplier portals and do not assume "
    "SMEs run API-ready ERPs. Subcontractors complete a 3-field web intake form (Headcount Placed, "
    "Training Hours, Apprenticeship Status) taking under 5 minutes per month, supported by a 1-page visual "
    "guide or an assisted check-in call during monthly progress meetings. Rollout begins with a 90-day / "
    "5-event pilot across 3 Tier-2 suppliers, requiring 3 pass/fail exit gates before scaling: >=90% "
    "on-time submissions, <5% validation errors, and >=4/5 supplier usability score. Punitive payment "
    "retentions and unannounced audits are strictly excluded in favour of proportional, non-financial KPI "
    "improvement notices. Any data discrepancy triggers a 30-day collaborative remediation window (Week 1 "
    "joint root-cause call, Weeks 2-3 guided resubmission support, Week 4 Contract Governance Board "
    "escalation only if unresolved), alongside quarterly joint review workshops with a published standing "
    "agenda, shared action log, and anonymous supplier feedback pulse."
)


def get_api_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.getenv("GEMINI_API_KEY", "")


def get_band_color(score):
    if score >= 80:
        return "#047857"
    if score >= 60:
        return "#1D4ED8"
    if score >= 40:
        return "#B45309"
    return "#B91C1C"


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
                {"range": [0, 40], "color": "rgba(185,28,28,0.15)"},
                {"range": [40, 60], "color": "rgba(180,83,9,0.15)"},
                {"range": [60, 80], "color": "rgba(29,78,216,0.15)"},
                {"range": [80, 100], "color": "rgba(4,120,87,0.15)"},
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
            "increasing": {"color": "#047857"},
            "decreasing": {"color": "#B91C1C"},
        }

    fig = go.Figure(go.Indicator(**indicator_kwargs))
    fig.update_layout(
        height=280,
        margin=dict(l=24, r=24, t=42, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def set_sample(text):
    st.session_state.bid_input = text
    st.session_state.pdf_notice = None


def clear_bid():
    st.session_state.bid_input = ""
    st.session_state.pdf_notice = None


if "bid_input" not in st.session_state:
    st.session_state.bid_input = WEAK_SAMPLE
if "run_count" not in st.session_state:
    st.session_state.run_count = 0
if "annex_run_count" not in st.session_state:
    st.session_state.annex_run_count = 0
if "audit_run_id" not in st.session_state:
    st.session_state.audit_run_id = 0
if "last_pdf_sig" not in st.session_state:
    st.session_state.last_pdf_sig = None
if "pdf_notice" not in st.session_state:
    st.session_state.pdf_notice = None
if "annex_result" not in st.session_state:
    st.session_state.annex_result = None

st.title("PPN 026 & Digital Procurement Readiness Suite")
st.caption(
    "Lifecycle control for UK PPN 026 (Jan 2027) and Procurement Act 2023 Section 71 — "
    "from pre-submission diagnostic and annex pre-screening to post-award Earned Value tracking."
)

mode = st.radio(
    "Workspace",
    ["Pre-Bid Readiness Auditor", "Post-Award Delivery Tracker (EVM)"],
    horizontal=True,
    label_visibility="collapsed",
)
st.divider()

if mode == "Post-Award Delivery Tracker (EVM)":
    render_evm_tracker()
    st.stop()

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
    with st.expander("Scoring Methodology"):
        st.caption(
            "21 evidence & loophole checks scored ABSENT / STATED / VERIFIED (max 85 pts), "
            "plus 5 Supporting Annex checks (3 pts each = 15 pts) held back until synthetic/test annexes are uploaded and screened."
        )
    st.divider()
    st.caption(f"Full audits used this session: **{st.session_state.run_count} / 5**")
    st.caption(f"Annex re-checks used this session: **{st.session_state.annex_run_count} / 5**")
    st.caption("Do not upload real confidential tenders, wet-ink signatures, or live DPIAs on this public demo.")

b1, b2, b3, b4 = st.columns([1.2, 1.3, 1.45, 0.9])
with b1:
    st.button(
        "Load Weak Sample",
        use_container_width=True,
        on_click=set_sample,
        args=(WEAK_SAMPLE,),
    )
with b2:
    st.button(
        "Load Strong Summary",
        use_container_width=True,
        on_click=set_sample,
        args=(STRONG_SAMPLE,),
    )
with b3:
    st.button(
        "Load NHS Detailed Pack",
        use_container_width=True,
        on_click=set_sample,
        args=(NHS_SAMPLE,),
    )
with b4:
    st.button(
        "Clear Text",
        use_container_width=True,
        on_click=clear_bid,
    )

pdf_file = st.file_uploader(
    "Optional: upload a Bid or Policy PDF to extract text into the box below",
    type=["pdf"],
)
if pdf_file is None:
    st.session_state.last_pdf_sig = None
else:
    pdf_sig = (pdf_file.name, pdf_file.size)
    if pdf_sig != st.session_state.last_pdf_sig:
        try:
            reader = PdfReader(pdf_file)
            extracted = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
            if extracted:
                st.session_state.bid_input = extracted[:12000]
                st.session_state.last_pdf_sig = pdf_sig
                st.session_state.pdf_notice = (
                    f"Loaded {len(reader.pages)} page(s) from {pdf_file.name} (first 12,000 characters)."
                )
            else:
                st.warning("No selectable text found in that PDF. Try pasting the bid text directly.")
                st.session_state.last_pdf_sig = pdf_sig
        except Exception as err:
            st.error(f"Could not read PDF: {type(err).__name__}")
            st.session_state.last_pdf_sig = pdf_sig

if st.session_state.pdf_notice:
    st.caption(st.session_state.pdf_notice)

bid_text = st.text_area(
    "Social Value Method Statement or Procurement Plan",
    key="bid_input",
    height=190,
    placeholder="Paste your Social Value Method Statement or tender response here...",
)

api_key = get_api_key()
limit_hit = st.session_state.run_count >= 5
annex_limit_hit = st.session_state.annex_run_count >= 5

valid_annexes = []
demo_payloads = get_demo_annex_pdfs()
with st.expander("Supporting Annexes (Optional — Pre-Screen to Unlock up to +15 pts DOC-ANNEX)"):
    st.caption(
        "Upload up to **5 fictional/redacted PDFs** (max 5 MB each): MOUs, Living Wage cert, "
        "RACI matrix, DPIA/data-sharing annex, and independent audit quote. "
        "Automated completeness & consistency pre-screening only — not legal verification."
    )
    annex_files = st.file_uploader(
        "Upload supporting annex PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        key="annex_uploader",
        label_visibility="collapsed",
    )
    if annex_files:
        if len(annex_files) > MAX_ANNEX_FILES:
            st.warning(f"Only the first {MAX_ANNEX_FILES} PDFs will be inspected.")
        for af in annex_files[:MAX_ANNEX_FILES]:
            raw_bytes = af.getvalue()
            if len(raw_bytes) > MAX_ANNEX_BYTES:
                st.warning(f"Skipped {af.name} (exceeds 5 MB demo limit).")
            else:
                valid_annexes.append((af.name, raw_bytes))
        if valid_annexes:
            st.caption("Ready to inspect: " + ", ".join(name for name, _ in valid_annexes))

    st.divider()
    st.caption(
        "**No PDFs handy?** Load the **NHS Detailed Pack** above, then test two built-in synthetic PDFs: "
        "one consistent signed MOU (`nhs_mou_consistent.pdf`) and one mismatched unsigned draft audit quote "
        "(`audit_quote_mismatched_unsigned.pdf`)."
    )
    d1, d2, d3 = st.columns([1.65, 1.0, 1.1])
    with d1:
        run_demo_annex_clicked = st.button(
            "Test Built-In Demo Annexes (2 PDFs)",
            disabled=annex_limit_hit or not bid_text.strip(),
            use_container_width=True,
            key="btn_demo_annex",
        )
    with d2:
        st.download_button(
            "Download MOU PDF",
            data=demo_payloads[0][1],
            file_name=demo_payloads[0][0],
            mime="application/pdf",
            use_container_width=True,
        )
    with d3:
        st.download_button(
            "Download Draft Quote",
            data=demo_payloads[1][1],
            file_name=demo_payloads[1][0],
            mime="application/pdf",
            use_container_width=True,
        )

btn_col1, btn_col2 = st.columns([1.2, 1.5])
with btn_col1:
    run_full_clicked = st.button(
        "Run Readiness Audit",
        type="primary",
        disabled=limit_hit or not bid_text.strip(),
        use_container_width=True,
    )
with btn_col2:
    run_annex_only_clicked = False
    if "base_result" in st.session_state and valid_annexes:
        run_annex_only_clicked = st.button(
            "Verify Uploaded Annexes Only (Saves Quota)",
            disabled=annex_limit_hit or not bid_text.strip(),
            use_container_width=True,
        )

if run_full_clicked:
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Add it in Streamlit Cloud Secrets (or your local .env file).")
    else:
        with st.status("Running readiness diagnostic...", expanded=True) as status:
            try:
                base_res = run_full_audit(
                    api_key=api_key,
                    bid_text=bid_text,
                    supply_complexity=supply_complexity,
                    tech_maturity=tech_maturity,
                    progress=lambda msg: status.write(msg),
                    has_evidence_pack=False,
                )
                st.session_state.base_result = base_res
                st.session_state.run_count += 1
                st.session_state.annex_result = None

                if valid_annexes and not annex_limit_hit:
                    status.write("Step 6/6: Pre-screening uploaded supporting annexes (DOC-ANNEX 15 pts)...")
                    annex_res = verify_annex_pack(
                        api_key=api_key,
                        bid_text=bid_text,
                        file_payloads=valid_annexes,
                        progress=lambda msg: status.write(msg),
                    )
                    st.session_state.annex_result = annex_res
                    st.session_state.annex_run_count += 1

                st.session_state.audit_run_id += 1
                status.update(label="Audit complete", state="complete", expanded=False)
            except Exception as err:
                status.update(label="Audit failed", state="error")
                st.error(str(err))

if run_annex_only_clicked:
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Add it in Streamlit Cloud Secrets (or your local .env file).")
    else:
        with st.status("Pre-screening uploaded supporting annexes...", expanded=True) as status:
            try:
                annex_res = verify_annex_pack(
                    api_key=api_key,
                    bid_text=bid_text,
                    file_payloads=valid_annexes,
                    progress=lambda msg: status.write(msg),
                )
                st.session_state.annex_result = annex_res
                st.session_state.annex_run_count += 1
                st.session_state.audit_run_id += 1
                status.update(label="Annex screening complete", state="complete", expanded=False)
            except Exception as err:
                status.update(label="Annex screening failed", state="error")
                st.error(str(err))

if run_demo_annex_clicked:
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Add it in Streamlit Cloud Secrets (or your local .env file).")
    elif "base_result" not in st.session_state and limit_hit:
        st.error("Full-audit session limit reached (5 / 5). Refresh the app to start a new session.")
    else:
        with st.status("Running built-in demo annex pre-screening (2 PDFs)...", expanded=True) as status:
            try:
                if "base_result" not in st.session_state:
                    base_res = run_full_audit(
                        api_key=api_key,
                        bid_text=bid_text,
                        supply_complexity=supply_complexity,
                        tech_maturity=tech_maturity,
                        progress=lambda msg: status.write(msg),
                        has_evidence_pack=False,
                    )
                    st.session_state.base_result = base_res
                    st.session_state.run_count += 1

                status.write("Pre-screening 2 built-in synthetic annex PDFs (DOC-ANNEX 15 pts)...")
                annex_res = verify_annex_pack(
                    api_key=api_key,
                    bid_text=bid_text,
                    file_payloads=demo_payloads,
                    progress=lambda msg: status.write(msg),
                )
                st.session_state.annex_result = annex_res
                st.session_state.annex_run_count += 1
                st.session_state.audit_run_id += 1
                status.update(label="Demo annex screening complete", state="complete", expanded=False)
            except Exception as err:
                status.update(label="Demo annex screening failed", state="error")
                st.error(str(err))

if "base_result" in st.session_state:
    r = apply_annex_results(st.session_state.base_result, st.session_state.annex_result)
    run_id = st.session_state.audit_run_id
    action_plan = r.get("action_plan", [])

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
                "Green line = 80 Bid-Ready."
            )
        elif r.get("has_annexes"):
            st.caption(
                f"Green line = 80 Bid-Ready · Annex gate unlocked **{r['annex_total']} / 15 pts** "
                f"(pending human sign-off). Mode: {r['annex_mode']}."
            )
        else:
            st.caption(
                "Green line = 80 Bid-Ready · Prose-only cap = 85 / 100. "
                "Upload supporting annexes above or tick fixes in Tab 1."
            )
    with m_col:
        st.metric("Audited Baseline Score", f"{r['total']} / 100")
        st.metric(
            "Projected Score (Simulator)",
            f"{projected_score} / 100",
            f"+{simulated_gain} pts" if simulated_gain else None,
        )
        st.metric(
            "Documentary Gate (DOC-ANNEX)",
            f"{r['annex_total']} / 15" if r.get("has_annexes") else "0 / 15 (No Annexes)",
        )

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
            st.success("All evidence and annex checks are consistent (pending final human sign-off).")
        else:
            top_3_gain = sum(item["gain"] for item in action_plan[:3])
            st.write(
                f"**Quick win:** Closing your top 3 gaps adds **+{top_3_gain} pts** "
                f"(`{r['total']} -> {min(100, r['total'] + top_3_gain)} / 100`)."
            )
            for item in action_plan:
                if item["metric_id"] == "DOC-ANNEX":
                    tag = "ANNEX GATE"
                elif item["metric_id"].startswith("ANNEX-"):
                    tag = "ANNEX CHECK"
                elif item["status"] == "STATED":
                    tag = "PARTIAL"
                else:
                    tag = "MISSING"
                cb_label = (
                    f"**+{item['gain']} pts** — {item['title']} "
                    f"`{tag}: {item['earned']}/{item['max_pts']}` — {item['action']}"
                )
                st.checkbox(
                    cb_label,
                    key="sim_" + str(run_id) + "_" + item["field"],
                )

        if r.get("annex_rows"):
            st.divider()
            st.subheader("Supporting Annex Pre-Screening (DOC-ANNEX: " + str(r["annex_total"]) + " / 15 pts)")
            st.caption(
                "Mode: **" + r["annex_mode"] + "** · Files checked: " + ", ".join(r["files_checked"]) + ". "
                "Human review is required to confirm legal validity, signature authenticity, and live registries."
            )
            annex_df = pd.DataFrame(
                [
                    {
                        "Metric ID": row["metric_id"],
                        "Annex Check": row["title"],
                        "Status": row["status"],
                        "Score": str(row["earned"]) + " / " + str(row["max_pts"]),
                        "Matched File": row["matched_file"],
                        "Extracted Excerpt": row["evidence_quote"],
                        "Issues / Next Step": row["issues"],
                    }
                    for row in r["annex_rows"]
                ]
            )
            st.dataframe(annex_df, hide_index=True, use_container_width=True)

        st.divider()
        st.subheader("Category Breakdown")
        for label, pts in r["scores"].items():
            max_pts = int(label.split("(/")[1].replace(")", ""))
            st.write(f"**{label}** — `{pts} / {max_pts}`")
            st.progress(pts / max_pts)

        if "checklist" in r:
            exp_label = (
                "View Full 26-Point Evidence Rubric (21 Checks + 5 Annex Checks)"
                if r.get("has_annexes")
                else "View Full 22-Point Evidence Rubric (21 Checks + 1 Documentary Gate)"
            )
            with st.expander(exp_label):
                for item in r["checklist"]:
                    st.write(
                        f"`{item['status']:<12}` **{item['earned']}/{item['max_pts']} pts** — "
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
        score_lines = "\n".join(f"- **{label}:** {pts}" for label, pts in r["scores"].items())
        action_lines = "\n".join(
            f"- **+{i['gain']} pts** ({i['status']} {i['earned']}/{i['max_pts']}): {i['title']} — {i['action']}"
            for i in action_plan
        )
        annex_section = ""
        if r.get("annex_rows"):
            annex_lines = "\n".join(
                f"- **`{row['metric_id']}` {row['title']} ({row['earned']}/{row['max_pts']} pts — {row['status']})**: "
                f"File: `{row['matched_file']}` | Excerpt: \"{row['evidence_quote']}\" | Notes: {row['issues']}"
                for row in r["annex_rows"]
            )
            annex_section = (
                "\n## Supporting Annex Pre-Screening (Human Sign-Off Required)\n"
                f"*Mode: {r['annex_mode']}*\n\n{annex_lines}\n"
            )
        report_md = (
            f"# PPN 026 & Digital Procurement Readiness Brief\n\n"
            f"- **Overall Readiness Score:** {r['total']} / 100 ({r['band']})\n"
            f"- **Recommended Rollout Strategy:** {r['fixed_strategy']}\n"
            f"- **#1 Priority Fix:** {r['priority_fix']}\n\n"
            f"## Category Score Breakdown\n{score_lines}\n"
            f"{annex_section}\n"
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
