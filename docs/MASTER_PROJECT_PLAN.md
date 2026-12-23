
# AI Squat Analysis — Product & Engineering Pack

**Version:** 1.0  
**Date:** 23 December 2026  
**Product type:** Consumer-facing web application  
**Reference standard:** User-supplied squat-analysis assignment and its appended squat reference document.

## 1. Executive summary

Build a web application that accepts a side-view video of a person performing barbell squats, detects and annotates visible movement, identifies repetitions and bottom positions, calculates defensible measurements, and returns structured feedback grounded in the supplied reference document.

The product must distinguish direct observations, estimates, and unavailable evidence. It must not invent measurements or claim that a criterion passes when the camera angle cannot support that conclusion. Each criterion returns exactly one status:

- `meets_standard`
- `does_not_meet_standard`
- `cannot_assess`

The reference is specifically centred on the low-bar squat described in the supplied document. Do not silently generalize its cues to high-bar, front-squat, or other squat styles.

## 2. Product requirements document (PRD)

### 2.1 Problem statement

A lifter can record a squat but may not know whether the movement matches the supplied technique standard. A useful product must connect feedback to visible evidence and to the actual source document, rather than generate generic fitness advice.

### 2.2 Goals

1. Complete the real upload → analysis → annotation → feedback journey on a newly uploaded video.
2. Extract the supplied reference into a reusable, inspectable skill file.
3. Detect relevant body landmarks and track the barbell where the image supports it.
4. Identify multiple repetitions and bottom positions.
5. Present timestamped evidence and source-grounded findings.
6. Surface uncertainty and unsupported criteria explicitly.
7. Provide reproducible setup instructions, test evidence, actual build time, trade-offs, costs, and limitations.

### 2.3 Non-goals for the MVP

- Medical diagnosis, injury prediction, or individualized rehabilitation advice.
- Guaranteed biomechanical accuracy from arbitrary camera positions.
- Full 3D reconstruction from a single 2D side-view recording.
- Real-time coaching during a live lift.
- User accounts, subscriptions, social features, workout programming, or cloud video history.
- Automatic assessment of criteria that are not visible in the recording.

### 2.4 Primary user and use case

**Primary user:** A gym-goer or coach who has a side-view recording of a barbell squat and wants evidence-based feedback against the supplied low-bar squat reference.

**Primary journey:** Open app → read recording requirements → upload video → see processing state → review synchronized annotations and rep timeline → inspect criterion findings → understand limitations and next steps.

### 2.5 Functional requirements

| ID | Requirement | Acceptance condition |
|---|---|---|
| FR-01 | Upload video | User can select or drag-and-drop a supported video; progress and errors are visible. |
| FR-02 | Validate media | Server checks extension, MIME, decodability, duration, dimensions, and size. |
| FR-03 | Show requirements | UI states supported formats, maximum duration/size, and side-view recording guidance. |
| FR-04 | Process video | API creates an analysis job and returns a job ID/status. |
| FR-05 | Detect landmarks | Track hip, knee, ankle, shoulder and useful foot/ear landmarks with confidence. |
| FR-06 | Track bar | Estimate bar centre/path only when bar visibility and image quality permit. |
| FR-07 | Detect reps | Segment multiple reps and estimate bottom timestamps. |
| FR-08 | Measure movement | Calculate supported angles, normalized displacements, rep duration, and tracking quality. |
| FR-09 | Annotate | Render synchronized overlays or an annotated playable output tied to source timestamps. |
| FR-10 | Assess | Apply document-derived skill rules per rep and criterion. |
| FR-11 | Explain | Each finding contains status, evidence, timestamp/frame, source citation, explanation, and caveat. |
| FR-12 | Handle uncertainty | Return `cannot_assess` when visibility, confidence, camera geometry, or source criteria are insufficient. |
| FR-13 | Summarize | Show overall summary and per-rep/per-criterion findings. |
| FR-14 | Report | Export or display a concise analysis report with known limitations. |

### 2.6 Non-functional requirements

- **Correctness:** No invented landmarks, angles, bar positions, or unsupported thresholds.
- **Traceability:** Every rule in the skill maps to a source page/section.
- **Reliability:** Invalid or unsupported files fail with actionable messages.
- **Performance:** UI remains responsive while analysis runs; CPU-bound processing does not block the API event loop.
- **Privacy:** Uploaded videos are stored only as long as needed for the prototype; deletion/retention policy is documented.
- **Security:** Validate uploads, generate server-side filenames, constrain file size/duration, keep API keys server-side.
- **Maintainability:** Keep skill data separate from application code and version it.
- **Accessibility:** Keyboard-operable upload and controls, visible focus, captions/labels, adequate contrast.

### 2.7 Product acceptance criteria

The submission is acceptable when:
- A newly uploaded video completes the full flow without a precomputed result or hidden manual step.
- Multiple repetitions are detected on suitable footage.
- Landmark and bar annotations are time-synchronized and visibly follow the subject.
- Findings reference the supplied standard and show supporting timestamps/evidence.
- Unobservable criteria are marked `cannot_assess`, not guessed.
- The common sample is run, or its access failure and substitute are documented.
- At least one difficult/unsuitable recording is tested.
- Setup, services, environment variable names, AI usage, actual time, estimated cost, trade-offs, and limitations are documented.

## 3. Assessment scope and evidence policy

### 3.1 Side-view assessability

| Criterion | Side-view assessment | Evidence / caveat |
|---|---|---|
| Squat depth | Usually assessable if hip crease and top of patella are visible | Compare hip-crease landmark with top-of-knee/patella landmark at bottom. Account for landmark confidence and camera level. |
| Back/torso angle | Estimate possible | Use shoulder/hip segment relative to horizontal. This is a 2D estimate, not spinal curvature or rigidity. |
| Knee angle | Estimate possible | Hip–knee–ankle geometry; dependent on landmark quality and side-on view. |
| Bar path / bar over midfoot | Conditional | Requires visible bar and a defensible foot/midfoot reference; camera perspective and lens distortion limit precision. |
| Hip drive / ascent pattern | Qualitative proxy only | Compare hip and shoulder trajectories during ascent; do not claim muscle activation. |
| Knee tracking parallel to feet | Limited from a strict side view | Requires a view that reveals the foot direction and frontal-plane knee path; often `cannot_assess`. |
| Foot stance / toe angle | Usually not reliable from side view | Needs visible foot orientation and sufficient perspective; mark unavailable where ambiguous. |
| Eye gaze | Conditional | Head/face direction is only a proxy; do not infer exact gaze target from a side silhouette. |
| Bar placement on back | Usually not reliably assessable | A side silhouette may not expose the exact bar-to-scapula relationship. |
| Wrist position / grip | Often unassessable | Occlusion and camera angle commonly prevent reliable joint/hand assessment. |
| Back tightness / spinal rigidity | Not directly measurable from ordinary video | Do not equate a straight-looking silhouette with muscular bracing or tissue stiffness. |

### 3.2 Evidence labels

- `observed`: directly detected visual feature (e.g. landmark coordinates).
- `estimated`: derived geometric quantity (e.g. 2D knee angle).
- `unavailable`: required visual evidence is absent or unreliable.
- `cannot_assess`: criterion-level decision because evidence is insufficient.

Never represent a 2D screen-space estimate as a 3D anatomical measurement. Do not invent pass/fail thresholds absent from the reference. If an implementation uses an operational threshold for segmentation or quality control, label it as an engineering parameter, not a source requirement.

### 3.3 Finding contract

Each finding should include:
- repetition index;
- criterion ID and display name;
- status;
- source page/section;
- timestamp and frame index;
- evidence type and observed/estimated values where relevant;
- confidence/quality indicators;
- short reasoning;
- actionable feedback grounded in the source;
- uncertainty and limitations.

## 4. Recommended technical stack

### Frontend
- React + Vite + TypeScript
- Tailwind CSS for UI styling
- React Router for page navigation
- Zustand or local component state for job/session state
- HTML5 video for playback
- Canvas overlay for pose, bar path, and rep markers
- Axios or Fetch with `AbortController`
- Vitest + React Testing Library

### Backend
- Python 3.11/3.12 (pin the version actually tested)
- FastAPI + Uvicorn
- Pydantic v2 for request/response contracts
- OpenCV for video decoding, frame sampling, and annotation rendering
- MediaPipe Pose Landmarker for body landmarks
- NumPy for vectorized geometry
- Google Gen AI SDK for optional Gemini explanation generation
- Pytest + HTTPX for API and service tests

### Storage and infrastructure
- MVP: local filesystem for temporary uploads/results; JSON metadata.
- Production: object storage (e.g. S3/GCS) for video artifacts, database for job metadata, and a background worker/queue.
- Optional production additions: Redis + RQ/Celery; MongoDB or PostgreSQL; signed URLs; CDN.
- Deployment: Vercel frontend; Render or Google Cloud Run backend. For production video workloads, use a persistent object store and separate worker; do not rely on ephemeral container disk.

### Architecture decision

Use a **modular monolith** for the time-boxed MVP: one React frontend and one FastAPI backend with clear service boundaries. Do not add a separate Node/Express API merely because the developer knows MERN; it adds deployment and integration overhead without improving the core CV task. Introduce a queue and persistent database only when processing duration or multi-user concurrency requires them.

## 5. System architecture

```text
Browser (React)
  ├─ Video upload / requirements / job status
  ├─ Video player + Canvas overlay + rep timeline
  └─ Findings / evidence / source references
          │ HTTPS REST
          ▼
FastAPI application
  ├─ Upload validation + job orchestration
  ├─ Video processor (OpenCV)
  ├─ Pose detector (MediaPipe)
  ├─ Barbell tracker (CV heuristic; confidence-gated)
  ├─ Rep detector (temporal state machine)
  ├─ Measurement engine (NumPy geometry)
  ├─ Deterministic assessment engine + versioned skill JSON
  ├─ Gemini feedback adapter (optional language layer)
  └─ Result/annotation serializer
          │
          ├─ Temporary file storage (MVP)
          └─ Object storage + DB + worker (production)
```

### Critical data flow

1. Validate upload and create `job_id`.
2. Decode video and sample frames at a configurable analysis rate.
3. Run pose inference and bar detection on sampled frames.
4. Smooth landmark trajectories and attach tracking-quality metadata.
5. Detect repetition phases and bottom frames.
6. Compute only supported measurements.
7. Apply deterministic skill rules; preserve `cannot_assess`.
8. Optionally send compact structured evidence (not raw video) to Gemini for explanation.
9. Validate Gemini output against a schema and reject unsupported claims.
10. Return result JSON and synchronized annotation data.

## 6. Reusable skill definition

The starter skill is in `backend/skills/squat-analysis.skill.json`.

Rules:
- Version the skill independently of application code.
- Keep criterion source page and evidence requirements with each rule.
- Treat the reference's low-bar squat as the target technique.
- Keep source statements separate from engineering thresholds.
- The deterministic assessment engine owns statuses.
- Gemini may phrase explanations and coaching cues from evidence, but may not create measurements, infer invisible facts, or change a status.
- Include a `cannot_assess` route for every criterion.

## 7. Development roadmap — stage by stage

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

## 8. Required files and repository layout

```text
ai-squat-analysis/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── upload/        # VideoUploader, UploadProgress, VideoRequirements
│   │   │   ├── video/         # VideoPlayer, PoseOverlay, BarPathOverlay, RepTimeline
│   │   │   ├── analysis/      # SummaryCards, RepAnalysis, FindingCard, ConfidenceIndicator
│   │   │   └── common/        # Header, Loader, ErrorState
│   │   ├── pages/             # Dashboard, Upload, Analysis
│   │   ├── hooks/             # useVideoUpload, useAnalysis, useVideoSync
│   │   ├── services/          # api, videoService, analysisService
│   │   ├── types/             # API and analysis contracts
│   │   ├── utils/             # video/time helpers
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── .env.example
├── backend/
│   ├── app/
│   │   ├── api/               # upload.py, analysis.py, health.py
│   │   ├── services/          # video, pose, rep, bar, measurement, assessment
│   │   ├── ai/                # gemini_client, feedback_generator
│   │   ├── schemas/            # Pydantic contracts
│   │   ├── core/               # config, logging, errors
│   │   └── main.py
│   ├── skills/                 # skill JSON + JSON schema
│   ├── tests/                  # unit, API, integration, regression tests
│   ├── storage/                # temporary uploads and processed output (gitignored)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT_PLAN.md
│   ├── OPTIMIZATION_PLAN.md
│   ├── TEST_PLAN.md
│   ├── AI_USAGE_REPORT_TEMPLATE.md
│   └── BUILD_AND_SUBMISSION_CHECKLIST.md
├── sample-data/
├── docker-compose.yml
├── .gitignore
└── README.md
```

### File responsibilities

- `squat-analysis.skill.json`: source-derived criteria, assessability, evidence contract, source pages.
- `skill-schema.json`: validates skill shape.
- `pose_detector.py`: landmark inference only; no pass/fail decisions.
- `barbell_tracker.py`: bar centre/path and tracking confidence; return unavailable when uncertain.
- `rep_detector.py`: phase segmentation and rep boundaries.
- `measurement_engine.py`: pure geometry functions with unit tests.
- `assessment_engine.py`: deterministic status assignment using the skill.
- `feedback_generator.py`: optional language generation from verified evidence.
- `annotation_service.py`: overlay frame/timestamp serialization or rendered output.
- `analysis.py`: job status and result endpoints.
- `analysis.ts`: frontend types matching backend contracts.
- `TESTING_REPORT.md`: actual test cases, outcomes, failures, and evidence.

## 9. API contract (MVP)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check and version |
| `POST` | `/api/v1/videos` | Upload and validate video; create job |
| `GET` | `/api/v1/analyses/{job_id}` | Job status/progress |
| `GET` | `/api/v1/analyses/{job_id}/result` | Structured analysis |
| `GET` | `/api/v1/analyses/{job_id}/annotations` | Timestamped overlay data |
| `GET` | `/api/v1/skills/current` | Current skill and version |

Suggested status values: `uploaded`, `queued`, `processing`, `completed`, `failed`.

## 10. Data contracts

### Annotation frame
```json
{
  "frame_index": 120,
  "timestamp_ms": 4000,
  "landmarks": {
    "hip": {"x": 0.52, "y": 0.61, "confidence": 0.94, "evidence": "observed"},
    "knee": {"x": 0.57, "y": 0.78, "confidence": 0.91, "evidence": "observed"}
  },
  "barbell": {"center_x": 0.48, "center_y": 0.31, "confidence": 0.78, "evidence": "estimated"},
  "rep_phase": "bottom",
  "tracking_quality": "good"
}
```

### Finding
```json
{
  "rep_index": 2,
  "criterion_id": "depth",
  "status": "cannot_assess",
  "source": {"reference_page": 1, "section": "Depth landmarks"},
  "evidence": {
    "timestamp_ms": 6240,
    "frame_index": 187,
    "type": "estimated",
    "measurements": {},
    "confidence": 0.32
  },
  "explanation": "The hip crease is occluded at the bottom position.",
  "actionable_feedback": "Record another side-view clip with the hip crease and knee clearly visible.",
  "uncertainty": ["Landmark confidence below the configured quality gate."]
}
```

## 11. Optimization plan — apply after a correct baseline exists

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

## 12. Testing and validation plan

### Test video matrix
1. Clear side view, full body and bar visible, multiple repetitions.
2. Common sample from assignment.
3. Partial-depth squat.
4. Barbell occluded or out of frame.
5. Poor lighting / motion blur.
6. Feet or head cropped.
7. Front/oblique view instead of side view.
8. Corrupt or unsupported file.
9. Very long or oversized file.
10. Different squat style (high-bar/front squat) to verify style warning and avoid applying low-bar cues blindly.

### Metrics to record
- Rep detection precision/recall against manually labelled reps.
- Bottom-frame timestamp error against manual review.
- Landmark detection availability and confidence by body part.
- Bar-track continuity and drift rate.
- Criterion-level agreement with manual evidence review.
- Correct `cannot_assess` rate on unsuitable footage.
- End-to-end processing time, peak memory, and AI cost per video.

### Required automated tests
- Geometry angle calculations, zero-length vector handling, cosine clipping.
- Rep state machine transitions and noisy signal handling.
- Skill schema validation and source reference presence.
- Assessment status contract and cannot-assess behavior.
- Upload validation and path safety.
- API response schema and job state transitions.
- Frontend upload errors, polling, video synchronization, and findings rendering.

## 13. Environment and setup

### Backend `.env.example`
```dotenv
APP_ENV=development
APP_PORT=8000
CORS_ORIGINS=http://localhost:5173
GEMINI_API_KEY=
GEMINI_MODEL=
MAX_UPLOAD_SIZE_MB=100
MAX_VIDEO_DURATION_SECONDS=120
UPLOAD_DIR=storage/uploads
PROCESSED_DIR=storage/processed
SKILL_FILE=skills/squat-analysis.skill.json
```

### Frontend `.env.example`
```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

### Python dependency baseline
```text
fastapi
uvicorn[standard]
python-multipart
opencv-python-headless
mediapipe
numpy
pydantic
pydantic-settings
google-genai
python-dotenv
pytest
httpx
```
Pin exact versions after verifying compatibility in the target environment. Do not claim a tested version matrix until it has been run.

### Frontend dependency baseline
```text
react
react-dom
react-router-dom
typescript
vite
tailwindcss
axios
zustand
lucide-react
vitest
@testing-library/react
@testing-library/user-event
```

## 14. Deployment plan

**Prototype:** Vercel frontend + Render/Cloud Run FastAPI service. Use local temporary storage only for a controlled demo and disclose the limitation.

**Production direction:**
- Frontend on Vercel or equivalent static hosting.
- FastAPI API service on Cloud Run/managed container hosting.
- Persistent object storage for uploads and outputs.
- Separate worker process for CPU-heavy video analysis.
- Queue for job dispatch and retries.
- Database for job metadata and audit trail.
- Signed URLs, retention cleanup, request limits, monitoring, and alerts.

Do not rely on container-local disk for durable user videos on Cloud Run or other ephemeral container platforms.

## 15. Submission and demonstration checklist

### Required deliverables
- Working application URL or reproducible local launch instructions.
- Source repository.
- Document-derived skill file.
- Setup instructions and environment variable names (no secrets).
- Architecture/model/tool choice note.
- Actual time spent.
- Approximate build and per-video costs, with assumptions.
- Key trade-offs and known limitations.
- AI usage report: delegated tasks, inspected output, and one meaningful mistake caught/corrected.
- Common sample evidence or documented access failure/substitute.
- One difficult or unsuitable video result.
- Evidence of landmark placement, bar path, source grounding, and feedback.

### 15-minute walkthrough
- 0–2 min: problem, target user, product value.
- 2–5 min: upload and recording requirements.
- 5–8 min: live processing, annotations, repetition timeline.
- 8–11 min: skill file, evidence, source-grounded findings.
- 11–13 min: architecture, model boundaries, AI role.
- 13–15 min: difficult clip, failure handling, limitations, roadmap.

## 16. Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Side-view cannot prove 3D alignment | Label estimates; mark unsupported criteria cannot assess. |
| Barbell tracker drifts | Confidence/continuity checks; no path result when track is unreliable. |
| Pose landmarks jitter | Temporal smoothing with occlusion-aware confidence handling. |
| Rep segmentation over/under-counts | State machine, hysteresis, minimum duration, manual validation set. |
| LLM hallucinates coaching claims | LLM receives evidence only; schema validation; deterministic status is immutable. |
| Video processing exceeds time box | Reduce analysis FPS/resolution; limit clip duration; process asynchronously. |
| Ephemeral storage loses videos | Use object storage for production. |
| Reference criteria are interpreted too broadly | Keep exact source wording/page references and separate inference from source requirement. |

## 17. Recommended implementation order

1. Make upload and job status work end-to-end.
2. Make frame extraction and pose overlay correct.
3. Make repetition detection reliable on the common sample.
4. Add measurements with confidence and unit tests.
5. Add the skill-driven deterministic assessment.
6. Add Gemini only as an explanation layer.
7. Finish result UX and report.
8. Test unsuitable footage, optimize measured bottlenecks, document limitations.

**Guiding principle:** A smaller system with traceable, verified evidence is better than a polished system that confidently reports unsupported biomechanics.
