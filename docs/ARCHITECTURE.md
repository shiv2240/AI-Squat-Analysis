# Architecture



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

