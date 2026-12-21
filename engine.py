import concurrent.futures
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
- Diligence Blind-Spot Rule: Actively check for (a) UK GDPR / special-category data safeguards when storing disability or care-leaver codes in ERPs, (b) whether fair pay promises exclude Tier-2 subcontractors, and (c) whether FTE rates account for UK employer on-costs and independent audit fees are separately budgeted.
"""

Tier = Literal["ABSENT", "STATED", "VERIFIED"]


class EvidenceDepthRubric(BaseModel):
    job_creation_plan: Tier = Field(
        description="Job count + contract type + timeline/retention. STATED if missing timeline/retention."
    )
    fair_pay_and_conditions: Tier = Field(
        description="Pay above minimum wage + fair/flexible working + payroll/accreditation proof."
    )
    accredited_training_and_progression: Tier = Field(
        description="Accredited level + awarding body/funding + dated progression milestones."
    )
    priority_cohorts_targeted: Tier = Field(
        description="ABSENT for generic 'disadvantaged groups'. VERIFIED needs named cohorts + % share + referral route."
    )
    external_delivery_partners: Tier = Field(
        description="VERIFIED only if actual organisation names + signed MOU/confirmed agreement."
    )
    monitoring_cadence_and_baselines: Tier = Field(
        description="Tracking frequency + pre-contract baselines for additionality."
    )
    operational_post_award_owner: Tier = Field(
        description="ABSENT if Bid Manager. VERIFIED needs operational role + handover date + RACI/deputy."
    )
    prime_erp_integration: Tier = Field(
        description="ABSENT for spreadsheets. VERIFIED needs data fields, validation rules, and UAT/go-live dates."
    )
    pa23_annual_kpi_publication: Tier = Field(
        description="ABSENT for unverified £ proxy. VERIFIED needs format + evidence pack + independent assurance."
    )
    low_burden_sme_intake: Tier = Field(
        description="ABSENT for manual Excel/heavy portals. VERIFIED needs exact fields + completion time + guide."
    )
    pilot_or_phased_rollout: Tier = Field(
        description="VERIFIED needs pilot duration/volume + objective pass/fail exit gates."
    )
    avoids_duplicate_portals: Tier = Field(
        description="VERIFIED if explicitly rules out duplicate portals/SME API ERPs plus low-tech access."
    )
    scope_and_budget_baseline: Tier = Field(
        description="STATED for value/duration/SME count. VERIFIED adds dedicated delivery budget/costing."
    )
    prime_led_accountability: Tier = Field(
        description="ABSENT if passively 'encouraging' SMEs. VERIFIED adds dropout contingency plan."
    )
    validated_digital_capture: Tier = Field(
        description="ABSENT for emailed spreadsheets. VERIFIED needs validation rules + timestamped audit logs."
    )
    fair_non_punitive_remedies: Tier = Field(
        description="ABSENT for payment retentions. VERIFIED excludes retentions + defines proportional remedy."
    )
    remediation_window: Tier = Field(
        description="VERIFIED needs cure duration + escalation/root-cause support steps."
    )
    joint_governance_forums: Tier = Field(
        description="VERIFIED needs cadence + agenda/action log/supplier feedback loop."
    )
    gdpr_special_category_safeguards: Tier = Field(
        description="ADVERSARIAL: ABSENT if bid tracks disability/care-leaver/cohort codes without explicit UK GDPR lawful basis, anonymisation/pseudonymisation, DPIA, and data-sharing agreement."
    )
    tier2_fair_pay_flowdown: Tier = Field(
        description="ADVERSARIAL: ABSENT if fair pay/Living Wage covers ONLY 'directly employed' staff or ignores subcontractors. VERIFIED only if explicitly flowed down and verified across Tier-2 SMEs."
    )
    budget_and_audit_fee_realism: Tier = Field(
        description="ADVERSARIAL: ABSENT if FTE budget looks understated for multi-year UK employer on-costs (e.g. ~£26k/yr for 0.5 FTE) or external assurance/audit fees are omitted. VERIFIED only if realistic on-costs AND audit fees are separately itemised."
    )
    priority_fix: str = Field(
        description="1 crisp sentence naming the single highest-value loophole or missing evidence gap to close next."
    )


# Narrative rubric totals 70 pts + Adversarial Loophole Checks 15 pts = 85 pts prose-only max.
# Documentary Verification Gate adds the final 15 pts purely in Python (100 pts total).
RUBRIC_META = [
    {
        "field": "job_creation_plan",
        "metric_id": "SV-1A-JOBS",
        "category": "PPN 026 Delivery Plan (/14)",
        "title": "Job creation, contract type & retention",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Specify exact job count, permanent/fixed-term status, start timeline, and 12-month retention plan.",
    },
    {
        "field": "fair_pay_and_conditions",
        "metric_id": "SV-1BC-PAY",
        "category": "PPN 026 Delivery Plan (/14)",
        "title": "Fair pay above minimum wage & conditions",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Commit to Real Living Wage or above plus flexible working, verified via payroll checks or accreditation.",
    },
    {
        "field": "accredited_training_and_progression",
        "metric_id": "SV-2AB-SKILLS",
        "category": "PPN 026 Delivery Plan (/14)",
        "title": "Accredited training & in-work progression",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Name qualification level, awarding body/funding route, and dated progression milestones.",
    },
    {
        "field": "priority_cohorts_targeted",
        "metric_id": "SV-2C-COHORT",
        "category": "Priority Cohorts & Social Impact (/12)",
        "title": "Specific priority cohorts & target share",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Replace generic 'disadvantaged groups' with named cohorts (NEETs, care leavers, disability), % share, and referral route.",
    },
    {
        "field": "external_delivery_partners",
        "metric_id": "SV-2C-PARTNER",
        "category": "Priority Cohorts & Social Impact (/12)",
        "title": "Named delivery partners & signed MOUs",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Name specific local authorities, charities, or colleges with confirmed referral agreements or MOUs.",
    },
    {
        "field": "monitoring_cadence_and_baselines",
        "metric_id": "SV-GOV-BASE",
        "category": "Priority Cohorts & Social Impact (/12)",
        "title": "Monitoring cadence & additionality baselines",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "State recurring tracking frequency plus pre-contract baseline counts to prove genuine additionality.",
    },
    {
        "field": "operational_post_award_owner",
        "metric_id": "OPS-OWNER",
        "category": "ERP & PA23 s.71 Auditability (/14)",
        "title": "Operational post-award owner & handover",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Move tracking off the Bid Manager to a named Operations Lead with signature-date handover and RACI/deputy.",
    },
    {
        "field": "prime_erp_integration",
        "metric_id": "OPS-ERP",
        "category": "ERP & PA23 s.71 Auditability (/14)",
        "title": "Core ERP integration schema & test plan",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Document exact data fields feeding the prime's core ERP, validation rules, and UAT/go-live dates.",
    },
    {
        "field": "pa23_annual_kpi_publication",
        "metric_id": "PA23-S71",
        "category": "ERP & PA23 s.71 Auditability (/14)",
        "title": "PA23 s.71 annual KPI assurance pack",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Remove unverified headline £ claims and specify PA23 s.71 annual KPI format, evidence pack, and audit assurance.",
    },
    {
        "field": "low_burden_sme_intake",
        "metric_id": "SME-INTAKE",
        "category": "SME Inclusion & Feasibility (/12)",
        "title": "Low-burden standardised SME intake",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "List the exact minimal input fields, expected completion time, and 1-page SME onboarding guide.",
    },
    {
        "field": "pilot_or_phased_rollout",
        "metric_id": "SME-PILOT",
        "category": "SME Inclusion & Feasibility (/12)",
        "title": "Pilot scope & scale-up exit gates",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Define pilot duration/event count plus objective pass/fail exit criteria before scaling across all SMEs.",
    },
    {
        "field": "avoids_duplicate_portals",
        "metric_id": "SME-ACCESS",
        "category": "SME Inclusion & Feasibility (/12)",
        "title": "No duplicate portals or SME ERP mandates",
        "stated_pts": 2,
        "max_pts": 4,
        "action": "Explicitly rule out duplicate supplier portals and provide low-tech access without assuming SME API readiness.",
    },
    {
        "field": "scope_and_budget_baseline",
        "metric_id": "RISK-BUDGET",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Contract scope & dedicated delivery budget",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Pair contract value, duration, and SME count with an explicit delivery budget and resource costing.",
    },
    {
        "field": "prime_led_accountability",
        "metric_id": "RISK-CONTINGENCY",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Prime ownership & supplier-gap contingency",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Replace passive SME 'encouragement' with direct prime obligations and a backup plan if a supplier drops out.",
    },
    {
        "field": "validated_digital_capture",
        "metric_id": "RISK-DATA",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Validated digital capture & audit logs",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Replace emailed Excel trackers with validated digital inputs featuring anomaly checks and timestamped audit logs.",
    },
    {
        "field": "fair_non_punitive_remedies",
        "metric_id": "COM-REMEDY",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Fair, non-punitive contractual remedies",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Remove punitive payment retentions and replace them with proportional, agreed KPI remedy clauses.",
    },
    {
        "field": "remediation_window",
        "metric_id": "COM-CURE",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Collaborative cure window & escalation",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Define a 30-day data-remediation window plus clear escalation and root-cause support steps.",
    },
    {
        "field": "joint_governance_forums",
        "metric_id": "COM-FORUM",
        "category": "Delivery Risk & Commercial Balance (/18)",
        "title": "Joint supplier review forums & feedback",
        "stated_pts": 1,
        "max_pts": 3,
        "action": "Set recurring joint review workshops with a published agenda, action log, and supplier feedback loop.",
    },
    {
        "field": "gdpr_special_category_safeguards",
        "metric_id": "ADV-GDPR",
        "category": "Adversarial Loophole Checks (/15)",
        "title": "UK GDPR & special-category data safeguards",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Document lawful basis, DPIA, data-sharing agreements, and anonymisation/retention rules before storing disability or care-leaver codes in ERP.",
    },
    {
        "field": "tier2_fair_pay_flowdown",
        "metric_id": "ADV-TIER2-PAY",
        "category": "Adversarial Loophole Checks (/15)",
        "title": "Tier-2 fair pay & working-condition flow-down",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Extend Real Living Wage and fair-condition obligations beyond directly employed staff to Tier-2 subcontractors with light-touch verification.",
    },
    {
        "field": "budget_and_audit_fee_realism",
        "metric_id": "ADV-COSTING",
        "category": "Adversarial Loophole Checks (/15)",
        "title": "FTE on-cost & independent audit fee realism",
        "stated_pts": 2,
        "max_pts": 5,
        "action": "Break down realistic multi-year FTE salary + UK employer on-costs and itemise external assurance/audit fees separately.",
    },
]


def _call_with_timeout(fn, timeout_s):
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = pool.submit(fn)
    try:
        return future.result(timeout=timeout_s)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _clean_json_text(raw_text):
    cleaned = raw_text.strip()
    fence = chr(96) * 3
    if cleaned.startswith(fence):
        parts = cleaned.split("\n", 1)
        cleaned = parts[1] if len(parts) > 1 else ""
    if cleaned.endswith(fence):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def _ask_ai(client, sop, prompt_text, trace_log, step_label, notify=None):
    last_err = "Unknown error"
    for model_name in FAST_MODELS:
        start = time.time()
        if notify:
            notify("   -> Trying " + model_name + "...")
        try:
            res = _call_with_timeout(
                lambda m=model_name: client.interactions.create(
                    model=m,
                    system_instruction=sop,
                    input=prompt_text,
                    generation_config={"temperature": 0.0, "max_output_tokens": 850},
                ),
                timeout_s=25,
            )
            elapsed = round(time.time() - start, 1)
            trace_log.append(step_label + ": " + model_name + " (" + str(elapsed) + "s)")
            return res.output_text
        except Exception as err:
            err_name = type(err).__name__
            err_msg = str(err).replace("\n", " ")[:120]
            last_err = err_name + (": " + err_msg if err_msg else "")
            skip_note = "Skipped " + model_name + " (" + last_err + ")"
            trace_log.append(step_label + " - " + skip_note)
            if notify:
                notify("   -> " + skip_note)
            time.sleep(0.5)
    raise RuntimeError("All backup models failed at " + step_label + ". Last error: " + last_err)


def _ask_ai_structured(client, sop, prompt_text, schema_class, trace_log, step_label, notify=None):
    last_err = "Unknown error"
    for model_name in FAST_MODELS:
        start = time.time()
        if notify:
            notify("   -> Scoring with " + model_name + "...")
        try:
            res = _call_with_timeout(
                lambda m=model_name: client.interactions.create(
                    model=m,
                    system_instruction=sop,
                    input=prompt_text,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": schema_class.model_json_schema(),
                    },
                    generation_config={"temperature": 0.0, "max_output_tokens": 1400},
                ),
                timeout_s=35,
            )
            cleaned = _clean_json_text(res.output_text)
            parsed = schema_class.model_validate_json(cleaned)
            elapsed = round(time.time() - start, 1)
            trace_log.append(step_label + ": " + model_name + " (" + str(elapsed) + "s)")
            return parsed
        except Exception as err:
            err_name = type(err).__name__
            err_msg = str(err).replace("\n", " ")[:120]
            last_err = err_name + (": " + err_msg if err_msg else "")
            skip_note = "Skipped " + model_name + " (" + last_err + ")"
            trace_log.append(step_label + " - " + skip_note)
            if notify:
                notify("   -> " + skip_note)
            time.sleep(0.5)
    raise RuntimeError("All backup models failed at " + step_label + ". Last error: " + last_err)


def _score_rubric(rubric_result, has_evidence_pack=False):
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

    # Pure Python Documentary Verification Gate: holds back 15 pts when no verified annex pack is attached.
    doc_cat = "Documentary Verification Gate (/15)"
    doc_status = "VERIFIED" if has_evidence_pack else "ABSENT"
    doc_earned = 15 if has_evidence_pack else 0
    doc_gain = 15 - doc_earned
    scores[doc_cat] = doc_earned

    doc_row = {
        "field": "documentary_evidence_pack",
        "metric_id": "DOC-ANNEX",
        "category": doc_cat,
        "title": "Pending Documentary Verification (signed MOUs, certs, RACI, DPIA, quotes)",
        "status": doc_status,
        "earned": doc_earned,
        "max_pts": 15,
        "gain": doc_gain,
        "action": "Attach verified annexes (signed MOUs, Living Wage cert ID, signed RACI, DPIA, audit engagement quote) — prose-only bids are capped at 85/100.",
    }
    checklist_rows.append(doc_row)
    if doc_gain > 0:
        action_plan.append(doc_row)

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


def run_full_audit(api_key, bid_text, supply_complexity, tech_maturity, progress=None, has_evidence_pack=False):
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
        "1. (top 3 numbered gaps — include missing documentary evidence or Tier-2 pay exclusions if present)\n"
        "#### Readiness Verdict\n"
        "(1 crisp sentence)"
    )
    summary_report = _ask_ai(client, agent_1_sop, bid_text, trace_log, "Agent 1 (Compliance Summary)", notify)

    notify("Step 3/5: Evaluating operational alignment, blind spots & contract terms...")
    agent_2_sop = (
        "You are a senior Operations, ERP & Supply Chain Governance Advisor.\n"
        "Do NOT repeat the PPN 026 compliance list. Apply ONLY these rules:\n" + RULEBOOK_OPERATIONS + "\n"
        "Respect the Recommended Rollout Strategy provided.\n"
        "Write in plain executive English. NEVER print jargon or codes such as 'STS', 'JPSM', 'SROP', 'Ch. 4', 'Ch. 10', or 'P1-P9'.\n"
        "Keep under 260 words. Use EXACTLY these five Markdown headings:\n"
        "#### People, Process & Tech Alignment\n"
        "(1-2 crisp sentences diagnosing where roles, tools, budget, and supplier reality clash)\n"
        "#### Key Challenges & Knock-On Risks\n"
        "(1-2 crisp sentences tracing cause -> effect, including any UK GDPR, Tier-2 pay, or costing blind spots)\n"
        "#### Process & ERP Redesign\n"
        "(1-2 crisp sentences: fix internal ownership first, then practical ERP & privacy integration)\n"
        "#### Contractual Safeguards\n"
        "(1 crisp sentence: fair verification clause without punitive retentions, plus subcontractor flow-down)\n"
        "#### Supplier Collaboration\n"
        "(1 crisp sentence: practical SME support aligned to the rollout strategy)"
    )
    agent_2_prompt = (
        "RECOMMENDED ROLLOUT STRATEGY: " + fixed_strategy + "\n\n"
        "ORIGINAL BID:\n" + bid_text + "\n\n"
        "COMPLIANCE SUMMARY:\n" + summary_report
    )
    thematic_report = _ask_ai(client, agent_2_sop, agent_2_prompt, trace_log, "Agent 2 (Thematic Draft 1)", notify)

    notify("Step 4/5: Running automated Quality Gate checks...")
    agent_3_sop = (
        "You are a strict Quality Gate Critic. Inspect the Thematic Delivery Review against 4 rules:\n"
        "1. INTERNAL ROLE FIRST: Did it fix internal ownership BEFORE adding software?\n"
        "2. REALISTIC FOR SMEs: Did it layer tech onto the PRIME's ERP (NOT assume small SMEs have API-ready ERPs)?\n"
        "3. FACT-STRICT: Did it stick to facts in the bid (flagging genuine omissions is allowed; inventing claims the bid made is not)?\n"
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
            notify,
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
                notify,
            )

    notify("Step 5/5: Running 3-tier rubric, adversarial loophole checks & 85-pt prose cap...")
    scorer_sop = (
        "You are a sceptical, literal UK Public Procurement Evaluator hunting for compliance loopholes.\n"
        "Classify every field strictly as ABSENT, STATED, or VERIFIED based ONLY on explicit text in ORIGINAL BID:\n"
        "- ABSENT: Missing, vague, generic, or contradicted by a flaw (e.g. emailed Excel, payment retentions, Bid Manager owner, no UK GDPR controls for special-category cohort data, fair pay limited to directly employed staff only, thin FTE budget or unbudgeted audit fees).\n"
        "- STATED: Promised with partial specifics or buzzwords ('via API', 'named authorities', 'clear progression') WITHOUT complete concrete delivery detail.\n"
        "- VERIFIED: Reserved strictly for complete, concrete, internally consistent design detail.\n"
        "Be especially unforgiving on the 3 ADVERSARIAL fields (GDPR, Tier-2 pay flow-down, budget & audit fee realism)."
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
        "Scorer (Adversarial + 85-pt Cap)",
        notify,
    )

    scores, checklist_rows, action_plan = _score_rubric(rubric_result, has_evidence_pack=has_evidence_pack)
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
