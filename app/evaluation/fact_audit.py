import json
from pydantic import BaseModel, Field, ValidationError


class AuditedClaim(BaseModel):
    claim: str = Field(min_length=1)
    verdict: str = Field(pattern="^(supported|unsupported|contradicted|uncertain)$")
    evidence_ids: list[int] = Field(default_factory=list)
    rationale: str = ""


class FactAudit(BaseModel):
    status: str = Field(pattern="^(completed|insufficient_evidence|invalid_audit)$")
    claims: list[AuditedClaim] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def parse_fact_audit(raw: str, evidence_count: int) -> FactAudit:
    """Parse model output and reject evidence references outside the supplied corpus."""
    try:
        payload = json.loads(raw)
        audit = FactAudit.model_validate(payload)
    except (json.JSONDecodeError, ValidationError, TypeError):
        return FactAudit(
            status="invalid_audit",
            limitations=["The model returned an audit that did not match the required schema."],
        )

    invalid_refs = [
        ref
        for claim in audit.claims
        for ref in claim.evidence_ids
        if ref < 1 or ref > evidence_count
    ]
    if invalid_refs:
        return FactAudit(
            status="invalid_audit",
            claims=audit.claims,
            limitations=[
                "The audit referenced evidence IDs outside the provided source list."
            ],
        )
    if evidence_count == 0:
        audit.status = "insufficient_evidence"
        audit.limitations.append(
            "No independent source material was provided; factual claims cannot be grounded."
        )
    return audit
