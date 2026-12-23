# AI Squat Analysis

Evidence-grounded low-bar squat video analysis web application built with **FastAPI**, **MediaPipe Pose**, **OpenCV**, and **React + TypeScript + Tailwind CSS**.

## Features
- **Multi-Angle Video Analysis**: Automatically classifies camera angle (`side`, `front`, `rear`, `oblique`) and assesses supported criteria while marking unsupported 2D criteria as `cannot_assess`.
- **Pose & Barbell Tracking**: Extracts bilateral 2D pose landmarks (`MediaPipe PoseLandmarker`), tracks barbell end-cap path via optical flow, and renders an annotated `.webm` playback video.
- **Repetition Segmentation & Measurements**: Detects reps and bottom frames, computing knee angle, torso angle, hip-below-knee depth offset, and bar drift.
- **Skill-Grounded Assessment & Reports**: Evaluates each rep deterministically against `backend/skills/squat-analysis.skill.json` with source page citations, optional Gemini plain-language summary, and **DOCX / PDF** report downloads.
- **Performance & Security**: Frame downscaling (`max_width=640`), SHA-256 video-hash caching, bounded job cache, security headers, job ID validation, and MIME/extension checks.

## Local Setup

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

### Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Netlify Deployment (Frontend)
- **Base directory**: `frontend`
- **Build command**: `npm run build`
- **Publish directory**: `dist`
- **Environment variable**: `VITE_API_BASE_URL=<your-backend-url>`
