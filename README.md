# PPN 026 & Digital Procurement Readiness Suite

A lifecycle control suite for **UK PPN 026** (effective January 2027) and **Procurement Act 2023 Section 71** social value readiness — combining a self-correcting multi-agent **Pre-Bid Readiness Auditor**, a 5-part **Supporting Annex Pre-Screener (`DOC-ANNEX`)**, and a deterministic **Post-Award Delivery Tracker (Earned Value Management)**.

**[Live Demo](https://your-app.streamlit.app)** · *Demo environment uses fictional sample tenders and documents; do not upload confidential bids, real signatures, or live DPIAs.*

---

## Why This Exists

UK public tenders above £5m carry annual Social Value KPI reporting obligations under **Procurement Act 2023 Section 71**, and **PPN 026** shifts evaluation toward concrete delivery plans rather than raw pledges. Most procurement tools stop at either pre-bid prose checks or post-hoc spreadsheets — missing operational failure modes (Bid Managers owning post-award tracking, emailed Excel trackers, punitive SME payment retentions, UK GDPR blind spots) and failing to link bid commitments to live delivery variance.

This suite connects both halves of the contract lifecycle through shared `metric_id` keys (`SV-1A-JOBS`, `SV-2AB-SKILLS`, `OPS-ERP`, `PA23-S71`).

---

## System Architecture

```mermaid
flowchart TD
    subgraph PRE["Pre-Bid Readiness Auditor"]
        A["Bid Text / Optional PDF<br/>+ Supply Complexity & Tech Maturity"] --> B["Deterministic Strategy Router<br/>(Pure Python 2x2 Matrix · 0.0s)"]
        B --> C["Agent 1: Compliance Summary<br/>UK PPN 026 & PA23 s.71"]
        C --> D["Agent 2: Thematic Delivery Review<br/>Ops, ERP, Risks & Contract Balance"]
        D --> E{"Agent 3: Quality Gate<br/>4 Strict Rules"}
        E -- "REWORK (max 1 loop)" --> D
        E -- "PASS" --> F["Isolated Evidence Scorer<br/>21 Fields · ABSENT / STATED / VERIFIED<br/>temp = 0.0 · Pydantic JSON Schema"]
        A -. "Original Bid Direct<br/>(no upstream prose drift)" .-> F

        X["Optional Annex PDFs<br/>(max 5 files, synthetic/redacted)"] --> Y["Annex Pre-Screener (annex_verifier.py)<br/>Multimodal PDF + pypdf Fallback<br/>5 Checks x 3 pts = 15 pts"]
        A -. "Cross-Consistency Check" .-> Y

        F --> G["Deterministic Python Scoring Engine<br/>85-pt Prose Cap + 15-pt DOC-ANNEX Gate"]
        Y --> G
        G --> H["Interactive Streamlit UI<br/>Plotly Speedometer · Uplift Simulator · .md Export"]
    end

    subgraph POST["Post-Award Delivery Tracker (EVM)"]
        I["Ringfenced Delivery Budget (BAC)<br/>+ Editable Quarterly Actuals & Spend (AC)"] --> J["Deterministic EVM Engine (tracker.py)<br/>100%-Capped KPI Earned Value<br/>PV · EV · AC · SV · CV · SPI · CPI · EAC · TCPI"]
        J --> K["Plotly S-Curve & Forecast<br/>+ PA23 s.71 Remediation Alert<br/>+ CSV Variance Pack Export"]
    end

    G -. "Shared metric_id Keys<br/>(SV-1A-JOBS, PA23-S71, OPS-ERP...)" .-> I

    classDef dark fill:#0f172a,stroke:#334155,color:#f8fafc,stroke-width:1px;
    classDef slate fill:#1e293b,stroke:#475569,color:#f8fafc,stroke-width:1px;
    classDef accent fill:#1d4ed8,stroke:#1e3a8a,color:#ffffff,stroke-width:1.5px;
    classDef light fill:#f1f5f9,stroke:#334155,color:#0f172a,stroke-width:1px;

    class A,X,H,I,K light;
    class B,G,J accent;
    class C,D,F,Y slate;
    class E dark;
```

---

## Engineering & Calibration Lessons

Three reliability issues surfaced during testing and shaped the architecture:

1. **Free-form numeric scoring drifted across runs (`87 → 74`, `20 → 16`):** Scoring directly against upstream prose caused variance whenever wording shifted. Isolating the scorer onto the **raw bid at `temperature = 0.0`** with a **Pydantic JSON schema** eliminated upstream drift.
2. **Binary `True/False` checklists behaved like keyword searches (`100 / 100`):** Echoing checklist phrases earned full marks with no evidence. Switching to a **3-tier Evidence-Depth rubric** (`ABSENT` / `STATED` / `VERIFIED`) rewards unverified claims only with partial credit.
3. **Text-only bids should not hit `100 / 100`:** Three **adversarial loophole checks** (UK GDPR cohort data safeguards, Tier-2 subcontractor pay flow-down, FTE on-cost & audit-fee realism) plus the **15-point `DOC-ANNEX` gate** cap prose-only bids at **85 / 100** until supporting annexes are pre-screened — explicitly marked *pending human sign-off* rather than claiming automated legal verification.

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
| **Documentary Verification Gate (`DOC-ANNEX`)** | 15 | 5 annex checks × 3 pts via `annex_verifier.py` (MOUs, fair-pay cert, RACI, DPIA, audit quote). Held at `0 / 15` on prose-only bids (**85 / 100 cap**). |

**Annex Check Scoring (per check):** `ABSENT` (`0 pts`) · `INCOMPLETE / MISMATCH` (`1 pt`) · `CONSISTENT — PENDING HUMAN SIGN-OFF` (`3 pts`).

**Typical Sample Spread:** Weak Bid `~5–15 / 100` (`INADEQUATE`) · Short Strong Summary `~35–50 / 100` (`REQUIRES IMPROVEMENT`) · Detailed NHS Pack `~60–72 / 100` prose-only (`APPROACHING TARGET`, before uploading annexes).

---

## Post-Award Delivery Tracker (`tracker.py` — EVM)

Deterministic, zero-AI Earned Value control panel linked to the pre-bid `metric_id` keys:

- **Denominated in real ringfenced delivery budget (`BAC`)** — never unverified headline `£` social-value proxies.
- **100%-capped KPI Earned Value (`EV`)** prevents over-delivering one metric from masking a failing commitment.
- **Interactive `st.data_editor` + Plotly S-curve** updating `PV`, `EV`, `AC`, `SV`, `CV`, `SPI`, `CPI`, `EAC`, `VAC`, and `TCPI` live.
- **3 built-in scenarios** (including an illustrative Q6 NHS slippage & overrun case), **PA23 s.71 30-day remediation alert**, and **CSV variance pack export**.

---

## Technical Design Highlights

| Component | Implementation | Purpose |
| :--- | :--- | :--- |
| **Model Resilience** | 5-model failover chain (`gemini-3.5-flash-lite` → `gemini-4-hydrogen`) | Keeps audits running during free-tier spikes |
| **Timeout Protection** | `ThreadPoolExecutor` hard cutoffs (`25s` text / `35s` JSON / `45s` PDF) | Prevents hung SDK retries from stalling the UI |
| **Multimodal + Fallback** | Inline PDF blocks with automatic `pypdf` text-only fallback | Inspects scanned layouts when supported; never fails silently |
| **Structured Outputs** | Flat Pydantic schemas (`EvidenceDepthRubric`, `AnnexEvaluation`) + JSON sanitiser | Avoids nested `$ref` errors and malformed JSON |
| **Idempotent Merge** | Separate `base_result` + `annex_result` state merged on display | Re-scoring annexes never double-counts points |
| **Operational Guardrails** | 5-audit & 5-annex session caps · 5 MB PDF limit · Streamlit Secrets | Protects API quota; keeps keys out of source control |

---

## Repository Structure

```text
ppn026-readiness-agent/
├── app.py              # Streamlit UI, workspace switcher, Plotly speedometer & simulator
├── engine.py           # Routing, 3-agent Quality Gate, failover & 21-field rubric engine
├── annex_verifier.py   # 5-part DOC-ANNEX PDF pre-screener (multimodal + pypdf fallback)
├── tracker.py          # Deterministic Post-Award EVM tracker, S-curve & CSV export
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

- **Phase 4 — External Grounding:** Full regulatory PDF retrieval with page citations and optional read-only UK Companies House API lookup.
- **Phase 5 — Multi-Quarter EVM History:** Persistent quarter-by-quarter storage so S-curves plot actual historical periods rather than straight-line cumulative paths from Start to the current quarter.

---

*Disclaimer: This repository is a portfolio demonstration and decision-support diagnostic, not legal or formal procurement advice. Automated annex screening checks completeness and consistency only — human review is required for signature authenticity, legal sufficiency, and live accreditation registries.*
