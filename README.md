# AI Squat Analysis

A side-view barbell squat video analysis prototype grounded in the supplied low-bar squat reference.

## Project status
This pack is a project blueprint and starter scaffold. It does not claim that the CV pipeline, UI, or deployment has already been implemented or validated.

## Recommended local setup
- Frontend: React + Vite + TypeScript
- Backend: Python + FastAPI + OpenCV + MediaPipe
- Optional explanation layer: Gemini API

See `docs/MASTER_PROJECT_PLAN.md` for the complete PRD, architecture, stage plan, optimization, testing, and submission plan.

## Run (after implementation)
Backend:
```bash
cd backend
python -m venv .venv
# activate the virtual environment
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Frontend:
```bash
cd frontend
npm install
npm run dev
```

Copy `.env.example` files to `.env` and provide secrets locally. Never commit API keys or uploaded videos.
