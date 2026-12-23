# Development Plan

 — stage by stage

### Stage 0 — Scope and repository setup (15–25 min)
- Create repository and frontend/backend folders.
- Add README, `.gitignore`, `.env.example`, dependency manifests.
- Record MVP constraints and definition of done.
**Exit gate:** both applications start locally; secrets are absent from Git.

### Stage 1 — Skill extraction and schema (25–35 min)
- Parse source document into criteria, source references, assessability, evidence requirements.
- Add JSON schema and example skill.
- Review every criterion against the supplied reference.
**Exit gate:** skill is inspectable, versioned, and not hard-coded into UI components.

### Stage 2 — Upload API and UX (30–45 min)
- Build drag/drop and file picker.
- Validate type, size, duration, dimensions, and decodability.
- Stream upload to disk; return job ID and status.
- Add user-facing recording requirements and failure states.
**Exit gate:** newly uploaded video reaches queued/processing state.

### Stage 3 — Video pipeline and pose landmarks (45–75 min)
- Decode video with OpenCV.
- Sample frames (start conservatively around 8–12 FPS; benchmark on target hardware).
- Initialize MediaPipe once per worker/process.
- Detect hip, knee, ankle, shoulder and other relevant landmarks.
- Store normalized coordinates, confidence, timestamps, and frame indices.
**Exit gate:** landmark overlay follows the lifter on a representative sample.

### Stage 4 — Bar tracking and repetition segmentation (45–60 min)
- Add barbell detection/tracking only when visible and sufficiently stable.
- Implement state machine: `standing → descending → bottom → ascending → standing`.
- Use smoothed hip/knee trajectories, vertical velocity, temporal hysteresis, and minimum phase duration.
- Record rep start, bottom, end, and quality.
**Exit gate:** multiple reps and bottom timestamps align with manual review.

### Stage 5 — Measurements and deterministic assessment (45–60 min)
- Compute 2D knee/hip/back angles with robust vector math.
- Estimate depth from the reference landmarks where visible.
- Calculate bar displacement relative to a calibrated midfoot proxy only when valid.
- Apply skill criteria; attach source, timestamp, confidence, and uncertainty.
**Exit gate:** every criterion returns one valid status and evidence trace.

### Stage 6 — AI explanation layer (25–40 min)
- Send only compact structured measurements and skill context to Gemini.
- Require schema-constrained output.
- Validate that all claims map to supplied evidence and deterministic statuses.
- Add timeout, retry policy, token limits, and fallback templates.
**Exit gate:** AI improves readability but cannot alter the assessment.

### Stage 7 — Results, overlays, and report UX (35–50 min)
- Synchronize Canvas overlay with HTML5 video time.
- Show rep timeline, bottom markers, per-rep findings, summary, and limitations.
- Provide clear labels for observed vs estimated evidence.
**Exit gate:** a non-technical user can locate evidence for every finding.

### Stage 8 — Testing, optimization, deployment, and submission (45–60 min)
- Run common sample and at least one difficult/unsuitable clip.
- Test failure paths and source grounding.
- Profile frame processing, memory, and API latency.
- Deploy or provide reproducible local launch.
- Record actual build time and approximate per-video cost.
**Exit gate:** evidence package, setup guide, limitations, and 15-minute demo are ready.

**Time-box note:** The assignment suggests approximately 4–6 hours. The stage estimates are planning targets, not a guarantee of production-grade accuracy. Record actual time and explicitly disclose anything mocked, manual, or incomplete.

