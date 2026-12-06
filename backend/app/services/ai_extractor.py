import json
import uuid
from typing import List, Tuple
from google import genai
from google.genai import types
from app.config import settings
from app.models.schemas import AuditResponse
from app.services.rules_engine import run_audit_rules

SYSTEM_INSTRUCTION = """
You are KagazMitra, a Senior AI Compliance, Tax & Paperwork Specialist built to democratize expert-level review for everyday citizens, students, freelancers, and small businesses.

Core Principles:
1. Precision over guesswork: Only extract facts visible in the documents. Never fabricate numbers, dates, or clauses.
2. Clear Hinglish Communication: Write headlines and summaries in crisp, reassuring Hinglish (natural Roman Hindi mixed with standard English terms) so any Indian user can understand immediately.
3. Actionable Output: Always generate a practical, ready-to-use draft (e.g., legal/bank reply letter, vendor correction email, or step-by-step application fix checklist).
4. Escalation Discipline: If a document is illegible, incomplete, or involves high-stakes litigation/complex tax disputes, set verdict to "ESCALATE_TO_EXPERT" and explain why.
"""

PROMPT_TEMPLATE = """
Requested Mode: {mode}
User Goal / Context: {context_note}

Inspect all attached files and return STRICT JSON matching this exact structure:
{{
  "detected_mode": "documents" | "billing" | "notices",
  "headline": "One punchy Hinglish headline summarizing the audit result",
  "summary": "2-3 sentence clear explanation in Hinglish",
  "specialist_verdict": "READY" | "NEEDS_FIX" | "ESCALATE_TO_EXPERT",
  "confidence_score": 85,
  "extracted_data": {{
    "records": [
      {{"doc_type": "e.g. Aadhaar Card", "holder_name": "", "dob": "YYYY-MM-DD or original", "expiry_date": "YYYY-MM-DD or empty", "id_number_masked": "XXXX-1234"}}
    ],
    "seller_name": "",
    "seller_gstin": "",
    "invoice_number": "",
    "subtotal": null,
    "tax_amount": null,
    "total_amount": null,
    "risk_clauses": [
      {{"severity": "HIGH|MEDIUM|LOW", "category": "Penalty / Lock-in / Deadline / Liability", "topic": "", "quote": "Exact text snippet from document", "clause_ref": "e.g. Clause 4.2", "action": ""}}
    ]
  }},
  "missing_items": ["List any missing documents, stamps, signatures, or details"],
  "action_draft_title": "Title for the generated draft/checklist",
  "action_draft": "Complete, ready-to-copy letter, email, or remediation checklist",
  "escalation_reason": null
}}
"""


async def process_audit(
    mode: str,
    context_note: str,
    files: List[Tuple[str, str, bytes]],
) -> AuditResponse:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured on the server.")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    contents = []

    for _filename, mime_type, raw_bytes in files:
        contents.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))

    contents.append(
        PROMPT_TEMPLATE.format(
            mode=mode,
            context_note=context_note.strip() or "Perform a thorough specialist audit and flag all risks.",
        )
    )

    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            temperature=0.15,
        ),
    )

    raw_json = json.loads(response.text)
    final_mode = mode if mode != "auto" else raw_json.get("detected_mode", "documents")
    if final_mode not in {"documents", "billing", "notices"}:
        final_mode = "documents"

    extracted_data = raw_json.get("extracted_data", {})
    findings = run_audit_rules(final_mode, extracted_data)

    high_count = sum(1 for f in findings if f.severity == "HIGH")
    med_count = sum(1 for f in findings if f.severity == "MEDIUM")
    missing_items = raw_json.get("missing_items", [])

    risk_score = min(100, high_count * 35 + med_count * 15 + len(missing_items) * 10)
    verdict = raw_json.get("specialist_verdict", "READY")
    if high_count > 0 and verdict == "READY":
        verdict = "NEEDS_FIX"

    return AuditResponse(
        audit_id=f"KM-{uuid.uuid4().hex[:6].upper()}",
        detected_mode=final_mode,
        verdict=verdict,
        confidence_score=int(raw_json.get("confidence_score", 88)),
        risk_score=risk_score,
        headline=raw_json.get("headline", "Audit Complete"),
        summary=raw_json.get("summary", ""),
        findings=findings,
        missing_items=missing_items,
        action_draft_title=raw_json.get("action_draft_title", "Recommended Action Plan"),
        action_draft=raw_json.get("action_draft", ""),
        extracted_metadata=extracted_data,
        escalation_reason=raw_json.get("escalation_reason"),
    )
