# AI Usage Report

## 1. Delegated Tasks
- Scaffolding the FastAPI backend (`video_processor`, `pose_detector`, `barbell_tracker`, `rep_detector`, `measurement_engine`, `assessment_engine`, `annotation_service`, `report_generator`).
- Building the React + TypeScript + Tailwind frontend with video upload, polling, synchronized playback, rep timeline, and DOCX/PDF report download.
- Writing unit and API tests in `backend/tests/test_core.py`.

## 2. What Was Inspected & Verified
- Verified `backend/skills/squat-analysis.skill.json` against reference pages 1–35 to ensure no undocumented thresholds were invented and `cannot_assess` is returned when 2D video cannot support a criterion.
- Verified `pytest -v` (5/5 tests passing) and `npm run build` (`tsc -b && vite build`).
- Tested end-to-end upload, pose annotation, rep detection, and DOCX/PDF report generation on a real side-view squat video.

## 3. Meaningful Mistakes Caught & Corrected
1. **MediaPipe API Removal (`mediapipe 1.5.0`)**: The initial `PoseDetector` used `mp.solutions.pose`, which was removed in `mediapipe 1.5.0`, causing `0` reps to be detected. Caught this by inspecting `hasattr(mp, 'solutions')`, downloaded `pose_landmarker_lite.task`, and migrated `PoseDetector` to `mediapipe.tasks.vision.PoseLandmarker`.
2. **Browser Video Codec Compatibility**: OpenCV's `mp4v` codec produced a black `0:00` video in Chrome/Edge. Switched `annotation_service.py` to `VP80` (`.webm`) for native browser playback.
3. **Security & Caching**: Added security headers, `job_id` regex validation, MIME type checks, frame downscaling (`max_width=640`), and SHA-256 video-hash caching.
