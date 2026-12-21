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


class EvidenceChecklist(BaseModel):
    # 1. PPN 026 Delivery Plan (4 checks x 5 pts = 20)
    quantifies_jobs_and_training: bool = Field(
        description="True if the bid gives specific numbers for jobs AND training/apprenticeships."
    )
    commits_fair_pay_and_conditions: bool = Field(
        description="True if the bid explicitly commits to pay above statutory minimum wage (e.g. Real Living Wage) and fair/flexible working conditions."
    )
    specifies_accredited_standards: bool = Field(
        description="True if the bid names accredited qualifications, apprenticeship levels (e.g. Level 3), or certified training standards."
    )
    defines_permanent_and_progression: bool = Field(
        description="True if the bid specifies employment quality (e.g. permanent roles) AND structured in-work progression pathways."
    )

    # 2. Priority Cohorts & Social Impact (3 checks x 5 pts = 15)
    names_specific_priority_cohorts: bool = Field(
        description="True ONLY if the bid explicitly names specific priority cohorts (e.g. 16-24 NEETs, care leavers, people with disabilities). False if it only says generic 'disadvantaged groups'."
    )
    names_external_delivery_partners: bool = Field(
        description="True if the bid names concrete recruitment/delivery partners (e.g. local authorities, charities) or quantified cohort placement share targets."
    )
    defines_recurring_tracking_cadence: bool = Field(
        description="True if the bid specifies a recurring monitoring frequency (e.g. monthly or quarterly) and a named role."
    )

    # 3. ERP & PA23 s.71 Auditability (4 checks x 5 pts = 20)
    assigns_operational_post_award_owner: bool = Field(
        description="True ONLY if post-award delivery/tracking is assigned to an operational or delivery role (False if owned by a pre-award Bid Manager)."
    )
    integrates_with_prime_erp: bool = Field(
        description="True if social value data feeds into the prime contractor's core ERP or structured digital system."
    )
    supports_pa23_annual_kpi_reporting: bool = Field(
        description="True if reporting is explicitly structured for auditable annual KPI publication under Procurement Act 2023 Section 71."
    )
    claims_unverified_proxy_pounds: bool = Field(
        description="RED FLAG: True ONLY if the bid claims an unverified headline £ social value proxy figure (e.g. '£1.2m in Social Value') without a cost-benefit methodology."
    )

    # 4. SME Inclusion & Feasibility (3 checks x 5 pts = 15)
    uses_low_burden_sme_intake: bool = Field(
        description="True if the bid provides a minimal, standardised intake mechanism designed for SMEs (e.g. simple intake form)."
    )
    uses_pilot_or_phased_rollout: bool = Field(
        description="True if the bid uses a structured pilot or phased onboarding approach for subcontractors."
    )
    explicitly_avoids_duplicate_portals: bool = Field(
        description="True if the bid explicitly avoids forcing subcontractors onto duplicate standalone portals or assuming SMEs have API-ready ERPs."
    )

    # 5. Delivery Risk Resilience (3 checks x 5 pts = 15)
    defines_contract_and_supply_scope: bool = Field(
        description="True if the bid clearly states contract value, duration, and subcontractor/supply-chain footprint."
    )
    relies_on_passive_sme_encouragement: bool = Field(
        description="RED FLAG: True ONLY if the bid passively 'encourages' subcontractors to hire/deliver without concrete prime-led delivery mechanisms."
    )
    uses_manual_emailed_spreadsheets: bool = Field(
        description="RED FLAG: True ONLY if subcontractor tracking relies on manually emailed Excel spreadsheets."
    )

    # 6. Commercial & Contract Balance (3 checks x 5 pts = 15)
    uses_punitive_payment_retentions: bool = Field(
        description="RED FLAG: True ONLY if the bid imposes payment retention or financial penalties on subcontractors for late reporting."
    )
    includes_collaborative_remediation_window: bool = Field(
        description="True if the bid includes a fair, structured remediation or cure window for data discrepancies."
    )
    includes_joint_review_workshops: bool = Field(
        description="True if the bid establishes recurring collaborative governance forums (e.g. joint review workshops) with suppliers."
    )

    priority_fix: str = Field(
        description="1 crisp executive sentence stating the single highest-impact fix before submitting (or 'Bid meets core readiness criteria; verify evidence pack prior to submission' if nearly all checks pass)."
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
