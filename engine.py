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
    ("Low", "New"): (
        "Explorative Pilot (Low Supply Complexity + New Tech): Low continuity risk "
        "with high social-value upside. Start with a 90-day / 5-event pilot before scaling."
    ),
    ("Low", "Known"): (
        "Opportunistic Rollout (Low Supply Complexity + Known Tech): Medium risk. "
        "Guard against cost-cutting eroding supplier diversity and inclusion targets."
    ),
    ("High", "New"): (
        "Cautionary Rollout (High Supply Complexity + New Tech): High continuity risk. "
        "Protect scarce Tier-2 supply first; avoid disruptive tech mandates."
    ),
    ("High", "Known"): (
        "Collaborative Integration (High Supply Complexity + Known Tech): Medium risk. "
        "Keep core ERP as the backbone and layer analytics strictly for joint visibility."
    ),
}

RULEBOOK_PPN026 = """
UK PPN 026 (effective Jan 2027, replaces PPN 06/20 - NEVER cite PPN 06/20 or COVID-19):
- Scores concrete delivery plans, NOT raw pledges.
- Outcome 1 (Good Jobs): 1a create/retain jobs, 1b fair working conditions, 1c fair pay beyond minimum wage.
- Outcome 2 (Skills): 2a training/retraining, 2b in-work progression, 2c talent pipeline (16-24 NEETs, care leavers, disability/long-term health).
- PA23 Section 71: £5m+ contracts publish annual Social Value KPIs; failure risks discretionary exclusion.
- Check balance between internal workforce commitments and wider community/supply chain commitments.
"""

RULEBOOK_OPERATIONS = """
INTERNAL ANALYTICAL FRAMEWORKS (apply strictly, write output in plain executive English):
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
- ERP & Process Rule: Fix internal role ownership FIRST (move post-award tracking off the Bid Manager). Layer lightweight integration onto the PRIME's ERP - NEVER assume small SMEs have API-ready ERPs or force SMEs onto duplicate portals.
- Contract Governance Rule: Balance fair contractual safeguards with collaborative supplier support; NEVER use punitive payment retentions or unannounced audits that destroy trust.
"""


class EvidenceChecklist(BaseModel):
    # 1. PPN 026 Delivery Plan (4 checks x 5 pts = 20)
    quantifies_jobs_and_training: bool = Field(
        description="True if bid gives specific numbers for jobs AND training/apprenticeships."
    )
    commits_fair_pay_and_conditions: bool = Field(
        description="True if bid commits to pay above minimum wage and fair/flexible conditions."
    )
    specifies_accredited_standards: bool = Field(
        description="True if bid names accredited qualifications or apprenticeship levels."
    )
    defines_permanent_and_progression: bool = Field(
        description="True if bid specifies employment security AND progression pathways."
    )

    # 2. Priority Cohorts & Social Impact (3 checks x 5 pts = 15)
    names_specific_priority_cohorts: bool = Field(
        description="True ONLY if specific cohorts named (NEETs, care leavers, disability)."
    )
    names_external_delivery_partners: bool = Field(
        description="True if bid names delivery partners or quantified cohort share targets."
    )
    defines_recurring_tracking_cadence: bool = Field(
        description="True if bid specifies a recurring tracking frequency and named role."
    )

    # 3. ERP & PA23 s.71 Auditability (4 checks x 5 pts = 20)
    assigns_operational_post_award_owner: bool = Field(
        description="True ONLY if post-award tracking sits with an operational role (not Bid Manager)."
    )
    integrates_with_prime_erp: bool = Field(
        description="True if data feeds into the prime contractor's core ERP or structured system."
    )
    supports_pa23_annual_kpi_reporting: bool = Field(
        description="True if reporting is structured for annual PA23 Section 71 KPI publication."
    )
    claims_unverified_proxy_pounds: bool = Field(
        description="RED FLAG: True ONLY if bid claims an unverified headline £ social value figure."
    )

    # 4. SME Inclusion & Feasibility (3 checks x 5 pts = 15)
    uses_low_burden_sme_intake: bool = Field(
        description="True if bid provides a minimal, standardised intake mechanism for SMEs."
    )
    uses_pilot_or_phased_rollout: bool = Field(
        description="True if bid uses a structured pilot or phased onboarding approach."
    )
    explicitly_avoids_duplicate_portals: bool = Field(
        description="True if bid explicitly avoids duplicate standalone portals for SMEs."
    )

    # 5. Delivery Risk Resilience (3 checks x 5 pts = 15)
    defines_contract_and_supply_scope: bool = Field(
        description="True if bid states contract value, duration, and subcontractor footprint."
    )
    relies_on_passive_sme_encouragement: bool = Field(
        description="RED FLAG: True ONLY if bid passively encourages SMEs without delivery mechanisms."
    )
    uses_manual_emailed_spreadsheets: bool = Field(
        description="RED FLAG: True ONLY if tracking relies on manually emailed Excel spreadsheets."
    )

    # 6. Commercial & Contract Balance (3 checks x 5 pts = 15)
    uses_punitive_payment_retentions: bool = Field(
        description="RED FLAG: True ONLY if bid imposes payment retention for late reporting."
    )
    includes_collaborative_remediation_window: bool = Field(
        description="True if bid includes a structured remediation/cure window for data gaps."
    )
    includes_joint_review_workshops: bool = Field(
        description="True if bid establishes recurring joint review workshops with suppliers."
    )

    priority_fix: str = Field(
        description="1 crisp executive sentence stating the #1 fix before submitting."
    )


def _ask_ai(client, sop, prompt_text, trace_log, step_label):
    for model_name in FAST_MODELS:
        start = time.time()
        try:
            res = client.interactions.create(
                model=model_name,
                system_instruction=sop,
                input=prompt_text,
                generation_config={"temperature": 0.0, "max_output_tokens": 850},
            )
            elapsed = round(time.time() - start, 1)
            trace_log.append(step_label + ": " + model_name + " (" + str(elapsed) + "s)")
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
                generation_config={"temperature": 0.0},
            )
            elapsed = round(time.time() - start, 1)
            trace_log.append(step_label + ": " + model_name + " (" + str(elapsed) + "s)")
            return schema_class.model_validate_json(res.output_text)
        except Exception:
            continue
    raise RuntimeError("All backup models failed to return structured JSON.")


def _score_checklist(c):
    rubric = {
        "PPN 026 Delivery Plan (/20)": [
            ("Quantifies job creation and training targets", c.quantifies_jobs_and_training),
            ("Commits to fair pay (above minimum wage) & working conditions", c.commits_fair_pay_and_conditions),
            ("Specifies accredited qualification or apprenticeship standards", c.specifies_accredited_standards),
            ("Defines employment security and in-work progression pathways", c.defines_permanent_and_progression),
        ],
        "Priority Cohorts & Social Impact (/15)": [
            ("Names specific priority cohorts (NEETs, care leavers, disability)", c.names_specific_priority_cohorts),
            ("Names concrete external delivery partners or cohort share targets", c.names_external_delivery_partners),
            ("Defines a recurring monitoring cadence and named owner", c.defines_recurring_tracking_cadence),
        ],
        "ERP & PA23 s.71 Auditability (/20)": [
            ("Assigns post-award tracking to an operational owner (not Bid Manager)", c.assigns_operational_post_award_owner),
            ("Integrates social value data into the prime's core ERP", c.integrates_with_prime_erp),
            ("Supports auditable annual PA23 Section 71 KPI reporting", c.supports_pa23_annual_kpi_reporting),
            ("Avoids unverified headline £ social value proxy claims", not c.claims_unverified_proxy_pounds),
        ],
        "SME Inclusion & Feasibility (/15)": [
            ("Provides a low-burden, standardised SME data intake mechanism", c.uses_low_burden_sme_intake),
            ("Uses a phased or pilot onboarding approach for subcontractors", c.uses_pilot_or_phased_rollout),
            ("Explicitly avoids duplicate standalone portals for SMEs", c.explicitly_avoids_duplicate_portals),
        ],
        "Delivery Risk Resilience (/15)": [
            ("Clearly defines contract value, duration, and supply-chain scope", c.defines_contract_and_supply_scope),
            ("Avoids passive reliance on merely encouraging subcontractors", not c.relies_on_passive_sme_encouragement),
            ("Avoids manual emailed Excel spreadsheet tracking", not c.uses_manual_emailed_spreadsheets),
        ],
        "Commercial & Contract Balance (/15)": [
            ("Avoids punitive payment retentions on subcontractor reporting", not c.uses_punitive_payment_retentions),
            ("Includes a fair collaborative remediation window for data gaps", c.includes_collaborative_remediation_window),
            ("Includes recurring joint review workshops with suppliers", c.includes_joint_review_workshops),
        ],
    }

    scores = {}
    checklist_rows = []
    for category, items in rubric.items():
        scores[category] = sum(5 for _, passed in items if passed)
        for label, passed in items:
            checklist_rows.append({"category": category, "check": label, "passed": passed})

    return scores, checklist_rows


def run_full_audit(api_key, bid_text, supply_complexity, tech_maturity, progress=None):
    client = genai.Client(api_key=api_key, http_options={"timeout": 20000})
    trace_log = []

    def notify(msg):
        if progress:
            progress(msg)

    notify("Step 1/5: Classifying rollout strategy (deterministic rule)...")
    fixed_strategy = STRATEGY_TABLE[(supply_complexity, tech_maturity)]

    notify("Step 2/5: Reviewing UK PPN 026 & PA23 Section 71 compliance...")
    agent_1_sop = (
        "You are a senior UK Public Procurement Compliance Reviewer.\n"
        "Follow ONLY this rulebook:\n" + RULEBOOK_PPN026 + "\n"
        "Write in clear executive English (under 180 words). Do NOT use jargon like 'SROP' or 'OSP/CSP'.\n"
        "Use EXACTLY these three Markdown headings:\n"
        "#### Evidenced Commitments\n"
        "- (bullet points listing only evidenced PPN 026 criteria)\n"
        "#### Critical Compliance Gaps\n"
        "1. (top 3 numbered gaps)\n"
        "#### Readiness Verdict\n"
        "(1 crisp sentence)"
    )
    summary_report = _ask_ai(client, agent_1_sop, bid_text, trace_log, "Agent 1 (Compliance Summary)")

    notify("Step 3/5: Evaluating operational alignment, delivery risks & contract terms...")
    agent_2_sop = (
        "You are a senior Operations, ERP & Supply Chain Governance Advisor.\n"
        "Do NOT repeat the PPN 026 compliance list. Apply ONLY these rules:\n" + RULEBOOK_OPERATIONS + "\n"
        "Respect the Recommended Rollout Strategy provided.\n"
        "Write in plain executive English. NEVER print jargon or codes such as 'STS', 'JPSM', 'SROP', 'Ch. 4', 'Ch. 10', or 'P1-P9'.\n"
        "Keep under 240 words. Use EXACTLY these five Markdown headings:\n"
        "#### People, Process & Tech Alignment\n"
        "(1-2 crisp sentences diagnosing where roles, tools, and supplier reality clash)\n"
        "#### Key Challenges & Knock-On Risks\n"
        "(1-2 crisp sentences tracing cause -> effect in plain English)\n"
        "#### Process & ERP Redesign\n"
        "(1-2 crisp sentences: fix internal ownership first, then practical ERP integration)\n"
        "#### Contractual Safeguards\n"
        "(1 crisp sentence: fair verification clause without punitive retentions)\n"
        "#### Supplier Collaboration\n"
        "(1 crisp sentence: practical SME support aligned to the rollout strategy)"
    )
    agent_2_prompt = (
        "RECOMMENDED ROLLOUT STRATEGY: " + fixed_strategy + "\n\n"
        "ORIGINAL BID:\n" + bid_text + "\n\n"
        "COMPLIANCE SUMMARY:\n" + summary_report
    )
    thematic_report = _ask_ai(client, agent_2_sop, agent_2_prompt, trace_log, "Agent 2 (Thematic Draft 1)")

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
        critic_prompt = (
            "ORIGINAL BID:\n" + bid_text + "\n\n"
            "THEMATIC REVIEW DRAFT:\n" + thematic_report
        )
        critic_out = _ask_ai(
            client,
            agent_3_sop,
            critic_prompt,
            trace_log,
            "Agent 3 (Quality Gate #" + str(check_num) + ")",
        )
        critic_history.append("**Check #" + str(check_num) + ":**\n" + critic_out)
        if "VERDICT: PASS" in critic_out:
            break
        if check_num == 1:
            rework_triggered = True
            notify("Step 4/5: Quality Gate flagged an issue -> refining thematic review...")
            rework_prompt = (
                agent_2_prompt + "\n\n"
                "PREVIOUS DRAFT:\n" + thematic_report + "\n\n"
                "QUALITY GATE FEEDBACK:\n" + critic_out
            )
            thematic_report = _ask_ai(
                client,
                agent_2_sop + "\nFix EVERY issue listed in QUALITY GATE FEEDBACK.",
                rework_prompt,
                trace_log,
                "Agent 2 (Rework)",
            )

    notify("Step 5/5: Running 20-point binary evidence rubric & deterministic scoring...")
    scorer_sop = (
        "You are a strict, literal UK Procurement Evidence Auditor. "
        "Evaluate EVERY boolean field strictly against what is explicitly written in the ORIGINAL BID. "
        "Never assume unstated facts: if a criterion is not explicitly evidenced, mark False. "
        "For RED FLAG fields, mark True ONLY if that negative practice is present in the bid."
    )
    scorer_input = (
        "RECOMMENDED ROLLOUT STRATEGY:\n" + fixed_strategy + "\n\n"
        "ORIGINAL BID:\n" + bid_text
    )
    checklist = _ask_ai_structured(
        client,
        scorer_sop,
        scorer_input,
        EvidenceChecklist,
        trace_log,
        "Scorer (20-Point Binary)",
    )

    scores, checklist_rows = _score_checklist(checklist)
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
        "checklist": checklist_rows,
        "total": total,
        "band": band,
        "priority_fix": checklist.priority_fix,
        "trace_log": trace_log,
    }
