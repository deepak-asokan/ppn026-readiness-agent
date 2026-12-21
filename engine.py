import time
from google import genai
from pydantic import BaseModel, Field

FAST_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
]

STRATEGY_TABLE = {
    ("Low", "New"): "EXPLORATIVE (Non-Critical/Leverage + New Tech): Low risk, High SDEI potential. Start with a 90-day / 5-event pilot before scaling.",
    ("Low", "Known"): "OPPORTUNISTIC (Non-Critical/Leverage + Known Tech): Medium risk. Watch for SDEI dilution as cost-cutting crowds out diversity.",
    ("High", "New"): "CAUTIONARY (Bottleneck + New Tech): High risk, Low SDEI potential. Protect supply continuity first; do not disrupt scarce suppliers.",
    ("High", "Known"): "COLLABORATIVE (Strategic + Known Tech): Medium risk. Keep core ERP as backbone; layer analytics strictly for joint risk visibility.",
}

RULEBOOK_PPN026 = """
UK PPN 026 (effective Jan 2027, replaces PPN 06/20 — NEVER cite PPN 06/20 or COVID-19):
- Scores concrete delivery plans, NOT raw pledges.
- Outcome 1 (Good Jobs): 1a create/retain jobs, 1b fair working conditions, 1c fair pay beyond minimum wage.
- Outcome 2 (Skills): 2a training/retraining, 2b in-work progression, 2c talent pipeline (16-24 NEETs, care leavers, disability/long-term health).
- PA23 Section 71: £5m+ contracts publish annual Social Value KPIs; failure risks discretionary exclusion.
"""

RULEBOOK_PHD = """
STRICTLY USE THESE EXACT DEFINITIONS — DO NOT INVENT OTHERS:
- JPSM 9 Pitfalls:
  P1: Complex supply chain mapping & collaboration requirements
  P2: Lack of mandated governance policies for technology & data
  P3: Exclusion due to constraints & rate of innovation (SMEs)
  P4: Digital divide causing shift of power to those with data (buyer opportunism)
  P5: Lack of business case & market pressure for adoption
  P6: Lack of digital foundation & clear vision for adoption (dark data)
  P7: Data falsification and developer integrity (mock compliance)
  P8: Lack of clarity on impact of technology on trust in buyer-supplier relationships
  P9: Skepticism in non-critical buyer-supplier relationships
- Ch. 4 Rule: Fix internal role ownership FIRST (move off Bid Manager). Layer APIs onto the PRIME's ERP — NEVER assume small SMEs have API-ready ERPs or force SMEs onto duplicate portals.
- Ch. 10 Rule: Balance Safeguarding clauses with Coordination clauses; NEVER use punitive retentions or unannounced audits that destroy trust.
"""


class AuditScorecard(BaseModel):
    ppn_mac_score: int = Field(description="0-20: PPN 026 delivery plan")
    srop_cohort_score: int = Field(description="0-15: Priority cohorts & SROP")
    erp_evidence_score: int = Field(description="0-20: ERP & PA23 s.71 readiness")
    sme_inclusion_score: int = Field(description="0-15: Low-burden SME onboarding")
    pitfall_resilience_score: int = Field(description="0-15: JPSM pitfalls P1-P9")
    contract_balance_score: int = Field(description="0-15: Ch.10 clause balance")
    priority_fix: str = Field(description="1 crisp sentence: #1 fix before bid")


def _ask_ai(client, sop, prompt_text, trace_log, step_label):
    for model_name in FAST_MODELS:
        start = time.time()
        try:
            res = client.interactions.create(
                model=model_name,
                system_instruction=sop,
                input=prompt_text,
                generation_config={"temperature": 0.1, "max_output_tokens": 800},
            )
            elapsed = round(time.time() - start, 1)
            trace_log.append(f"{step_label}: {model_name} ({elapsed}s)")
            return res.output_text
        except Exception:
            continue
    raise RuntimeError("All backup models are temporarily busy. Please try again in a minute.")


def _ask_ai_structured(client, sop, prompt_text, schema_class, trace_log, step_label):
    for model_name in FAST_MODELS:
        start = time.time()
        try:
            res = client.interactions.create(
                model=model_name,
                system_instruction=sop,
                input=prompt_text,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema_class.model_json_schema(),
                },
                generation_config={"temperature": 0.1},
            )
            elapsed = round(time.time() - start, 1)
            trace_log.append(f"{step_label}: {model_name} ({elapsed}s)")
            return schema_class.model_validate_json(res.output_text)
        except Exception:
            continue
    raise RuntimeError("All backup models failed to return structured JSON.")


def _clamp(val, max_pts):
    return max(0, min(int(val), max_pts))


def run_full_audit(api_key, bid_text, supply_complexity, tech_maturity, progress=None):
    """Runs the full 3-agent + Quality Gate + deterministic scoring pipeline."""
    client = genai.Client(api_key=api_key, http_options={"timeout": 20000})
    trace_log = []

    def notify(msg):
        if progress:
            progress(msg)

    # 1. Fixed Python Strategy Rule (0.0s, zero AI)
    notify("Station 1/5: Classifying Kraljic & Tech Adoption Strategy (fixed rule)...")
    fixed_strategy = STRATEGY_TABLE[(supply_complexity, tech_maturity)]

    # 2. Agent 1 — Regulatory & SROP
    notify("Station 2/5: Agent 1 auditing PPN 026 & SROP compliance...")
    agent_1_sop = (
        f"You are Agent 1: UK PPN 026 & SROP Auditor.\nFollow ONLY this rulebook:\n{RULEBOOK_PPN026}\n"
        "Keep it crisp (under 180 words). Output ONLY:\n"
        "- **EVIDENCED MACs:**\n- **TOP 3 GAPS:**\n- **1-LINE VERDICT:**"
    )
    agent_1_out = _ask_ai(client, agent_1_sop, bid_text, trace_log, "Agent 1 (PPN 026)")

    # 3. Agent 2 — Operations, ERP & Cascading Pitfalls
    notify("Station 3/5: Agent 2 diagnosing STS mismatch & cascading JPSM pitfalls...")
    agent_2_sop = (
        f"You are Agent 2: Operations, ERP Readiness & Pitfall Critic.\nDo NOT repeat Agent 1.\n"
        f"Follow ONLY these rules:\n{RULEBOOK_PHD}\nRespect the Fixed Strategy provided.\n"
        "Keep it crisp (under 220 words). Output ONLY:\n"
        "- **STS MISMATCH:**\n- **PITFALL CASCADE:** [trace cause -> effect using exact P1-P9 names]\n"
        "- **ERP & WORKFLOW FIX:**\n- **SAFEGUARDING CLAUSE:**\n- **COORDINATION CLAUSE:**"
    )
    agent_2_prompt = (
        f"FIXED STRATEGY: {fixed_strategy}\n\n"
        f"ORIGINAL BID:\n{bid_text}\n\n"
        f"AGENT 1 REPORT:\n{agent_1_out}"
    )
    final_ops_audit = _ask_ai(client, agent_2_sop, agent_2_prompt, trace_log, "Agent 2 (Ops Draft 1)")

    # 4. Agent 3 — Quality Gate Rework Loop (max 1 rework)
    notify("Station 4/5: Agent 3 inspecting output at Quality Gate...")
    agent_3_sop = (
        "You are Agent 3: Quality Gate Critic. Check Agent 2's draft against 3 strict rules:\n"
        "1. INTERNAL ROLE FIRST: Did Agent 2 fix internal ownership BEFORE adding software?\n"
        "2. REALISTIC FOR SMEs: Did Agent 2 layer tech onto the PRIME's ERP (NOT assume small SMEs have API-ready ERPs)?\n"
        "3. FACT-STRICT: Did Agent 2 stick only to facts in the bid?\n"
        "Start with EXACTLY one line: 'VERDICT: PASS' or 'VERDICT: REWORK'\n"
        "Then one line starting with 'FEEDBACK:' stating the exact fix needed (or 'All rules met')."
    )
    critic_history = []
    rework_triggered = False

    for check_num in range(1, 3):
        critic_out = _ask_ai(
            client,
            agent_3_sop,
            f"ORIGINAL BID:\n{bid_text}\n\nAGENT 2 DRAFT:\n{final_ops_audit}",
            trace_log,
            f"Agent 3 (Check #{check_num})",
        )
        critic_history.append(f"**Check #{check_num}:**\n{critic_out}")
        if "VERDICT: PASS" in critic_out:
            break
        if check_num == 1:
            rework_triggered = True
            notify("Station 4/5: Quality Gate triggered REWORK -> Agent 2 revising...")
            final_ops_audit = _ask_ai(
                client,
                agent_2_sop + "\nFix EVERY issue listed in CRITIC FEEDBACK.",
                f"{agent_2_prompt}\n\nPREVIOUS DRAFT:\n{final_ops_audit}\n\nCRITIC FEEDBACK:\n{critic_out}",
                trace_log,
                "Agent 2 (Rework)",
            )

    # 5. Structured Scorer + Deterministic Python Math
    notify("Station 5/5: Computing locked JSON scorecard & PA23 s.71 band...")
    scorer_sop = (
        "You are a strict UK Public Procurement Scorer. Grade the ORIGINAL BID using Agent 1 and Agent 2's "
        "approved findings. Score harshly where delivery plans, ERP evidence, or fair SME terms are missing."
    )
    scorer_input = f"ORIGINAL BID:\n{bid_text}\n\nAGENT 1:\n{agent_1_out}\n\nAPPROVED AGENT 2:\n{final_ops_audit}"
    card = _ask_ai_structured(client, scorer_sop, scorer_input, AuditScorecard, trace_log, "Scorer (JSON)")

    scores = {
        "PPN 026 Delivery (/20)": _clamp(card.ppn_mac_score, 20),
        "Cohorts & SROP (/15)": _clamp(card.srop_cohort_score, 15),
        "ERP & PA23 s.71 (/20)": _clamp(card.erp_evidence_score, 20),
        "SME Onboarding (/15)": _clamp(card.sme_inclusion_score, 15),
        "JPSM Pitfalls (/15)": _clamp(card.pitfall_resilience_score, 15),
        "Contract Balance (/15)": _clamp(card.contract_balance_score, 15),
    }
    total = sum(scores.values())

    if total >= 80:
        band = "GOOD (Bid-Ready)"
    elif total >= 60:
        band = "APPROACHING TARGET (Close ERP & SME Gaps)"
    elif total >= 40:
        band = "REQUIRES IMPROVEMENT (Design Incongruence)"
    else:
        band = "INADEQUATE (High PA23 Exclusion Risk)"

    return {
        "fixed_strategy": fixed_strategy,
        "agent_1": agent_1_out,
        "agent_2": final_ops_audit,
        "critic_history": critic_history,
        "rework_triggered": rework_triggered,
        "scores": scores,
        "total": total,
        "band": band,
        "priority_fix": card.priority_fix,
        "trace_log": trace_log,
    }
