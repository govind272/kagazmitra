from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

ExpertMode = Literal["auto", "documents", "billing", "notices"]
VerdictType = Literal["READY", "NEEDS_FIX", "ESCALATE_TO_EXPERT"]
SeverityType = Literal["HIGH", "MEDIUM", "LOW", "PASS"]


class RuleFinding(BaseModel):
    id: str
    severity: SeverityType
    category: str
    title: str
    proof: str
    recommendation: str
    rule_reference: Optional[str] = None


class AuditResponse(BaseModel):
    audit_id: str
    detected_mode: Literal["documents", "billing", "notices"]
    verdict: VerdictType
    confidence_score: int = Field(..., ge=0, le=100)
    risk_score: int = Field(..., ge=0, le=100)
    headline: str
    summary: str
    findings: List[RuleFinding]
    missing_items: List[str]
    action_draft_title: str
    action_draft: str
    extracted_metadata: Dict[str, Any]
    escalation_reason: Optional[str] = None
