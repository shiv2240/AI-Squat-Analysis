# Optimization Plan

 — apply after a correct baseline exists

### Video pipeline
- Validate metadata before expensive processing.
- Sample frames rather than process every source frame; benchmark FPS instead of assuming it.
- Resize analysis frames while preserving original video for playback.
- Reuse decoder/model instances; avoid per-frame model initialization.
- Process in bounded batches and release OpenCV resources.
- Avoid retaining full-resolution frames in memory.
- Store compact per-frame evidence; render overlays on demand or in a separate pass.

### Computer vision
- Initialize MediaPipe once per worker.
- Use confidence gates and temporal smoothing; do not smooth across long occlusions as if data were observed.
- Use normalized coordinates and vectorized NumPy calculations.
- Keep bar tracking separate from pose inference.
- Track confidence/continuity; break or invalidate tracks when drift is detected.
- Use a consistent camera plane and disclose perspective limitations.
- Profile before adding complex models or GPU dependencies.

### Backend
- Keep CPU-heavy processing out of FastAPI's async event loop.
- Use background jobs; cap concurrent analyses to available CPU/RAM.
- Stream uploads to disk/object storage instead of reading entire files into memory.
- Add job timeouts, cancellation, cleanup, and bounded retries.
- Cache loaded skill JSON and model instances.
- Add structured logs with `job_id`, stage, duration, and error code.
- Add Redis/worker only when actual load justifies it.

### Frontend
- Lazy-load analysis routes and heavy components.
- Keep video playback independent from large analysis state updates.
- Draw many landmarks/paths on Canvas rather than thousands of DOM nodes.
- Throttle overlay updates with video frame callbacks or animation scheduling.
- Abort stale API requests; show progress and recoverable errors.
- Memoize only components proven expensive by profiling.
- Avoid storing video blobs in global state or localStorage.

### AI and inference cost
- Do not upload full videos to the LLM.
- Use deterministic geometry and rule evaluation for measurements/statuses.
- Send one compact structured evidence payload per analysis or rep batch.
- Constrain output with a JSON schema and token budget.
- Cache explanations by evidence hash + skill version + model version.
- Add timeout and deterministic fallback copy.
- Log model, prompt version, tokens, latency, and estimated cost.
- Treat model output as untrusted until validated.

### Storage and database
- MVP may use local JSON metadata and temporary disk.
- Production should use object storage for large video/annotation artifacts.
- Index job ID, created time, and status in the metadata store.
- Keep large frame arrays outside hot metadata documents.
- Apply retention and deletion policies; use signed URLs for private media.

### Security and privacy
- Check extension, MIME, file signature/decoding, size, duration, and dimensions.
- Generate server-side filenames; never trust user paths.
- Prevent path traversal and enforce storage quotas.
- Keep Gemini/API secrets server-side and out of logs.
- Restrict CORS to known frontend origins.
- Add rate limiting and upload concurrency limits before public release.
- Delete raw videos when retention expires; document data handling.

