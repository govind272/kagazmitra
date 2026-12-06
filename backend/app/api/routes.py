from typing import List
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.config import settings
from app.models.schemas import AuditResponse, RuleFinding
from app.services.ai_extractor import process_audit

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok", "service": settings.APP_NAME}


@router.post("/analyze", response_model=AuditResponse)
async def analyze_documents(
    mode: str = Form("auto"),
    context_note: str = Form(""),
    files: List[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    file_payloads = []
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024

    for f in files:
        data = await f.read()
        if len(data) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File '{f.filename}' exceeds {settings.MAX_FILE_SIZE_MB}MB limit.",
            )
        mime = f.content_type or "application/pdf"
        file_payloads.append((f.filename or "document", mime, data))

    try:
        return await process_audit(mode=mode, context_note=context_note, files=file_payloads)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Audit processing failed: {str(exc)}")


@router.get("/samples/{sample_type}", response_model=AuditResponse)
def get_instant_demo_sample(sample_type: str):
    """Pre-built realistic demo scenarios for 1-click live hackathon presentation."""
    if sample_type == "documents":
        return AuditResponse(
            audit_id="KM-DEMO01",
            detected_mode="documents",
            verdict="NEEDS_FIX",
            confidence_score=96,
            risk_score=70,
            headline="2 Critical Mismatches Mile — Form Reject Ho Sakta Hai!",
            summary="Aapke Aadhaar Card aur 12th Marksheet mein naam ki spelling alag hai, aur Income Certificate ki validity expire ho chuki hai. Submit karne se pehle inhe fix karna zaroori hai.",
            findings=[
                RuleFinding(
                    id="F-101",
                    severity="HIGH",
                    category="Identity Consistency",
                    title="Applicant Name Spelling Mismatch",
                    proof="Aadhaar Card: 'GOVIND KUMAR' vs 12th Marksheet: 'GHOVIND KUMAR' (Similarity: 92%)",
                    recommendation="Portal par Aadhaar e-KYC fail ho jayega. Ya toh Aadhaar update karayein ya Gazetted Officer / Notary Name Affidavit attach karein.",
                    rule_reference="Scholarship & Govt Portal KYC Rule §2.1",
                ),
                RuleFinding(
                    id="F-102",
                    severity="HIGH",
                    category="Document Validity",
                    title="Expired Income Certificate",
                    proof="Certificate issued on 12 Apr 2023 (3-year validity ended on 11 Apr 2026).",
                    recommendation="Tehsil / e-District portal se fresh Income Certificate apply karein.",
                    rule_reference="State Revenue Validity Guidelines",
                ),
            ],
            missing_items=["Self-attested Bank Passbook front page", "Latest Fee Receipt"],
            action_draft_title="Notary Affidavit & Application Checklist",
            action_draft="AFFIDAVIT FOR NAME VARIATION\n\nI, Govind Kumar, S/o [Father's Name], R/o [Address], do hereby solemnly affirm that 'Govind Kumar' (as per Aadhaar No. XXXX-XXXX-4821) and 'Ghovind Kumar' (as per Class XII Marksheet Roll No. 2307350) are one and the same person...",
            extracted_metadata={"documents_checked": 3},
        )

    if sample_type == "billing":
        return AuditResponse(
            audit_id="KM-DEMO02",
            detected_mode="billing",
            verdict="NEEDS_FIX",
            confidence_score=98,
            risk_score=65,
            headline="GST Calculation Error — ₹1,440 ka ITC Block Ho Sakta Hai",
            summary="Vendor ke invoice mein GSTIN valid hai, lekin taxable value par 18% GST calculation galat joda gaya hai. Is bill par Input Tax Credit claim karne se GSTR-2B mismatch aayega.",
            findings=[
                RuleFinding(
                    id="B-201",
                    severity="PASS",
                    category="GST Compliance",
                    title="Seller GSTIN Verified",
                    proof="GSTIN: 09AABCU9603R1ZM — Valid 15-character Uttar Pradesh GSTIN.",
                    recommendation="Active taxpayer structure verified.",
                    rule_reference="CGST Act Section 16(2)",
                ),
                RuleFinding(
                    id="B-202",
                    severity="HIGH",
                    category="Tax Arithmetic",
                    title="Invoice Total Arithmetic Mismatch",
                    proof="Subtotal (₹20,000) + 18% GST (₹3,600) = ₹23,600, but Invoice Total states ₹25,040 (Diff: ₹1,440).",
                    recommendation="Vendor ko revised invoice bhejne ke liye email karein.",
                    rule_reference="GST Invoicing Rule 46",
                ),
            ],
            missing_items=["HSN/SAC 6-digit code missing for Line Item #2"],
            action_draft_title="Vendor Invoice Correction Email",
            action_draft="Subject: Request for Revised Tax Invoice — Discrepancy in Invoice #INV-2026-884\n\nDear Accounts Team,\n\nDuring our compliance audit of Invoice #INV-2026-884, we noticed an arithmetic discrepancy: Subtotal ₹20,000 + 18% GST (₹3,600) totals ₹23,600, whereas the billed amount is ₹25,040. Additionally, please include the 6-digit HSN code so we can reconcile ITC smoothly.\n\nRegards,\nAccounts",
            extracted_metadata={"invoice_number": "INV-2026-884"},
        )

    return AuditResponse(
        audit_id="KM-DEMO03",
        detected_mode="notices",
        verdict="ESCALATE_TO_EXPERT",
        confidence_score=94,
        risk_score=80,
        headline="3 High-Risk Clauses Detected — Sign Karne Se Pehle Padhein!",
        summary="Is Rental & Security Deposit Agreement mein 11-month lock-in penalty aur unilateral eviction clause chhupa hai jo tenant ke liye nuksandeh hai.",
        findings=[
            RuleFinding(
                id="N-301",
                severity="HIGH",
                category="Hidden Penalty",
                title="Full Lock-in Rent Forfeiture Clause",
                proof="Clause 9(b): 'Tenant vacating before 11 months forfeits 100% security deposit PLUS remaining months rent.'",
                recommendation="Standard agreements mein sirf 1-month notice period hota hai; is penalty clause ko hatwayein.",
                rule_reference="Model Tenancy Act Fairness Principle",
            ),
            RuleFinding(
                id="N-302",
                severity="MEDIUM",
                category="Maintenance Liability",
                title="Structural Repairs Shifted to Tenant",
                proof="Clause 14: 'All plumbing, seepage, and electrical structural costs shall be borne by Tenant.'",
                recommendation="Major/structural repairs landlord ki responsibility honi chahiye.",
                rule_reference="Standard Lease Terms",
            ),
        ],
        missing_items=["Inventory checklist of existing furniture/appliances"],
        action_draft_title="Clause Amendment Request to Landlord",
        action_draft="Hi [Landlord Name],\n\nI reviewed the draft agreement and am excited to move forward. Before signing, could we update two standard points?\n1. Clause 9(b): Replace full lock-in forfeiture with a mutual 1-month written notice period.\n2. Clause 14: Limit tenant maintenance to minor day-to-day wear and tear, keeping structural/seepage repairs with the owner.\n\nPlease share the updated draft so we can finalize today.",
        extracted_metadata={"clauses_scanned": 18},
        escalation_reason="Contains unilateral financial forfeiture clause; verify final redlined copy before execution.",
    )
