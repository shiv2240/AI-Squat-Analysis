# AI Squat Analysis — Full-Stack Application

An evidence-grounded, consumer-facing web application that analyzes barbell squat videos against a structured low-bar squat reference standard. Built with **FastAPI**, **MediaPipe Pose**, **OpenCV**, **React**, **TypeScript**, and **Tailwind CSS**.

---

## 1. End-to-End Flow

```text
User uploads video (MP4 / MOV / WEBM)
        │
        ▼
[1. Upload & Security Gate]  ──► Extension + MIME + Size check + SHA-256 hash
        │                               │
        │ (cache miss)                  │ (cache hit)
        ▼                               ▼
[2. Video Validation & Sampling]   Return cached Job ID immediately
        │  Downscale to max 640px width, sample @ ~15 fps
        ▼
[3. Pose & Barbell Tracking]
        │  MediaPipe PoseLandmarker (bilateral landmarks)
        │  Lucas-Kanade optical flow for barbell end-cap
        ▼
[4. Rep Segmentation & Measurements]
        │  Hysteresis state machine on hip trajectory
        │  2D knee angle, torso angle, hip-below-knee depth, bar drift
        ▼
[5. Camera Angle & Skill Assessment]
        │  Auto-classify camera angle (side / front / rear / oblique)
        │  Deterministic evaluation against backend/skills/squat-analysis.skill.json
        │  Outputs: meets_standard | does_not_meet_standard | cannot_assess
        ▼
[6. Annotation & Report Generation]
        │  Render annotated.webm (VP80) with skeleton, bar path & bottom markers
        │  Optional Gemini plain-language summary (never alters statuses)
        ▼
[7. Frontend Review & Export]
           Synchronized video player, rep timeline, source-cited findings,
           and downloadable DOCX / PDF reports
```

---

## 2. Tech Stack & Why We Chose It

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend API** | FastAPI + Uvicorn + Pydantic v2 | Async background jobs, strict schema validation, OpenAPI docs |
| **Pose Estimation** | MediaPipe `PoseLandmarker` (`pose_landmarker_lite.task`) | Fast, accurate 2D bilateral body landmarks without GPU requirements |
| **Video & Tracking** | OpenCV (`opencv-python-headless`) | Frame sampling, `INTER_AREA` downscaling, Lucas-Kanade bar tracking, `VP80` `.webm` rendering |
| **Skill Engine** | JSON Skill (`squat-analysis.skill.json`) | Separates domain rules & source page citations (pages 1–35) from application code |
| **AI Explanation** | Google Gemini (`google-genai`, optional) | Rewrites validated findings into plain-language summaries without inventing numbers |
| **Reports** | `python-docx` + `fpdf2` | Generates downloadable `.docx` and `.pdf` reports with zero external OS dependencies |
| **Frontend** | React + TypeScript + Vite + Tailwind CSS v4 | Responsive UI with upload progress, live polling, synchronized video seek, and report export |

---

## 3. Our Approach & Design Principles

1. **Evidence-First, Deterministic Assessment**:
   - Pass/fail statuses (`meets_standard`, `does_not_meet_standard`, `cannot_assess`) are owned by the deterministic `assessment_engine.py`, never by an LLM.
   - Every finding cites the exact reference page(s), frame index, timestamp, measurement, and uncertainty caveat.
2. **Honest Uncertainty (`cannot_assess`)**:
   - A 2D video cannot measure 3D joint angles or spinal/muscular bracing (`back_tightness` is always `cannot_assess`).
   - Camera angle is automatically detected (`side`, `front`, `rear`, `oblique`): frontal criteria (`knee_tracking`, `foot_stance`) are assessed in front/oblique/rear views and marked `cannot_assess` in strict side views.
3. **Performance & Caching**:
   - Frames are downscaled to `max_width=640` during extraction, cutting memory and CV processing time by 4x–9x.
   - Uploaded videos are hashed with **SHA-256**; identical re-uploads return the cached result immediately.
4. **Security Hardening**:
   - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`), strict `job_id` regex validation (`^[a-f0-9]{12}$`), filename sanitization, and MIME/extension checks.

---

## 4. Repository Structure

```text
squat_ai_project_pack/
├── backend/          # FastAPI app, CV pipeline, skill files, tests (see backend/README.md)
├── frontend/         # React + TypeScript + Tailwind UI (see frontend/README.md)
├── docs/             # PRD, Architecture, Test Plan, AI Usage Report
├── sample-data/      # Sample video notes
└── README.md         # This file
```

---

## 5. Quick Start (Local)

1. **Backend**:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
2. **Frontend**:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
3. Open `http://localhost:5173`, upload a squat video, click **Analyze Video**, and download the **DOCX** or **PDF** report.
