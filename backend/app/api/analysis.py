import re
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from app.schemas.analysis import AnalysisResult, JobStatus, JobStatusResponse
from app.services.job_manager import get_job_result, get_job_status
from app.services.report_generator import generate_docx_report, generate_pdf_report

router = APIRouter(prefix="/api/analysis", tags=["analysis"])
_JOB_ID_RE = re.compile(r"^[a-f0-9]{12}$")


def _validate_job_id(job_id: str) -> None:
    if not _JOB_ID_RE.match(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID format.")


@router.get("/{job_id}/status", response_model=JobStatusResponse)
def analysis_status(job_id: str) -> JobStatusResponse:
    _validate_job_id(job_id)
    status = get_job_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return status


@router.get("/{job_id}", response_model=AnalysisResult)
def analysis_result(job_id: str) -> AnalysisResult:
    _validate_job_id(job_id)
    result = get_job_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return result


@router.get("/{job_id}/report")
def download_report(
    job_id: str,
    format: str = Query("pdf", pattern="^(pdf|docx)$"),
) -> Response:
    _validate_job_id(job_id)
    result = get_job_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if result.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Analysis is not completed yet.")

    if format == "docx":
        data = generate_docx_report(result)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="squat-analysis-report-{job_id}.docx"'
            },
        )

    data = generate_pdf_report(result)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="squat-analysis-report-{job_id}.pdf"'
        },
    )
