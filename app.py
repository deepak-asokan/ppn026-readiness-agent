import os
import streamlit as st
from pypdf import PdfReader
from engine import run_full_audit

st.set_page_config(
    page_title="PPN 026 & Digital Procurement Readiness Auditor",
    layout="wide",
)

# Theme-aware executive styling (adapts automatically to Dark Mode & Light Mode)
st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; max-width: 1100px; }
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
        font-size: 1.9rem;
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


if "bid_input" not in st.
