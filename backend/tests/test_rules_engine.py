from app.services.rules_engine import run_audit_rules


def test_name_mismatch_detected():
    extracted = {
        "records": [
            {"doc_type": "Aadhaar", "holder_name": "Govind Kumar", "dob": "2003-05-10"},
            {"doc_type": "Marksheet", "holder_name": "Ghovind Kumar", "dob": "2003-05-10"},
        ]
    }
    findings = run_audit_rules("documents", extracted)
    assert any(f.severity == "HIGH" and "Mismatch" in f.title for f in findings)


def test_gst_math_mismatch_detected():
    extracted = {
        "seller_gstin": "09AABCU9603R1ZM",
        "subtotal": 10000,
        "tax_amount": 1800,
        "total_amount": 13500,
    }
    findings = run_audit_rules("billing", extracted)
    assert any(f.severity == "HIGH" and "Arithmetic" in f.title for f in findings)
