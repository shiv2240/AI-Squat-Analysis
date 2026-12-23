export type JobStatus = "queued" | "processing" | "completed" | "failed";
export type CriterionStatus =
  | "meets_standard"
  | "does_not_meet_standard"
  | "cannot_assess";

export interface SourceReference {
  reference_page: number | null;
  reference_pages: number[];
  section: string;
}

export interface FindingEvidence {
  timestamp_ms: number | null;
  frame_index: number | null;
  type: "observed" | "estimated" | "unavailable";
  measurements: Record<string, number | string>;
  confidence: number;
}

export interface CriterionFinding {
  person_index: number;
  rep_index: number;
  criterion_id: string;
  criterion_name: string;
  status: CriterionStatus;
  source: SourceReference;
  evidence: FindingEvidence;
  explanation: string;
  actionable_feedback: string;
  uncertainty: string;
}

export interface RepSummary {
  person_index: number;
  rep_index: number;
  start_frame: number;
  bottom_frame: number;
  end_frame: number;
  start_ms: number;
  bottom_ms: number;
  end_ms: number;
  duration_ms: number;
  min_knee_angle_deg: number | null;
  torso_angle_at_bottom_deg: number | null;
  hip_below_knee_px: number | null;
  depth_confidence: number;
  bar_drift_px: number | null;
}

export interface VideoMetadata {
  filename: string;
  width: number;
  height: number;
  fps: number;
  frame_count: number;
  duration_seconds: number;
  analyzed_fps: number;
}

export interface AnalysisSummary {
  person_count: number;
  total_reps: number;
  meets_standard_count: number;
  does_not_meet_standard_count: number;
  cannot_assess_count: number;
  overall_notes: string;
  limitations: string[];
  ai_explanation_used: boolean;
}

export interface AnalysisResult {
  job_id: string;
  status: JobStatus;
  video_metadata: VideoMetadata | null;
  annotated_video_url: string | null;
  reps: RepSummary[];
  findings: CriterionFinding[];
  summary: AnalysisSummary | null;
  error: string | null;
}

export interface JobStatusResponse {
  job_id: string;
  status: JobStatus;
  progress: number;
  message: string;
  error: string | null;
}
