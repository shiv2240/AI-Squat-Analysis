from pathlib import Path
from typing import Dict
import uuid

from app.ai.feedback_generator import generate_plain_language_summary
from app.config import settings
from app.schemas.analysis import (
    AnalysisResult,
    AnalysisSummary,
    CriterionFinding,
    JobStatus,
    JobStatusResponse,
)
from app.services.annotation_service import render_annotated_video
from app.services.assessment_engine import assess_rep, load_skill
from app.services.barbell_tracker import track_barbell
from app.services.measurement_engine import compute_rep_measurements
from app.services.pose_detector import PoseDetector
from app.services.rep_detector import detect_reps
from app.services.video_processor import iter_sampled_frames, validate_video_file

_JOBS_STATUS: Dict[str, JobStatusResponse] = {}
_JOBS_RESULT: Dict[str, AnalysisResult] = {}
_HASH_TO_JOB_ID: Dict[str, str] = {}
_MAX_CACHED_JOBS = 20


def get_cached_job_id(video_hash: str) -> str | None:
    job_id = _HASH_TO_JOB_ID.get(video_hash)
    if job_id and job_id in _JOBS_RESULT and _JOBS_RESULT[job_id].status == JobStatus.COMPLETED:
        return job_id
    return None


def create_job() -> str:
    if len(_JOBS_STATUS) >= _MAX_CACHED_JOBS:
        oldest = next(iter(_JOBS_STATUS))
        _JOBS_STATUS.pop(oldest, None)
        _JOBS_RESULT.pop(oldest, None)
        for h, jid in list(_HASH_TO_JOB_ID.items()):
            if jid == oldest:
                _HASH_TO_JOB_ID.pop(h, None)
    job_id = uuid.uuid4().hex[:12]
    _JOBS_STATUS[job_id] = JobStatusResponse(
        job_id=job_id, status=JobStatus.QUEUED, progress=0, message="Queued for analysis"
    )
    _JOBS_RESULT[job_id] = AnalysisResult(job_id=job_id, status=JobStatus.QUEUED)
    return job_id


def get_job_status(job_id: str) -> JobStatusResponse | None:
    return _JOBS_STATUS.get(job_id)


def get_job_result(job_id: str) -> AnalysisResult | None:
    return _JOBS_RESULT.get(job_id)


def _update_status(job_id: str, status: JobStatus, progress: int, message: str, error: str | None = None) -> None:
    _JOBS_STATUS[job_id] = JobStatusResponse(
        job_id=job_id, status=status, progress=progress, message=message, error=error
    )


def run_analysis_pipeline(job_id: str, video_path: Path, video_hash: str | None = None) -> None:
    try:
        _update_status(job_id, JobStatus.PROCESSING, 10, "Validating video")
        meta = validate_video_file(
            video_path,
            max_size_mb=settings.max_upload_size_mb,
            max_duration_seconds=settings.max_video_duration_seconds,
        )

        _update_status(job_id, JobStatus.PROCESSING, 25, "Extracting frames")
        frames = list(iter_sampled_frames(video_path, target_fps=meta.analyzed_fps))

        _update_status(job_id, JobStatus.PROCESSING, 45, "Detecting pose landmarks")
        detector = PoseDetector()
        try:
            multi_poses = detector.detect_frames_multi(frames)
        finally:
            detector.close()

        _update_status(job_id, JobStatus.PROCESSING, 60, "Tracking barbell & segmenting reps")
        skill = load_skill(settings.skill_file)
        rep_summaries = []
        findings: list[CriterionFinding] = []
        primary_poses = multi_poses.get(1, [])

        for pid, person_poses in multi_poses.items():
            person_poses = track_barbell(frames, person_poses)
            detected_reps = detect_reps(person_poses)
            for r in detected_reps:
                rep_sum = compute_rep_measurements(r, person_poses)
                rep_sum.person_index = pid
                rep_summaries.append(rep_sum)
                findings.extend(assess_rep(rep_sum, person_poses, skill))

        _update_status(job_id, JobStatus.PROCESSING, 90, "Rendering annotated video")
        out_video = settings.processed_dir / job_id / "annotated.webm"
        render_annotated_video(frames, primary_poses, rep_summaries, out_video, fps=meta.analyzed_fps)
        annotated_url = f"/processed/{job_id}/annotated.webm"

        overall_notes, ai_used = generate_plain_language_summary(rep_summaries, findings)
        meets = sum(1 for f in findings if f.status.value == "meets_standard")
        fails = sum(1 for f in findings if f.status.value == "does_not_meet_standard")
        cannot = sum(1 for f in findings if f.status.value == "cannot_assess")

        summary = AnalysisSummary(
            person_count=len(multi_poses),
            total_reps=len(rep_summaries),
            meets_standard_count=meets,
            does_not_meet_standard_count=fails,
            cannot_assess_count=cannot,
            overall_notes=overall_notes,
            limitations=[
                "2D side-view estimates cannot measure 3D joint angles or spinal rigidity.",
                "Criteria requiring frontal or rear views (stance, knee tracking, bar placement, grip) are marked cannot_assess.",
                "Barbell tracking relies on visual contrast near the shoulder and may be unavailable under occlusion.",
            ],
            ai_explanation_used=ai_used,
        )

        _JOBS_RESULT[job_id] = AnalysisResult(
            job_id=job_id,
            status=JobStatus.COMPLETED,
            video_metadata=meta,
            annotated_video_url=annotated_url,
            reps=rep_summaries,
            findings=findings,
            summary=summary,
        )
        _update_status(job_id, JobStatus.COMPLETED, 100, "Analysis complete")
        if video_hash:
            _HASH_TO_JOB_ID[video_hash] = job_id
    except Exception as exc:
        err_msg = str(exc)
        _JOBS_RESULT[job_id] = AnalysisResult(
            job_id=job_id, status=JobStatus.FAILED, error=err_msg
        )
        _update_status(job_id, JobStatus.FAILED, 100, "Analysis failed", error=err_msg)
