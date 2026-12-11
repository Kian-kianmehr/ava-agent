from app.evaluation.fact_audit import parse_fact_audit


def test_fact_audit_rejects_out_of_range_evidence_ids():
    audit = parse_fact_audit(
        '{"status":"completed","claims":[{"claim":"A fact","verdict":"supported",'
        '"evidence_ids":[3],"rationale":"source"}],"limitations":[]}',
        evidence_count=1,
    )
    assert audit.status == "invalid_audit"


def test_fact_audit_marks_no_sources_as_insufficient():
    audit = parse_fact_audit(
        '{"status":"completed","claims":[{"claim":"A fact","verdict":"unsupported",'
        '"evidence_ids":[],"rationale":"no sources"}],"limitations":[]}',
        evidence_count=0,
    )
    assert audit.status == "insufficient_evidence"
    assert audit.limitations


def test_fact_audit_handles_malformed_model_output():
    audit = parse_fact_audit("not json", evidence_count=2)
    assert audit.status == "invalid_audit"
