from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile

from app.config import settings
from app.schemas.analysis import JobStatus, UploadResponse
from app.services.job_manager import create_job, run_analysis_pipeline
from app.services.video_processor import ALLOWED_EXTENSIONS

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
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

    job_id = create_job()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    dest_path = settings.upload_dir / f"{job_id}_{safe_name}"

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    dest_path.write_bytes(content)
    background_tasks.add_task(run_analysis_pipeline, job_id, dest_path)

    return UploadResponse(
        job_id=job_id,
        status=JobStatus.QUEUED,
        message="Video uploaded and queued for analysis.",
    )
