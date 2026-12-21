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
    ("Low", "New"): "Explorative Pilot (Low Supply Complexity + New Tech): Low continuity risk with high social-value upside. Start with a 90-day / 5-event pilot before scaling.",
    ("Low", "Known"): "Opportunistic Rollout (Low Supply Complexity + Known Tech): Medium risk. Guard against cost-cutting eroding supplier diversity and inclusion targets.",
    ("High", "New"): "Cautionary Rollout (High Supply Complexity + New Tech): High continuity risk. Protect scarce Tier-2 supply first; avoid disruptive tech mandates.",
    ("High", "Known"): "Collaborative Integration (High Supply Complexity + Known Tech): Medium risk. Keep core ERP as the backbone and layer analytics strictly for joint visibility.",
}

RULEBOOK_PPN026 = """
UK PPN 026 (effective Jan 2027, replaces PPN 06/20 — NEVER cite PPN 06/20 or COVID-19):
- Scores concrete delivery plans, NOT raw pledges.
- Outcome 1 (Good Jobs): 1a create/retain jobs, 1b fair working conditions, 1c fair pay beyond minimum wage.
- Outcome 2 (Skills): 2a training/retraining, 2b in-work progression, 2c talent pipeline (16-24 NEETs, care leavers, disability/long-term health).
- PA23 Section 71: £5m+ contracts publish annual Social Value KPIs; failure risks discretionary exclusion.
- Check balance between internal workforce commitments and wider community/supply chain commitments.
"""

RULEBOOK_OPERATIONS = """
INTERNAL ANALYTICAL FRAMEWORKS (apply strictly, but write output in plain executive English):
- 9 Interdependent Implementation Challenges to diagnose:
  1. Complex multi-tier supply chain mapping & collaboration barriers
  2. Lack of mandated governance policies for technology & data
  3. SME exclusion due to resource constraints & pace of innovation
  4. Digital divide shifting power to buyers with data (buyer opportunism)
  5. Weak commercial business case & market pressure for adoption
  6. Weak digital foundation & disconnected spreadsheets ("dark data")
  7. Data falsification & tick-box mock compliance
  8. Erosion of buyer-supplier trust from intrusive technology
  9. Supplier scepticism in non-critical buyer-supplier relationships
- ERP & Process Rule: Fix internal role ownership FIRST (move post-award tracking off the Bid Manager). Layer lightweight integration onto the PRIME's ERP — NEVER assume small SMEs have API-ready ERPs or force SMEs onto duplicate portals.
- Contract Governance Rule: Balance fair contractual safeguards with collaborative supplier support; NEVER use punitive payment retentions or unannounced audits that destroy trust.
"""


class AuditScorecard(BaseModel):
    ppn_mac_score: int = Field(description="0-20: Concrete PPN 026 delivery plan")
    cohort_impact_score: int = Field(description="0-15: Priority cohorts & internal/external social impact")
    erp_evidence_score: int = Field(description="0-20: ERP & PA23 s.71 reporting auditability")
    sme_inclusion_score: int = Field(description="0-15: Realistic, low-burden SME onboarding")
    risk_resilience_score: int = Field(description="0-15: Protection against cascading implementation challenges")
    contract_balance_score: int = Field(description="0-15: Fair contractual safeguards + supplier collaboration")
    priority_fix: str = Field(description="1 crisp executive sentence: single highest-impact fix before submitting")


def _ask_ai(client, sop, prompt_text, trace_log, step_label):
    for model_name in FAST_MODELS:
        start = time.time()
        try:
            res = client.interactions.create(
                model=model_name,
                system_instruction=sop,
                input=prompt_text,
                generation_config={"temperature": 0.1, "max_output_tokens": 850},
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
    """Runs the 3-agent + Quality Gate + deterministic scoring pipeline."""
    client = genai.Client(api_key=api_key, http_options={"timeout": 20000})
    trace_log = []

    def notify(msg):
        if progress:
            progress(msg)

    # 1. Deterministic Strategy Rule (0.0s, zero AI)
    notify("Step 1/5: Classifying rollout strategy (deterministic rule)...")
    fixed_strategy = STRATEGY_TABLE[(supply_complexity, tech_maturity)]

    # 2. Agent 1 — High-Level Compliance Summary
    notify("Step 2/5: Reviewing UK PPN 026 & PA23 Section 71 compliance...")
    agent_1_sop = (
        f"You are a senior UK Public Procurement Compliance Reviewer.\nFollow ONLY this rulebook:\n{RULEBOOK_PPN026}\n"
        "Write in clear, concise executive English (under 180 words). Do NOT use academic jargon like 'SROP' or 'OSP/CSP'.\n"
        "Use EXACTLY these three Markdown headings:\n"
        "#### Evidenced Commitments\n"
        "- (bullet points listing only evidenced PPN 026 criteria)\n"
        "#### Critical Compliance Gaps\n"
        "1. (top 3 numbered gaps)\n"
        "#### Readiness Verdict\n"
        "(1 crisp sentence)"
    )
    summary_report = _ask_ai(client, agent_1_sop, bid_text, trace_log, "Agent 1 (Compliance Summary)")

    # 3. Agent 2 — Thematic Delivery & Governance Review
    notify("Step 3/5: Evaluating operational alignment, delivery risks & contract terms...")
    agent_2_sop = (
        f"You are a senior Operations, ERP & Supply Chain Governance Advisor.\n"
        f"Do NOT repeat the PPN 026 compliance list. Apply ONLY these rules:\n{RULEBOOK_OPERATIONS}\n"
        "Respect the Recommended Rollout Strategy provided.\n"
        "CRITICAL STYLE RULE: Write in plain executive English for bid directors and procurement leads. "
        "NEVER print academic jargon or internal codes such as 'STS', 'JPSM', 'SROP', 'Ch. 4', 'Ch. 10', or 'P1-P9'.\n"
        "Keep under 240 words. Use EXACTLY these five Markdown headings:\n"
        "#### People, Process & Tech Alignment\n"
        "(1-2 crisp sentences diagnosing where roles, tools, and supplier reality clash)\n"
        "#### Key Challenges & Knock-On Risks\n"
        "(1-2 crisp sentences tracing how one weakness triggers the next in plain English, e.g., A -> B -> C)\n"
        "#### Process & ERP Redesign\n"
        "(1-2 crisp sentences: fix internal ownership first, then practical ERP integration)\n"
        "#### Contractual Safeguards\n"
        "(1 crisp sentence: fair verification clause without punitive retentions)\n"
        "#### Supplier Collaboration\n"
        "(1 crisp sentence: practical SME support aligned to the rollout strategy)"
    )
    agent_2_prompt = (
        f"RECOMMENDED ROLLOUT STRATEGY: {fixed_strategy}\n\n"
        f"ORIGINAL BID:\n{bid_text}\n\n"
        f"COMPLIANCE SUMMARY:\n{summary_report}"
    )
    thematic_report = _ask_ai(client, agent_2_sop, agent_2_prompt, trace_log, "Agent 2 (Thematic Draft 1)")

    # 4. Agent 3 — Quality Gate Rework Loop (max 1 rework)
    notify("Step 4/5: Running automated Quality Gate checks...")
    agent_3_sop = (
        "You are a strict Quality Gate Critic. Inspect the Thematic Delivery Review against 4 rules:\n"
        "1. INTERNAL ROLE FIRST: Did it fix internal ownership BEFORE adding software?\n"
        "2. REALISTIC FOR SMEs: Did it layer tech onto the PRIME's ERP (NOT assume small SMEs have API-ready ERPs)?\n"
        "3. FACT-STRICT: Did it stick only to facts in the bid?\n"
        "4. PLAIN ENGLISH: Did it avoid jargon/codes like 'STS', 'JPSM', 'P1', 'P3', 'P4', 'P9', 'SROP'?\n"
        "Start with EXACTLY one line: 'VERDICT: PASS' or 'VERDICT: REWORK'\n"
        "Then one line starting with 'FEEDBACK:' stating the exact fix needed (or 'All rules met')."
    )
    critic_history = []
    rework_triggered = False

    for check_num in range(1, 3):
        critic_out = _ask_ai(
            client,
            agent_3_sop,
            f"ORIGINAL BID:\n{bid_text}\n\nTHEMATIC REVIEW DRAFT:\n{thematic_report}",
            trace_log,
            f"Agent 3 (Quality Gate #{check_num})",
        )
        critic_history.append(f"**Check #{check_num}:**\n{critic_out}")
        if "VERDICT: PASS" in critic_out:
            break
        if check_num == 1:
            rework_triggered = True
            notify("Step 4/5: Quality Gate flagged an issue -> refining thematic review...")
            thematic_report = _ask_ai(
                client,
                agent_2_sop + "\nFix EVERY issue listed in QUALITY GATE FEEDBACK.",
                f"{agent_2_prompt}\n\nPREVIOUS DRAFT:\n{thematic_report}\n\nQUALITY GATE FEEDBACK:\n{critic_out}",
                trace_log,
                "Agent 2 (Rework)",
            )

    # 5. Structured Scorer + Deterministic Python Math
    notify("Step 5/5: Calculating executive scorecard & PA23 s.71 risk band...")
    scorer_sop = (
        "You are a strict UK Public Procurement Scorer. Grade the ORIGINAL BID using the approved "
        "Compliance Summary and Thematic Review. Score harshly where delivery plans, ERP evidence, "
        "or fair SME terms are missing. Use plain executive English with no academic jargon."
    )
    scorer_input = f"ORIGINAL BID:\n{bid_text}\n\nSUMMARY:\n{summary_report}\n\nTHEMATIC REVIEW:\n{thematic_report}"
    card = _ask_ai_structured(client, scorer_sop, scorer_input, AuditScorecard, trace_log, "Scorer (Structured JSON)")

    scores = {
        "PPN 026 Delivery Plan (/20)": _clamp(card.ppn_mac_score, 20),
        "Priority Cohorts & Social Impact (/15)": _clamp(card.cohort_impact_score, 15),
        "ERP & PA23 s.71 Auditability (/20)": _clamp(card.erp_evidence_score, 20),
        "SME Inclusion & Feasibility (/15)": _clamp(card.sme_inclusion_score, 15),
        "Delivery Risk Resilience (/15)": _clamp(card.risk_resilience_score, 15),
        "Commercial & Contract Balance (/15)": _clamp(card.contract_balance_score, 15),
    }
    total = sum(scores.values())

    if total >= 80:
        band = "GOOD (Bid-Ready)"
    elif total >= 60:
        band = "APPROACHING TARGET (Close ERP & SME Gaps)"
    elif total >= 40:
        band = "REQUIRES IMPROVEMENT (Operational Misalignment)"
    else:
        band = "INADEQUATE (High PA23 Exclusion Risk)"

    return {
        "fixed_strategy": fixed_strategy,
        "summary_report": summary_report,
        "thematic_report": thematic_report,
        "critic_history": critic_history,
        "rework_triggered": rework_triggered,
        "scores": scores,
        "total": total,
        "band": band,
        "priority_fix": card.priority_fix,
        "trace_log": trace_log,
    }
