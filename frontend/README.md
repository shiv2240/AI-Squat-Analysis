# Frontend — AI Squat Analysis UI

React + TypeScript + Vite + Tailwind CSS v4 web application for uploading squat videos, viewing synchronized pose/barbell annotations, inspecting per-rep criterion findings, and downloading DOCX/PDF reports.

## Key Files
- `src/App.tsx` — Upload UI, recording requirements, live job polling, annotated `.webm` player with rep-bottom seek, rep timeline, criterion findings cards, and DOCX/PDF download buttons.
- `src/api/client.ts` — Axios client for `/api/upload`, `/api/analysis/{job_id}/status`, and `/api/analysis/{job_id}`.
- `src/types/analysis.ts` — TypeScript interfaces matching the backend Pydantic schemas.

## Environment Variables (`.env.example`)
- `VITE_API_BASE_URL=http://localhost:8000`

## Local Development & Build
```powershell
npm install
npm run dev      # Starts Vite dev server on http://localhost:5173
npm run build    # Type-checks (tsc -b) and builds production bundle to dist/
```

## Netlify Deployment
- **Base directory**: `frontend`
- **Build command**: `npm run build`
- **Publish directory**: `dist`
- **Environment variable**: `VITE_API_BASE_URL=<your-deployed-backend-url>`
