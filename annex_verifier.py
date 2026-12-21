import base64
import io
import time
from typing import Literal
from google import genai
from pydantic import BaseModel, Field
from pypdf import PdfReader
from engine import FAST_MODELS, _call_with_timeout, _clean_json_text, get_band_label

AnnexStatus = Literal[
    "ABSENT",
    "INCOMPLETE_OR_MISMATCH",
    "CONSISTENT_PENDING_SIGNOFF",
]

SCORE_MAP = {
    "ABSENT": 0,
    "INCOMPLETE_OR_MISMATCH": 1,
    "CONSISTENT_PENDING_SIGNOFF": 3,
}


# Flat schema avoids nested $defs/$ref issues on lightweight structured-JSON models
class AnnexEvaluation(BaseModel):
    mou_status: AnnexStatus = Field(
        description="Signed MOUs/referral agreements: ABSENT if none; INCOMPLETE_OR_MISMATCH if unsigned, outdated, or partner names conflict with bid; CONSISTENT_PENDING_SIGNOFF if partner names, date, referral scope, and signature block match bid."
    )
    mou_file: str = Field(description="Matching filename or 'None'.")
    mou_quote: str = Field(description="Short excerpt (max 25 words) or 'No matching annex'.")
    mou_issues: str = Field(description="Specific gap/mismatch or 'None — pending human sign-off'.")

    pay_status: AnnexStatus = Field(
        description="Fair pay accreditation/cert: ABSENT if none; INCOMPLETE_OR_MISMATCH if expired, wrong employer, missing cert ID, or conflicts with bid; CONSISTENT_PENDING_SIGNOFF if employer, cert ID, and valid dates match bid."
    )
    pay_file: str = Field(description="Matching filename or 'None'.")
    pay_quote: str = Field(description="Short excerpt (max 25 words) or 'No matching annex'.")
    pay_issues: str = Field(description="Specific gap/mismatch or 'None — pending human sign-off'.")

    raci_status: AnnexStatus = Field(
        description="Signed RACI matrix: ABSENT if none; INCOMPLETE_OR_MISMATCH if Bid Manager still owns post-award, deputy missing, or unsigned/undated; CONSISTENT_PENDING_SIGNOFF if ops owner, deputy, and approval/signature date match bid."
    )
    raci_file: str = Field(description="Matching filename or 'None'.")
    raci_quote: str = Field(description="Short excerpt (max 25 words) or 'No matching annex'.")
    raci_issues: str = Field(description="Specific gap/mismatch or 'None — pending human sign-off'.")

    dpia_status: AnnexStatus = Field(
        description="DPIA / data-sharing annex: ABSENT if none; INCOMPLETE_OR_MISMATCH if missing UK GDPR lawful basis, special-category safeguards, retention period, or anonymisation; CONSISTENT_PENDING_SIGNOFF if all four controls are present and consistent."
    )
    dpia_file: str = Field(description="Matching filename or 'None'.")
    dpia_quote: str = Field(description="Short excerpt (max 25 words) or 'No matching annex'.")
    dpia_issues: str = Field(description="Specific gap/mismatch or 'None — pending human sign-off'.")

    audit_status: AnnexStatus = Field(
        description="Independent assurance/audit quote: ABSENT if none; INCOMPLETE_OR_MISMATCH if firm/scope conflicts with bid, omits PA23 s.71 annual KPIs, misses itemised fees, or covers fewer years; CONSISTENT_PENDING_SIGNOFF if consistent."
    )
    audit_file: str = Field(description="Matching filename or 'None'.")
    audit_quote: str = Field(description="Short excerpt (max 25 words) or 'No matching annex'.")
    audit_issues: str = Field(description="Specific gap/mismatch or 'None — pending human sign-off'.")


ANNEX_META = [
    {
        "prefix": "mou",
        "field": "annex_mou",
        "metric_id": "ANNEX-MOU",
        "title": "Signed MOUs / Referral Agreements",
        "action": "Attach signed partner MOUs naming the exact organisations, current dates, referral scope, and signature blocks matching the bid.",
    },
    {
        "prefix": "pay",
        "field": "annex_pay",
        "metric_id": "ANNEX-PAY",
        "title": "Fair Pay Accreditation / Cert Evidence",
        "action": "Attach valid Living Wage / fair-pay certificate showing employer name, certificate ID, and validity period covering award.",
    },
    {
        "prefix": "raci",
        "field": "annex_raci",
        "metric_id": "ANNEX-RACI",
        "title": "Signed RACI Matrix",
        "action": "Attach a signed RACI matrix assigning post-award tracking to an operational owner (not Bid Manager), named deputy, and approval date.",
    },
    {
        "prefix": "dpia",
        "field": "annex_dpia",
        "metric_id": "ANNEX-DPIA",
        "title": "DPIA / Data-Sharing Annex",
        "action": "Attach a UK GDPR DPIA or data-sharing annex covering lawful basis, special-category cohort safeguards, anonymisation, and retention.",
    },
    {
        "prefix": "audit",
        "field": "annex_audit",
        "metric_id": "ANNEX-AUDIT",
        "title": "Independent Audit / Assurance Quote",
        "action": "Attach an assurance engagement quote naming the firm, PA23 s.71 annual KPI scope, contract term covered, and itemised fees.",
    },
]

ANNEX_SOP = (
    "You are a strict UK Public Procurement Documentary Pre-Screening Auditor.\n"
    "Compare the uploaded supporting annex PDFs directly against the BID TEXT.\n"
    "Rules:\n"
    "- Check ONLY what is actually evidenced in the attached annex files (never invent content from the bid text alone).\n"
    "- Award ABSENT if no relevant document is attached for that category.\n"
    "- Award INCOMPLETE_OR_MISMATCH if a file is attached but unsigned, undated, expired, missing a required control, or conflicts with names/dates/fees/duration in the bid text.\n"
    "- Award CONSISTENT_PENDING_SIGNOFF only if the annex appears structurally complete and consistent with the bid text.\n"
    "- Keep quotes short (max 25 words) and verbatim from the attached file."
)


def _pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_simple_pdf(title, lines):
    """Generates a valid single-page PDF 1.4 document in pure Python (zero external packages)."""
    wrapped = []
    for line in lines:
        words = line.split()
        if not words:
            wrapped.append("")
            continue
        current = words[0]
        for word in words[1:]:
            if len(current) + 1 + len(word) <= 82:
                current += " " + word
            else:
                wrapped.append(current)
                current = word
        wrapped.append(current)

    content_parts = [
        "BT",
        "/F1 13 Tf",
        "50 790 Td",
        "(" + _pdf_escape(title) + ") Tj",
        "/F1 10 Tf",
        "0 -26 Td",
        "15 TL",
    ]
    for wline in wrapped:
        content_parts.append("(" + _pdf_escape(wline) + ") Tj T*")
    content_parts.append("ET")
    stream_bytes = ("\n".join(content_parts) + "\n").encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
        (
            b"5 0 obj\n<< /Length "
            + str(len(stream_bytes)).encode("ascii")
            + b" >>\nstream\n"
            + stream_bytes
            + b"endstream\nendobj\n"
        ),
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


def get_demo_annex_pdfs():
    """Returns two synthetic in-memory PDFs matching the NHS Detailed Pack demo."""
    mou_bytes = _build_simple_pdf(
        "MEMORANDUM OF UNDERSTANDING (SYNTHETIC DEMO)",
        [
            "Date: 12 November 2026",
            "Parties: Prime Contractor Ltd, Westshire Borough Council Employment Hub, "
            "Bridgelink Care-Leaver Foundation, and Northfield Technical College.",
            "",
            "Scope: Pre-vetted candidate referrals and workplace mentoring targeting "
            "16-24 NEETs, care leavers, and candidates with disabilities or long-term "
            "health conditions (minimum 7 of 13 placements across the 4-year £11.2m "
            "public hospital facilities maintenance contract).",
            "",
            "Term: 1 April 2027 to 31 March 2031.",
            "",
            "Authorised Signatures:",
            "Signed: /s/ A. Patel, Head of Employment Hub, Westshire Borough Council - 12 Nov 2026",
            "Signed: /s/ S. Okafor, Director, Bridgelink Care-Leaver Foundation - 12 Nov 2026",
            "Signed: /s/ D. Grant, Curriculum Lead, Northfield Technical College - 12 Nov 2026",
        ],
    )

    quote_bytes = _build_simple_pdf(
        "DRAFT ASSURANCE PROPOSAL (SYNTHETIC DEMO)",
        [
            "Prepared by: Northbridge Audit Associates",
            "Prepared for: Prime Contractor Ltd",
            "Date: Undated Draft",
            "",
            "Proposed Scope: General ISO 9001 quality management system review only. "
            "Annual statutory Social Value KPI assurance under Procurement Act 2023 "
            "Section 71 is excluded from this proposal.",
            "",
            "Contract Period Covered: Year 1 only (1 April 2027 to 31 March 2028). "
            "Years 2 to 4 are out of scope.",
            "",
            "Fees: To be confirmed following appointment (no itemised fee schedule attached).",
            "",
            "Document Status: DRAFT - NOT SIGNED OR AUTHORISED",
        ],
    )

    return [
        ("nhs_mou_consistent.pdf", mou_bytes),
        ("audit_quote_mismatched_unsigned.pdf", quote_bytes),
    ]


def _extract_pdf_text(pdf_bytes, max_chars=6000):
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        if not text:
            return "[No selectable text found — likely a scanned image PDF.]"
        return text[:max_chars]
    except Exception as err:
        return "[Could not extract text: " + type(err).__name__ + "]"


def _format_label(status):
    if status == "CONSISTENT_PENDING_SIGNOFF":
        return "CONSISTENT (HUMAN SIGN-OFF)"
    if status == "INCOMPLETE_OR_MISMATCH":
        return "INCOMPLETE / MISMATCH"
    return "ABSENT"


def verify_annex_pack(api_key, bid_text, file_payloads, progress=None):
    """
    Cross-checks up to 5 uploaded PDF annexes against bid_text (5 checks x 3 pts = 15 pts).
    file_payloads: list of (filename, raw_pdf_bytes).
    Tries native multimodal PDF blocks first; falls back automatically to pypdf text extraction.
    """
    client = genai.Client(api_key=api_key, http_options={"timeout": 25000})
    trace_log = []

    def notify(msg):
        if progress:
            progress(msg)

    parsed = None
    inspection_mode = "Multimodal PDF (text + visual layout/signature marks)"

    # 1. Attempt native multimodal PDF inspection
    multimodal_input = [
        {
            "type": "text",
            "text": (
                "BID TEXT (for cross-consistency check):\n"
                + bid_text[:9000]
                + "\n\nATTACHED ANNEX FILES ("
                + str(len(file_payloads))
                + " PDFs follow in order):"
            ),
        }
    ]
    for fname, raw_bytes in file_payloads:
        multimodal_input.append({"type": "text", "text": "\n--- FILE: " + fname + " ---"})
        multimodal_input.append(
            {
                "type": "document",
                "data": base64.b64encode(raw_bytes).decode("ascii"),
                "mime_type": "application/pdf",
            }
        )

    last_err = ""
    for model_name in FAST_MODELS[:3]:
        start = time.time()
        notify("   -> Annex check (multimodal PDF): " + model_name + "...")
        try:
            res = _call_with_timeout(
                lambda m=model_name: client.interactions.create(
                    model=m,
                    system_instruction=ANNEX_SOP,
                    input=multimodal_input,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": AnnexEvaluation.model_json_schema(),
                    },
                    generation_config={"temperature": 0.0, "max_output_tokens": 1400},
                ),
                timeout_s=45,
            )
            cleaned = _clean_json_text(res.output_text)
            parsed = AnnexEvaluation.model_validate_json(cleaned)
            elapsed = round(time.time() - start, 1)
            trace_log.append("Annex Verifier (Multimodal PDF): " + model_name + " (" + str(elapsed) + "s)")
            break
        except Exception as err:
            err_name = type(err).__name__
            err_msg = str(err).replace("\n", " ")[:120]
            last_err = err_name + (": " + err_msg if err_msg else "")
            trace_log.append("Annex Verifier (Multimodal) skipped " + model_name + " (" + last_err + ")")
            lower_msg = err_msg.lower()
            if (
                err_name in ("TypeError", "AttributeError")
                or "invalid" in lower_msg
                or "unsupported" in lower_msg
                or "400" in lower_msg
            ):
                break
            time.sleep(0.4)

    # 2. Automatic fallback to pypdf text extraction if multimodal payload fails
    if parsed is None:
        inspection_mode = "Text-only fallback (scanned/handwritten signature marks could not be inspected)"
        notify("   -> Falling back to pypdf text extraction for annex check...")
        text_blocks = [
            "BID TEXT (for cross-consistency check):\n" + bid_text[:9000],
            "\n\nATTACHED ANNEX FILES (extracted text only — visual marks unavailable):",
        ]
        for fname, raw_bytes in file_payloads:
            text_blocks.append("\n--- FILE: " + fname + " ---\n" + _extract_pdf_text(raw_bytes))
        fallback_prompt = "\n".join(text_blocks)

        for model_name in FAST_MODELS:
            start = time.time()
            notify("   -> Annex check (text fallback): " + model_name + "...")
            try:
                res = _call_with_timeout(
                    lambda m=model_name: client.interactions.create(
                        model=m,
                        system_instruction=ANNEX_SOP,
                        input=fallback_prompt,
                        response_format={
                            "type": "text",
                            "mime_type": "application/json",
                            "schema": AnnexEvaluation.model_json_schema(),
                        },
                        generation_config={"temperature": 0.0, "max_output_tokens": 1400},
                    ),
                    timeout_s=35,
                )
                cleaned = _clean_json_text(res.output_text)
                parsed = AnnexEvaluation.model_validate_json(cleaned)
                elapsed = round(time.time() - start, 1)
                trace_log.append("Annex Verifier (Text Fallback): " + model_name + " (" + str(elapsed) + "s)")
                break
            except Exception as err:
                err_name = type(err).__name__
                err_msg = str(err).replace("\n", " ")[:120]
                last_err = err_name + (": " + err_msg if err_msg else "")
                trace_log.append("Annex Verifier (Text Fallback) skipped " + model_name + " (" + last_err + ")")
                time.sleep(0.4)

    if parsed is None:
        raise RuntimeError("Annex verification failed across all models. Last error: " + last_err)

    annex_rows = []
    annex_total = 0
    for meta in ANNEX_META:
        p = meta["prefix"]
        raw_status = getattr(parsed, p + "_status")
        earned = SCORE_MAP.get(raw_status, 0)
        gain = 3 - earned
        annex_total += earned

        annex_rows.append(
            {
                "field": meta["field"],
                "metric_id": meta["metric_id"],
                "category": "Documentary Verification Gate (/15)",
                "title": meta["title"],
                "status": _format_label(raw_status),
                "raw_status": raw_status,
                "earned": earned,
                "max_pts": 3,
                "gain": gain,
                "matched_file": getattr(parsed, p + "_file"),
                "evidence_quote": getattr(parsed, p + "_quote"),
                "issues": getattr(parsed, p + "_issues"),
                "action": meta["action"],
            }
        )

    return {
        "annex_total": annex_total,
        "annex_rows": annex_rows,
        "annex_mode": inspection_mode,
        "files_checked": [fname for fname, _ in file_payloads],
        "trace_log": trace_log,
    }


def apply_annex_results(base_result, annex_result):
    """Idempotently merges annex_result into the 85-pt prose audit baseline."""
    if not annex_result:
        return base_result

    doc_cat = "Documentary Verification Gate (/15)"
    scores = dict(base_result["scores"])
    scores[doc_cat] = annex_result["annex_total"]

    total = sum(scores.values())
    band = get_band_label(total)

    checklist = [row for row in base_result["checklist"] if row.get("metric_id") != "DOC-ANNEX"]
    for row in annex_result["annex_rows"]:
        checklist.append(row)

    action_plan = [row for row in base_result["action_plan"] if row.get("metric_id") != "DOC-ANNEX"]
    for row in annex_result["annex_rows"]:
        if row["gain"] > 0:
            action_plan.append(row)
    action_plan.sort(key=lambda x: (-x["gain"], -x["max_pts"]))

    merged = dict(base_result)
    merged["scores"] = scores
    merged["total"] = total
    merged["band"] = band
    merged["checklist"] = checklist
    merged["action_plan"] = action_plan
    merged["trace_log"] = list(base_result["trace_log"]) + list(annex_result["trace_log"])
    merged["annex_rows"] = annex_result["annex_rows"]
    merged["annex_mode"] = annex_result["annex_mode"]
    merged["annex_total"] = annex_result["annex_total"]
    merged["files_checked"] = annex_result["files_checked"]
    merged["has_annexes"] = True
    return merged
