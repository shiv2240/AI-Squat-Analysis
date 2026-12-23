from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CriterionStatus(str, Enum):
    MEETS_STANDARD = "meets_standard"
    DOES_NOT_MEET_STANDARD = "does_not_meet_standard"
    CANNOT_ASSESS = "cannot_assess"


class EvidenceType(str, Enum):
    OBSERVED = "observed"
    ESTIMATED = "estimated"
    UNAVAILABLE = "unavailable"


class SourceReference(BaseModel):
    reference_page: Optional[int] = None
    reference_pages: list[int] = Field(default_factory=list)
    section: str = ""


class FindingEvidence(BaseModel):
    timestamp_ms: Optional[int] = None
    frame_index: Optional[int] = None
    type: EvidenceType = EvidenceType.UNAVAILABLE
    measurements: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.0


class CriterionFinding(BaseModel):
    person_index: int = 1
    rep_index: int
    criterion_id: str
    criterion_name: str
    status: CriterionStatus
    source: SourceReference
    evidence: FindingEvidence
    explanation: str
    actionable_feedback: str
    uncertainty: str


class RepSummary(BaseModel):
    person_index: int = 1
    rep_index: int
    start_frame: int
    bottom_frame: int
    end_frame: int
    start_ms: int
    bottom_ms: int
    end_ms: int
    duration_ms: int
    min_knee_angle_deg: Optional[float] = None
    torso_angle_at_bottom_deg: Optional[float] = None
    hip_below_knee_px: Optional[float] = None
    depth_confidence: float = 0.0
    bar_drift_px: Optional[float] = None


class FrameLandmark(BaseModel):
    x: float
    y: float
    visibility: float


class FramePose(BaseModel):
    frame_index: int
    timestamp_ms: int
    landmarks: dict[str, FrameLandmark] = Field(default_factory=dict)
    bar_center: Optional[tuple[float, float]] = None
    bar_confidence: float = 0.0


class VideoMetadata(BaseModel):
    filename: str
    width: int
    height: int
    fps: float
    frame_count: int
    duration_seconds: float
    analyzed_fps: float


class AnalysisSummary(BaseModel):
    person_count: int = 1
    total_reps: int
    meets_standard_count: int
    does_not_meet_standard_count: int
    cannot_assess_count: int
    overall_notes: str
    limitations: list[str] = Field(default_factory=list)
    ai_explanation_used: bool = False


class AnalysisResult(BaseModel):
    job_id: str
    status: JobStatus
    video_metadata: Optional[VideoMetadata] = None
    annotated_video_url: Optional[str] = None
    reps: list[RepSummary] = Field(default_factory=list)
    findings: list[CriterionFinding] = Field(default_factory=list)
    summary: Optional[AnalysisSummary] = None
    error: Optional[str] = None


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: int = 0
    message: str = ""
    error: Optional[str] = None


class UploadResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: str
