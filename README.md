# PPN 026 & Digital Procurement Readiness Auditor

A self-correcting, multi-agent pre-submission diagnostic for **UK PPN 026** (effective January 2027) and **Procurement Act 2023 Section 71** social value readiness. Evaluates bid text against operational delivery realities, ERP auditability, SME supply-chain burden, and compliance blind spots — returning a calibrated 0–100 credit-style scorecard with interactive point-uplift simulation.

**[Live Demo](https://your-app.streamlit.app)** · *Demo environment uses fictional sample tenders; do not upload confidential client bids.*

---

## Why This Exists

UK public tenders above £5m carry annual Social Value KPI reporting obligations under **Procurement Act 2023 Section 71**, and **PPN 026** shifts evaluation toward concrete delivery plans rather than raw pledges. Most bid reviewers stop at narrative quality — missing operational failure modes such as pre-award Bid Managers owning post-award tracking, emailed Excel trackers, punitive SME payment retentions, or unverified headline proxy figures.

This tool pairs deterministic procurement rules with structured LLM evaluation so commercial and operations leads can stress-test a submission *before* it enters evaluation.

---

## System Architecture

```mermaid
flowchart TD
    A["Bid Text / Optional PDF<br/>+ Supply Complexity & Tech Maturity"] --> B["Deterministic Strategy Router<br/>(Pure Python 2x2 Matrix · 0.0s)"]

    B --> C["Agent 1: Compliance Summary<br/>UK PPN 026 & PA23 s.71"]
    C --> D["Agent 2: Thematic Delivery Review<br/>Ops, ERP, Risks & Contract Balance"]

    D --> E{"Agent 3: Quality Gate<br/>4 Strict Rules"}
    E -- "REWORK (max 1 loop)" --> D
    E -- "PASS" --> F["Isolated Evidence Scorer<br/>21 Fields · ABSENT / STATED / VERIFIED<br/>temp = 0.0 · Pydantic JSON Schema"]

    A -. "Original Bid Direct<br/>(no upstream prose drift)" .-> F

    F --> G["Deterministic Python Scoring Engine<br/>+ 15-pt Documentary Verification Gate<br/>(Prose-Only Cap: 85 / 100)"]
    G --> H["Interactive Streamlit UI<br/>Plotly Speedometer · Uplift Simulator · .md Export"]

    classDef dark fill:#0f172a,stroke:#334155,color:#f8fafc,stroke-width:1px;
    classDef slate fill:#1e293b,stroke:#475569,color:#f8fafc,stroke-width:1px;
    classDef accent fill:#1d4ed8,stroke:#1e3a8a,color:#ffffff,stroke-width:1.5px;
    classDef light fill:#f1f5f9,stroke:#334155,color:#0f172a,stroke-width:1px;

    class A,H light;
    class B,G accent;
    class C,D,F slate;
    class E dark;
```

---

## Engineering & Calibration Lessons

Three real-world reliability issues surfaced during testing and shaped the final architecture:

1. **Free-form numeric scoring drifted across runs (`87 → 74`, `20 → 16`):** Asking an LLM to assign wide `0–20` integers directly from upstream prose caused variance whenever wording shifted. Moving to `temperature = 0.0`, evaluating the **original bid directly**, and enforcing a **Pydantic JSON schema** eliminated upstream drift.
2. **Binary `True/False` checklists behaved like keyword searches (`100 / 100`):** A well-written summary echoing checklist terms hit full marks with no actual proof. Replacing binary checks with a **3-tier Evidence-Depth rubric** (`ABSENT` / `STATED` / `VERIFIED`) rewards narrative claims only with partial credit.
3. **Text-only bids should not score `100 / 100`:** Three **adversarial loophole checks** (UK GDPR special-category data controls, Tier-2 subcontractor pay flow-down, and FTE/audit-fee realism) plus a pure-Python **15-point Documentary Verification Gate (`DOC-ANNEX`)** cap prose-only submissions at **85 / 100** until supporting annexes are verified.

---

## Scoring Rubric (100 Points Total)

| Category | Max Pts | Evaluation Basis |
| :--- | :---: | :--- |
| **PPN 026 Delivery Plan** | 14 | 3-tier evidence rubric (job retention, fair pay, accredited skills & progression) |
| **Priority Cohorts & Social Impact** | 12 | 3-tier evidence rubric (named cohorts, MOUs, additionality baselines) |
| **ERP & PA23 s.71 Auditability** | 14 | 3-tier evidence rubric (post-award owner, ERP schema/UAT, KPI assurance) |
| **SME Inclusion & Feasibility** | 12 | 3-tier evidence rubric (low-burden intake, pilot exit gates, no duplicate portals) |
| **Delivery Risk & Commercial Balance** | 18 | 6 checks covering scope/budget, prime accountability, validated capture & fair remedies |
| **Adversarial Loophole Checks** | 15 | UK GDPR / special-category data, Tier-2 pay flow-down, FTE on-cost & audit-fee realism |
| **Documentary Verification Gate (`DOC-ANNEX`)** | 15 | Pure Python gate — held at `0 / 15` on prose-only bids (**85 / 100 cap**) |

**Typical Sample Spread** *(update with your own live rerun numbers if desired)*: Weak Bid `~5–15 / 100` (`INADEQUATE`) · Short Strong Summary `~35–50 / 100` (`REQUIRES IMPROVEMENT`) · Detailed NHS Pack `~60–72 / 100` (`APPROACHING TARGET`).

---

## Technical Design Highlights

| Component | Implementation | Purpose |
| :--- | :--- | :--- |
| **Model Resilience** | 5-model ordered failover chain (`gemini-3.5-flash-lite` → `gemini-4-hydrogen`) | Keeps audits running during free-tier congestion |
| **Timeout Protection** | `ThreadPoolExecutor` hard cutoffs (`25s` text / `35s` JSON) | Prevents hung SDK retries from stalling the UI |
| **Structured Outputs** | Pydantic `EvidenceDepthRubric` + JSON fence sanitiser | Guarantees schema-valid scoring fields |
| **Deterministic Math** | Pure Python weighting, `DOC-ANNEX` cap & KPI band mapping | Zero arithmetic errors by the LLM |
| **Executive UX** | Plotly gauge + live checkbox simulator + Markdown brief export | Translates gaps into concrete `+pts` actions |
| **Operational Guardrails** | 5-audit session cap + server-side Streamlit Secrets | Protects API quota; keeps credentials out of source control |

---

## Repository Structure

```text
ppn026-readiness-agent/
├── app.py              # Streamlit UI, Plotly speedometer, PDF loader & uplift simulator
├── engine.py           # Routing, 3-agent Quality Gate, failover & 22-item scoring engine
├── requirements.txt    # streamlit, google-genai, pydantic, pypdf, plotly
└── README.md           # Documentation & architecture diagram
```

---

## Run Locally or Deploy on Streamlit Cloud

1. Install dependencies: `pip install -r requirements.txt`
2. Add your Gemini API key to `.streamlit/secrets.toml` locally (or **App Settings → Secrets** on Streamlit Community Cloud):
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
3. Launch locally: `streamlit run app.py`

---

## Roadmap

- **Phase 2 — Post-Award Delivery Tracker:** Planned vs. Actual quarterly tracking tied to stable `metric_id` keys already embedded in `engine.py` (`SV-1A-JOBS`, `SV-2AB-SKILLS`, `PA23-S71`), with RAG variance flags and PA23 Section 71 CSV exports.
- **Phase 3 — Documentary Annex Pack Verifier:** Dedicated upload checker for signed MOUs, Living Wage accreditation, RACI matrices, DPIAs, and assurance quotes to unlock the final 15-point `DOC-ANNEX` gate.
- **Phase 4 — External Grounding:** Full PDF retrieval with exact page citations and optional read-only UK Companies House API lookup.

---

*Disclaimer: This repository is a portfolio demonstration and decision-support diagnostic, not legal or formal procurement advice. All sample tenders use fictional organisations. Do not upload sensitive or commercial-in-confidence documents to the public hosted demo.*
