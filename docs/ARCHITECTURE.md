# Architecture
API validates requests and starts a bounded background job. JobManager owns process-local state and cancellation. PodcastPipeline composes useful stages rather than creating agents for every action: request brief, optional research plan/evidence, outline, Persian script, quality evaluation, limited targeted revision and audio capability check.

Model routing uses configured lightweight models for routine work and strong models for synthesis/editorial. Calls are async, timeout-bounded and retry transient transport/rate/server failures. Provider output is untrusted. Research and TTS use protocols for future adapters.

For production multi-instance use, replace JobManager storage with durable DB records and a queue, persist artifacts/checkpoints, add auth, rate limits, idempotency and tracing metrics.
