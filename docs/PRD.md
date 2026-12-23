# Product Requirements Document (PRD)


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

