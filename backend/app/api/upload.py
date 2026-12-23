import hashlib
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile

from app.config import settings
from app.schemas.analysis import JobStatus, UploadResponse
from app.services.job_manager import create_job, get_cached_job_id, run_analysis_pipeline
from app.services.video_processor import ALLOWED_EXTENSIONS

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    force: bool = Query(False),
) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    safe_name = Path(file.filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    if file.content_type and not file.content_type.startswith("video/"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported MIME type '{file.content_type}'. Expected a video/* file.",
        )

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    video_hash = hashlib.sha256(content).hexdigest()
    cached_job_id = None if force else get_cached_job_id(video_hash)
    if cached_job_id:
        return UploadResponse(
            job_id=cached_job_id,
            status=JobStatus.COMPLETED,
            message="Returned cached analysis for identical video.",
        )

    job_id = create_job()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    dest_path = settings.upload_dir / f"{job_id}_{safe_name}"
    dest_path.write_bytes(content)
    background_tasks.add_task(run_analysis_pipeline, job_id, dest_path, video_hash)

    return UploadResponse(
        job_id=job_id,
        status=JobStatus.QUEUED,
        message="Video uploaded and queued for analysis.",
    )
