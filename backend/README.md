# Backend — AI Squat Analysis API

FastAPI service that handles video validation, MediaPipe pose detection, barbell tracking, repetition segmentation, deterministic skill-based assessment, `.webm` annotation rendering, and DOCX/PDF report generation.

## Architecture
- `app/api/health.py` — `GET /health`
- `app/api/upload.py` — `POST /api/upload` (extension, MIME, size checks, SHA-256 deduplication, `?force=true` cache bypass)
- `app/api/analysis.py` — `GET /api/analysis/{job_id}/status`, `GET /api/analysis/{job_id}`, `GET /api/analysis/{job_id}/report?format=docx|pdf`
- `app/services/video_processor.py` — Video validation (up to `600s`) & adaptive frame sampling (`max_width=640`, `15/10/8 fps`)
- `app/services/pose_detector.py` — MediaPipe `PoseLandmarker` (`num_poses=4`, `models/pose_landmarker_lite.task`) with per-person tracking & EMA smoothing
- `app/services/barbell_tracker.py` — Lucas-Kanade optical flow barbell tracker with drift gating
- `app/services/rep_detector.py` — Hysteresis state machine for rep & bottom-frame detection
- `app/services/measurement_engine.py` — 2D knee angle, torso angle, depth offset, bar drift
- `app/services/assessment_engine.py` — Camera angle detection + deterministic skill evaluation
- `app/services/annotation_service.py` — Renders `annotated.webm` (`VP80`)
- `app/services/report_generator.py` — Generates `.docx` (`python-docx`) and `.pdf` (`fpdf2`) reports
- `app/ai/feedback_generator.py` — Optional Gemini plain-language summary layer

## Environment Variables (`.env.example`)
- `APP_PORT=8000`
- `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
- `GEMINI_API_KEY=` *(optional)*
- `GEMINI_MODEL=gemini-2.5-flash`
- `MAX_UPLOAD_SIZE_MB=100`
- `MAX_VIDEO_DURATION_SECONDS=120`

## Setup & Tests
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
