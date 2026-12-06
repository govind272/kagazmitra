import re
import uuid
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, List
from app.models.schemas import RuleFinding

INDIAN_STATE_CODES = {
    "01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "26", "27", "29", "30", "31", "32",
    "33", "34", "35", "36", "37", "38", "97",
}


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    clean_a = re.sub(r"\s+", " ", a.strip().lower())
    clean_b = re.sub(r"\s+", " ", b.strip().lower())
    return SequenceMatcher(None, clean_a, clean_b).ratio()


def _validate_gstin(gstin: str) -> tuple[bool, str]:
    clean = gstin.strip().upper()
    pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
    if not re.match(pattern, clean):
        return False, "Format does not match 15-character GSTIN specification."
    if clean[:2] not in INDIAN_STATE_CODES:
        return False, f"Invalid Indian GST State Code '{clean[:2]}'."
    return True, "Valid GSTIN structure & state code."


def run_audit_rules(mode: str, extracted: Dict[str, Any]) -> List[RuleFinding]:
    findings: List[RuleFinding] = []

    if mode == "documents":
        records = extracted.get("records", [])
        names = [
            (r.get("doc_type", f"Doc {i+1}"), r.get("holder_name"))
            for i, r in enumerate(records)
            if r.get("holder_name")
        ]

        if len(names) >= 2:
            base_doc, base_name = names[0]
            mismatch_found = False
            for doc_label, candidate_name in names[1:]:
                score = _similarity(base_name, candidate_name)
                if score < 0.95:
                    mismatch_found = True
                    findings.append(
                        RuleFinding(
                            id=str(uuid.uuid4())[:8],
                            severity="HIGH",
                            category="Identity Consistency",
                            title="Applicant Name Spelling Mismatch",
                            proof=f"{base_doc}: '{base_name}' vs {doc_label}: '{candidate_name}' (Similarity: {int(score*100)}%)",
                            recommendation="Ensure identical spelling across Aadhaar, Marksheets, and Certificates or attach a notarized name affidavit.",
                            rule_reference="KYC & Form Verification Standard §1.2",
                        )
                    )
            if not mismatch_found:
                findings.append(
                    RuleFinding(
                        id=str(uuid.uuid4())[:8],
                        severity="PASS",
                        category="Identity Consistency",
                        title="Applicant Name Verified Across Documents",
                        proof=f"Matched '{base_name}' across {len(names)} uploaded documents.",
                        recommendation="No action required.",
                    )
                )

        dobs = [r.get("dob") for r in records if r.get("dob")]
        if len(set(dobs)) > 1:
            findings.append(
                RuleFinding(
                    id=str(uuid.uuid4())[:8],
                    severity="HIGH",
                    category="DOB Verification",
                    title="Date of Birth Discrepancy Detected",
                    proof=f"Conflicting DOB entries found: {', '.join(sorted(set(dobs)))}",
                    recommendation="Correct DOB in Aadhaar/supporting ID before final form submission.",
                    rule_reference="Mandatory Identity Proof Alignment",
                )
            )

        today = datetime.now().date()
        for r in records:
            exp_str = r.get("expiry_date")
            if exp_str:
                for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
                    try:
                        exp_date = datetime.strptime(exp_str.strip(), fmt).date()
                        if exp_date < today:
                            findings.append(
                                RuleFinding(
                                    id=str(uuid.uuid4())[:8],
                                    severity="HIGH",
                                    category="Document Validity",
                                    title=f"Expired Certificate: {r.get('doc_type', 'Document')}",
                                    proof=f"Validity ended on {exp_date.strftime('%d %b %Y')}.",
                                    recommendation="Apply for renewal immediately; expired certificates cause automatic rejection.",
                                    rule_reference="Document Validity Window Policy",
                                )
                            )
                        break
                    except ValueError:
                        continue

    elif mode == "billing":
        gstin = extracted.get("seller_gstin", "")
        if gstin:
            valid, msg = _validate_gstin(gstin)
            findings.append(
                RuleFinding(
                    id=str(uuid.uuid4())[:8],
                    severity="PASS" if valid else "HIGH",
                    category="GST Compliance",
                    title="Seller GSTIN Verification" if valid else "Invalid Seller GSTIN",
                    proof=f"GSTIN: {gstin} — {msg}",
                    recommendation="Eligible for ITC verification."
                    if valid
                    else "Do not claim ITC until vendor provides a valid GSTIN.",
                    rule_reference="CGST Act Section 16(2)",
                )
            )

        subtotal = extracted.get("subtotal")
        tax_amount = extracted.get("tax_amount")
        total_amount = extracted.get("total_amount")
        if all(isinstance(x, (int, float)) for x in (subtotal, tax_amount, total_amount)):
            expected = round(subtotal + tax_amount, 2)
            diff = abs(expected - round(total_amount, 2))
            if diff > 1.0:
                findings.append(
                    RuleFinding(
                        id=str(uuid.uuid4())[:8],
                        severity="HIGH",
                        category="Tax Arithmetic",
                        title="Invoice Total Arithmetic Mismatch",
                        proof=f"Subtotal ({subtotal}) + Tax ({tax_amount}) = {expected}, but Invoice Total states {total_amount} (Diff: {diff}).",
                        recommendation="Request a revised tax invoice or credit/debit note from the vendor.",
                        rule_reference="GST Invoicing Rule 46",
                    )
                )
            else:
                findings.append(
                    RuleFinding(
                        id=str(uuid.uuid4())[:8],
                        severity="PASS",
                        category="Tax Arithmetic",
                        title="Tax & Grand Total Calculation Verified",
                        proof=f"Subtotal ({subtotal}) + Tax ({tax_amount}) = {total_amount} matches accurately.",
                        recommendation="Safe to record in books.",
                    )
                )

    elif mode == "notices":
        for clause in extracted.get("risk_clauses", []):
            sev = clause.get("severity", "MEDIUM").upper()
            if sev not in {"HIGH", "MEDIUM", "LOW", "PASS"}:
                sev = "MEDIUM"
            findings.append(
                RuleFinding(
                    id=str(uuid.uuid4())[:8],
                    severity=sev,
                    category=clause.get("category", "Contract / Legal Clause"),
                    title=clause.get("topic", "Clause Flagged for Review"),
                    proof=clause.get("quote", "Clause identified in uploaded text."),
                    recommendation=clause.get("action", "Negotiate or seek clarification before signing."),
                    rule_reference=clause.get("clause_ref", "Document Clause Analysis"),
                )
            )

    return findings
