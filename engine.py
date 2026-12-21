import time
from typing import Literal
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
- Outcome 2 (Skills): 2a training/retraining (e.g. apprenticeships), 2b in-work progression, 2c targeted talent pipeline (16-24 NEETs, care leavers, disability/long-term health).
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

Tier = Literal["ABSENT", "STATED", "VERIFIED"]


class EvidenceDepthRubric(BaseModel):
    job_creation_plan: Tier = Field(
        description="Job count + contract type + recruitment timeline/retention. STATED if count only or missing timeline/retention."
    )
    fair_pay_and_conditions: Tier = Field(
        description="Pay above minimum wage (e.g. Real Living Wage) + fair/flexible working + payroll/accreditation proof. STATED if promised without verification."
    )
    accredited_training_and_progression: Tier = Field(
        description="Accredited training/apprenticeship level + named awarding body/funding + dated in-work progression milestones. STATED if level or count only."
    )
    priority_cohorts_targeted: Tier = Field(
        description="ABSENT for generic 'disadvantaged groups'. STATED if specific cohorts (NEETs, care leavers, disability) named. VERIFIED if cohorts + % share + referral route."
    )
    external_delivery_partners: Tier = Field(
        description="VERIFIED only if actual organisation names + signed MOU/confirmed referral agreement. STATED if generic ('two named authorities', 'a charity')."
    )
    monitoring_cadence_and_baselines: Tier = Field(
        description="Tracking frequency + named starting baselines for additionality. STATED if frequency given without baselines."
    )
    operational_post_award_owner: Tier = Field(
        description="ABSENT if owned by pre-award Bid Manager. STATED if operational role named. VERIFIED if operational role + handover date + RACI/deputy."
    )
    prime_erp_integration: Tier = Field(
        description="ABSENT for spreadsheets/emails. STATED if ERP/API mentioned. VERIFIED only if data fields, validation rules, and UAT/cutover timeline specified."
    )
    pa23_annual_kpi_publication: Tier = Field(
        description="ABSENT if unverified £ proxy claim or no PA23 plan. STATED if PA23 s.71 annual KPI reporting mentioned. VERIFIED if audit trail + external assurance + publication format."
    )
    low_burden_sme_intake: Tier = Field(
        description="ABSENT for manual Excel/heavy portals. STATED if simple intake form described. VERIFIED if exact fields + completion time + onboarding guide."
    )
    pilot_or_phased_rollout: Tier = Field(
        description="STATED if pilot duration/volume given. VERIFIED only if pilot duration + pass/fail exit and scale-up criteria defined."
    )
    avoids_duplicate_portals: Tier = Field(
        description="STATED if avoiding standalone portals mentioned. VERIFIED if explicitly commits SMEs do not need API-ready ERPs or duplicate logins plus alternative access."
    )
    scope_and_budget_baseline: Tier = Field(
        description="STATED if contract value, duration, and SME count given. VERIFIED if dedicated delivery budget/resourcing costing also included."
    )
    prime_led_accountability: Tier = Field(
        description="ABSENT if passively 'encouraging' SMEs. STATED if prime leads delivery. VERIFIED if prime accountability + dropout/non-delivery contingency plan."
    )
    validated_digital_capture: Tier = Field(
        description="ABSENT for manually emailed spreadsheets. STATED if digital capture stated. VERIFIED if automated validation rules + timestamped audit logging."
    )
    fair_non_punitive_remedies: Tier = Field(
        description="ABSENT if payment retentions or penalties imposed. STATED if retentions excluded. VERIFIED if retentions excluded + proportional contractual remedy defined."
    )
    remediation_window: Tier = Field(
        description="STATED if cure window duration stated (e.g. 30 days). VERIFIED if duration + escalation/root-cause support steps defined."
    )
    joint_governance_forums: Tier = Field(
        description="STATED if recurring joint workshops mentioned. VERIFIED if cadence + agenda/action-tracking/supplier feedback loop defined."
    )
    priority_fix: str = Field(
        description="1 crisp executive sentence naming the single highest-value evidence gap to close next."
    )


# Weight totals: 20 + 15 + 20 + 15 + 15 + 15 = 100 pts
# metric_id prepares each row cleanly for future post-award Planned vs. Actual tracking
RUBRIC_META = [
    {
        "field": "job_creation_plan",
        "metric_id": "SV-1A-JOBS",
        "category": "PPN 026 Delivery Plan (/20)",
        "title": "Job creation, contract type & retention",
        "stated_pts": 3,
        "max_pts": 6,
        "action": "Specify exact job count, permanent/fixed-term status, start timeline, and 12-month retention plan.",
    },
    {
        "field": "fair_pay_and_conditions",
        "metric_id": "SV-1BC-PAY",
        "category": "PPN 026 Delivery Plan (/20)",
        "title": "Fair pay above minimum wage & conditions",
        "stated_pts": 3,
        "max_pts": 6,
        "action": "Commit to Real Living Wage or above plus flexible working, verified via payroll checks or accreditation.",
    },
    {
        "field": "accredited_training_and_progression",
        "metric_id": "SV-2AB-SKILLS",
        "category": "PPN 026 Delivery Plan (/20)",
        "title": "Accredited training & in-work progression",
        "stated_pts": 4,
        "max_pts": 8,
        "action": "Name qualification level, awarding body/funding route, and dated progression milestones.",
    },
    {
        "field": "priority_cohorts_targeted",
        "metric_id": "SV-2C-COHORT",
        "category": "Priority Cohorts & Social Impact (/15)",
        "title": "Specific priority cohorts & target share",
        "stated_pts": 2,
        "max_pts": 6,
        "action": "Replace generic 'disadvantaged groups' with named cohorts (NEETs, care leavers, disability), % share, and referral route.",
    },
    {
        "field": "external_delivery_partners",
        "metric_id": "SV-2C-PARTNER",
        "category": "Priority Cohorts & Social Impact (/15)",
        "title": "Named delivery partners & signed MOUs",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Name specific local authorities, charities, or colleges and attach signed letters of intent or MOUs.",
    },
    {
        "field": "monitoring_cadence_and_baselines",
        "metric_id": "SV-GOV-BASE",
        "category": "Priority Cohorts & Social Impact (/15)",
        "title": "Monitoring cadence & additionality baselines",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "State recurring tracking frequency plus pre-contract baseline counts to prove genuine additionality.",
    },
    {
        "field": "operational_post_award_owner",
        "metric_id": "OPS-OWNER",
        "category": "ERP & PA23 s.71 Auditability (/20)",
        "title": "Operational post-award owner & handover",
        "stated_pts": 3,
        "max_pts": 6,
        "action": "Move tracking off the Bid Manager to a named Operations Lead with signature-date handover and RACI/deputy.",
    },
    {
        "field": "prime_erp_integration",
        "metric_id": "OPS-ERP",
        "category": "ERP & PA23 s.71 Auditability (/20)",
        "title": "Core ERP integration schema & test plan",
        "stated_pts": 4,
        "max_pts": 8,
        "action": "Document exact data fields feeding the prime's core ERP, validation rules, and UAT/go-live dates.",
    },
    {
        "field": "pa23_annual_kpi_publication",
        "metric_id": "PA23-S71",
        "category": "ERP & PA23 s.71 Auditability (/20)",
        "title": "PA23 s.71 annual KPI assurance pack",
        "stated_pts": 3,
        "max_pts": 6,
        "action": "Remove unverified headline £ claims and specify PA23 s.71 annual KPI format, evidence pack, and audit assurance.",
    },
    {
        "field": "low_burden_sme_intake",
        "metric_id": "SME-INTAKE",
        "category": "SME Inclusion & Feasibility (/15)",
        "title": "Low-burden standardised SME intake",
        "stated_pts": 3,
        "max_pts": 6,
        "action": "List the exact minimal input fields, expected completion time, and 1-page SME onboarding guide.",
    },
    {
        "field": "pilot_or_phased_rollout",
        "metric_id": "SME-PILOT",
        "category": "SME Inclusion & Feasibility (/15)",
        "title": "Pilot scope & scale-up exit gates",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Define pilot duration/event count plus objective pass/fail exit criteria before scaling across all SMEs.",
    },
    {
        "field": "avoids_duplicate_portals",
        "metric_id": "SME-ACCESS",
        "category": "SME Inclusion & Feasibility (/15)",
        "title": "No duplicate portals or SME ERP mandates",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Explicitly rule out duplicate supplier portals and provide low-tech access without assuming SME API readiness.",
    },
    {
        "field": "scope_and_budget_baseline",
        "metric_id": "RISK-BUDGET",
        "category": "Delivery Risk Resilience (/15)",
        "title": "Contract scope & dedicated delivery budget",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Pair contract value, duration, and SME count with an explicit delivery budget and resource costing.",
    },
    {
        "field": "prime_led_accountability",
        "metric_id": "RISK-CONTINGENCY",
        "category": "Delivery Risk Resilience (/15)",
        "title": "Prime ownership & supplier-gap contingency",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Replace passive SME 'encouragement' with direct prime obligations and a backup plan if a supplier drops out.",
    },
    {
        "field": "validated_digital_capture",
        "metric_id": "RISK-DATA",
        "category": "Delivery Risk Resilience (/15)",
        "title": "Validated digital capture & audit logs",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Replace emailed Excel trackers with validated digital inputs featuring anomaly checks and timestamped audit logs.",
    },
    {
        "field": "fair_non_punitive_remedies",
        "metric_id": "COM-REMEDY",
        "category": "Commercial & Contract Balance (/15)",
        "title": "Fair, non-punitive contractual remedies",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Remove punitive payment retentions and replace them with proportional, agreed KPI remedy clauses.",
    },
    {
        "field": "remediation_window",
        "metric_id": "COM-CURE",
        "category": "Commercial & Contract Balance (/15)",
        "title": "Collaborative cure window & escalation",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Define a 30-day data-remediation window plus clear escalation and root-cause support steps.",
    },
    {
        "field": "joint_governance_forums",
        "metric_id": "COM-FORUM",
        "category": "Commercial & Contract Balance (/15)",
        "title": "Joint supplier review forums & feedback",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Set recurring joint review workshops with a published agenda, action log, and supplier feedback loop.",
    },
]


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


def _score_rubric(rubric_result):
    scores = {}
    checklist_rows = []
    action_plan = []

    for item in RUBRIC_META:
        cat = item["category"]
        if cat not in scores:
            scores[cat] = 0

        status = getattr(rubric_result, item["field"])
        if status == "VERIFIED":
            earned = item["max_pts"]
        elif status == "STATED":
            earned = item["stated_pts"]
        else:
            earned = 0

        scores[cat] += earned
        gain = item["max_pts"] - earned

        row = {
            "field": item["field"],
            "metric_id": item["metric_id"],
            "category": cat,
            "title": item["title"],
            "status": status,
            "earned": earned,
            "max_pts": item["max_pts"],
            "gain": gain,
            "action": item["action"],
        }
        checklist_rows.append(row)
        if gain > 0:
            action_plan.append(row)

    action_plan.sort(key=lambda x: (-x["gain"], -x["max_pts"]))
    return scores, checklist_rows, action_plan


def get_band_label(total):
    if total >= 80:
        return "GOOD (Bid-Ready)"
    if total >= 60:
        return "APPROACHING TARGET (Close Evidence Gaps)"
    if total >= 40:
        return "REQUIRES IMPROVEMENT (Operational Misalignment)"
    return "INADEQUATE (High PA23 Exclusion Risk)"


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
        "- (bullet points listing only evidenced PPN 026 criteria with accurate code mapping)\n"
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

    notify("Step 5/5: Running 3-tier evidence-depth rubric & credit-score uplift plan...")
    scorer_sop = (
        "You are a harsh, literal UK Public Procurement Evaluator scoring an evidence pack.\n"
        "Classify every field strictly as ABSENT, STATED, or VERIFIED based ONLY on explicit text in ORIGINAL BID:\n"
        "- ABSENT: Missing, vague, generic, or contradicted by risky practices (e.g. emailed Excel, payment retentions, Bid Manager owner).\n"
        "- STATED: Claimed or promised with partial specifics, OR mentioning intent/buzzwords ('via API', 'named authorities', 'clear progression') WITHOUT verifiable proof.\n"
        "- VERIFIED: Reserved strictly for concrete, auditable delivery evidence containing specific names, MOUs/standards, timelines, validation rules, budgets, or binding remedies.\n"
        "Short summaries almost never earn VERIFIED across most fields."
    )
    scorer_input = (
        "RECOMMENDED ROLLOUT STRATEGY:\n" + fixed_strategy + "\n\n"
        "ORIGINAL BID:\n" + bid_text
    )
    rubric_result = _ask_ai_structured(
        client,
        scorer_sop,
        scorer_input,
        EvidenceDepthRubric,
        trace_log,
        "Scorer (3-Tier Weighted)",
    )

    scores, checklist_rows, action_plan = _score_rubric(rubric_result)
    total = sum(scores.values())
    band = get_band_label(total)

    return {
        "fixed_strategy": fixed_strategy,
        "summary_report": summary_report,
        "thematic_report": thematic_report,
        "critic_history": critic_history,
        "rework_triggered": rework_triggered,
        "scores": scores,
        "checklist": checklist_rows,
        "action_plan": action_plan,
        "total": total,
        "band": band,
        "priority_fix": rubric_result.priority_fix,
        "trace_log": trace_log,
    }
