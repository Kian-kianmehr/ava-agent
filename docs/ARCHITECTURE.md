# Architecture and factual quality

The API validates requests and starts a bounded background job. JobManager persists requests, progress, results and terminal states in SQLite. On service restart, jobs left in a non-terminal state are marked failed as interrupted; automatic resumable checkpoints are not yet implemented.

PodcastPipeline stages:
1. Request brief and audience analysis.
2. Optional research through a ResearchProvider contract; user-supplied source text can also be added as evidence.
3. Outline generation using numbered evidence excerpts.
4. Script generation with explicit anti-fabrication instructions, uncertainty handling, and source references.
5. Heuristic checks for length, speaker structure, repeated paragraphs and evidence availability.
6. Structured model-based factual claim audit against the supplied excerpts only.
7. Bounded revision based on findings, followed by another claim audit.
8. Audio capability check.

## Evidence audit semantics
Audit verdicts are supported, unsupported, contradicted, or uncertain. Evidence references are 1-based and validated against the actual supplied evidence list. The parser rejects malformed audit JSON and out-of-range references. The result exposes the audit and its limitations.

This is not independent fact verification: the model may fail to identify claims or misread the evidence. A supported verdict means only that the model judged the provided excerpt relevant; it does not prove that the excerpt itself is reliable or true. No sources means no meaningful claim-level grounding and is explicitly reported as insufficient evidence.

Model routing uses configured lightweight models for routine work and strong models for synthesis/editorial. Calls are async, timeout-bounded and retry transient transport/rate/server failures. Provider output is untrusted. Research and TTS use protocols for future adapters.

For production-grade accuracy, next steps are a real search/retrieval adapter, source credibility metadata, independent corroboration for consequential claims, citation-to-sentence mapping, human-review thresholds, regression benchmark datasets, and measurable factual error/coverage metrics. Multi-instance production also needs a distributed queue, auth, rate limits, idempotency, and tracing.
