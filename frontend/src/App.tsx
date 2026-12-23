import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileVideo,
  HelpCircle,
  Loader2,
  Play,
  Upload,
  XCircle,
} from "lucide-react";
import {
  API_BASE_URL,
  getAnalysisResult,
  getJobStatus,
  uploadSquatVideo,
} from "./api/client";
import type {
  AnalysisResult,
  CriterionFinding,
  CriterionStatus,
  JobStatusResponse,
} from "./types/analysis";

const STATUS_BADGE: Record<
  CriterionStatus,
  { label: string; classes: string; icon: React.ReactNode }
> = {
  meets_standard: {
    label: "Meets Standard",
    classes: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    icon: <CheckCircle2 className="w-4 h-4 text-emerald-400" />,
  },
  does_not_meet_standard: {
    label: "Does Not Meet",
    classes: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    icon: <XCircle className="w-4 h-4 text-rose-400" />,
  },
  cannot_assess: {
    label: "Cannot Assess",
    classes: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    icon: <HelpCircle className="w-4 h-4 text-amber-400" />,
  },
};

export default function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadPct, setUploadPct] = useState<number>(0);
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatusResponse | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedTarget, setSelectedTarget] = useState<{
    person: number;
    rep: number;
  }>({ person: 1, rep: 1 });
  const [showAllFindings, setShowAllFindings] = useState<boolean>(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  useEffect(() => {
    if (!jobId) return;
    let active = true;
    const timer = setInterval(async () => {
      try {
        const st = await getJobStatus(jobId);
        if (!active) return;
        setJobStatus(st);
        if (st.status === "completed") {
          clearInterval(timer);
          const res = await getAnalysisResult(jobId);
          if (active) {
            setResult(res);
            if (res.reps.length > 0) {
              setSelectedTarget({
                person: res.reps[0].person_index,
                rep: res.reps[0].rep_index,
              });
            }
          }
        } else if (st.status === "failed") {
          clearInterval(timer);
          setError(st.error || "Analysis failed.");
        }
      } catch (err: unknown) {
        if (active) {
          clearInterval(timer);
          setError(err instanceof Error ? err.message : "Polling failed.");
        }
      }
    }, 1000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [jobId]);

  const handleUpload = async (force: boolean = false) => {
    if (!selectedFile) return;
    setError(null);
    setResult(null);
    setJobStatus(null);
    setUploadPct(0);
    try {
      const { job_id } = await uploadSquatVideo(selectedFile, setUploadPct, force);
      setJobId(job_id);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    }
  };

  const seekToMs = (ms: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = ms / 1000;
      videoRef.current.play().catch(() => {});
    }
  };

  const handleDownloadReport = (format: "docx" | "pdf") => {
    if (!result) return;
    window.open(
      `${API_BASE_URL}/api/analysis/${result.job_id}/report?format=${format}`,
      "_blank"
    );
  };

  const repFindings: CriterionFinding[] = result
    ? showAllFindings
      ? result.findings
      : result.findings.filter(
          (f) =>
            f.person_index === selectedTarget.person &&
            f.rep_index === selectedTarget.rep
        )
    : [];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              AI Squat Analysis
            </h1>
            <p className="text-xs text-slate-400">
              Evidence-grounded low-bar squat assessment from 2D side-view video
            </p>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-sky-500/10 text-sky-300 border border-sky-500/20">
            Low-Bar Reference Standard
          </span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8 space-y-8">
        {/* Upload & Recording Requirements */}
        <section className="grid md:grid-cols-3 gap-6">
          <div className="md:col-span-2 rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-4">
            <h2 className="text-base font-medium flex items-center gap-2">
              <Upload className="w-4 h-4 text-sky-400" />
              Upload Side-View Squat Video
            </h2>
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-700 hover:border-sky-500/60 rounded-lg p-8 cursor-pointer transition">
              <FileVideo className="w-8 h-8 text-slate-400 mb-2" />
              <span className="text-sm text-slate-200">
                {selectedFile ? selectedFile.name : "Click to select a video file (.mp4, .mov, .webm)"}
              </span>
              <span className="text-xs text-slate-500 mt-1">
                Max 100 MB • Max 600 seconds (10 min)
              </span>
              <input
                type="file"
                accept="video/*"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              />
            </label>

            <div className="flex flex-wrap items-center gap-3">
              <button
                onClick={() => handleUpload(false)}
                disabled={!selectedFile || (jobStatus?.status === "processing")}
                className="px-4 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 disabled:opacity-40 text-slate-950 font-medium text-sm transition"
              >
                Analyze Video
              </button>
              <button
                type="button"
                onClick={() => handleUpload(true)}
                disabled={!selectedFile || (jobStatus?.status === "processing")}
                className="px-3 py-2 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 font-medium text-xs transition"
              >
                Re-analyze (Bypass Cache)
              </button>
              {uploadPct > 0 && uploadPct < 100 && (
                <span className="text-xs text-slate-400">Uploading: {uploadPct}%</span>
              )}
              {jobStatus && jobStatus.status !== "completed" && jobStatus.status !== "failed" && (
                <span className="text-xs text-sky-300 flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  {jobStatus.message} ({jobStatus.progress}%)
                </span>
              )}
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-3 text-sm">
            <h3 className="font-medium text-slate-200">Recording Requirements</h3>
            <ul className="space-y-2 text-xs text-slate-400 list-disc pl-4">
              <li>Record from a strict <strong>side view</strong> at hip/waist height.</li>
              <li>Keep full body (head to feet) and barbell sleeve visible.</li>
              <li>Use stable camera placement and clear lighting.</li>
              <li>2D side-view cannot assess stance width, knee valgus, or spinal bracing—those will be marked <code className="text-amber-300">cannot_assess</code>.</li>
            </ul>
          </div>
        </section>

        {/* Results Section */}
        {result && result.status === "completed" && (
          <section className="space-y-6">
            {/* Summary */}
            {result.summary && (
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <h2 className="text-base font-medium">Analysis Summary</h2>
                  <div className="flex gap-3 text-xs">
                    <span className="px-2.5 py-1 rounded bg-slate-800">
                      People: <strong>{result.summary.person_count}</strong>
                    </span>
                    <span className="px-2.5 py-1 rounded bg-slate-800">
                      Reps: <strong>{result.summary.total_reps}</strong>
                    </span>
                    <span className="px-2.5 py-1 rounded bg-emerald-500/15 text-emerald-300">
                      Meets: <strong>{result.summary.meets_standard_count}</strong>
                    </span>
                    <span className="px-2.5 py-1 rounded bg-rose-500/15 text-rose-300">
                      Does Not Meet: <strong>{result.summary.does_not_meet_standard_count}</strong>
                    </span>
                    <span className="px-2.5 py-1 rounded bg-amber-500/15 text-amber-300">
                      Cannot Assess: <strong>{result.summary.cannot_assess_count}</strong>
                    </span>
                    <button
                      type="button"
                      onClick={() => handleDownloadReport("docx")}
                      className="px-3 py-1 rounded bg-sky-500 hover:bg-sky-400 text-slate-950 font-medium flex items-center gap-1.5 transition"
                    >
                      <Download className="w-3.5 h-3.5" />
                      Download DOCX
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDownloadReport("pdf")}
                      className="px-3 py-1 rounded bg-indigo-500 hover:bg-indigo-400 text-white font-medium flex items-center gap-1.5 transition"
                    >
                      <Download className="w-3.5 h-3.5" />
                      Download PDF
                    </button>
                  </div>
                </div>
                <p className="text-sm text-slate-300">{result.summary.overall_notes}</p>
              </div>
            )}

            {/* Video + Rep Timeline */}
            <div className="grid lg:grid-cols-5 gap-6">
              <div className="lg:col-span-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
                <h3 className="text-sm font-medium text-slate-200">Annotated Video</h3>
                {result.annotated_video_url ? (
                  <video
                    ref={videoRef}
                    controls
                    className="w-full rounded-lg bg-black max-h-[420px]"
                    src={`${API_BASE_URL}${result.annotated_video_url}`}
                  />
                ) : (
                  <p className="text-xs text-slate-500">No annotated video available.</p>
                )}
              </div>

              <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
                <h3 className="text-sm font-medium text-slate-200">Repetition Timeline</h3>
                {result.reps.length === 0 ? (
                  <p className="text-xs text-slate-400">No repetitions detected.</p>
                ) : (
                  <div className="space-y-2 max-h-[380px] overflow-y-auto pr-1">
                    {result.reps.map((rep) => (
                      <div
                        key={`${rep.person_index}-${rep.rep_index}`}
                        onClick={() =>
                          setSelectedTarget({
                            person: rep.person_index,
                            rep: rep.rep_index,
                          })
                        }
                        className={`p-3 rounded-lg border cursor-pointer transition ${
                          selectedTarget.person === rep.person_index &&
                          selectedTarget.rep === rep.rep_index
                            ? "border-sky-500 bg-sky-500/10"
                            : "border-slate-800 bg-slate-900 hover:border-slate-700"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium">
                            Person {rep.person_index} • Rep {rep.rep_index}
                          </span>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              seekToMs(rep.bottom_ms);
                            }}
                            className="text-xs px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 flex items-center gap-1"
                          >
                            <Play className="w-3 h-3" />
                            Bottom ({(rep.bottom_ms / 1000).toFixed(2)}s)
                          </button>
                        </div>
                        <div className="mt-2 grid grid-cols-2 gap-1 text-xs text-slate-400">
                          <span>Duration: {(rep.duration_ms / 1000).toFixed(2)}s</span>
                          <span>Min Knee: {rep.min_knee_angle_deg ?? "N/A"}°</span>
                          <span>Torso: {rep.torso_angle_at_bottom_deg ?? "N/A"}°</span>
                          <span>Bar Drift: {rep.bar_drift_px ?? "N/A"} px</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Criterion Findings */}
            {result.reps.length > 0 && (
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-medium">
                    {showAllFindings
                      ? "Criterion Findings — All People & Reps"
                      : `Criterion Findings — Person ${selectedTarget.person} • Rep ${selectedTarget.rep}`}
                  </h3>
                  <button
                    type="button"
                    onClick={() => setShowAllFindings((v) => !v)}
                    className="text-xs px-3 py-1 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 text-slate-200 transition"
                  >
                    {showAllFindings ? "Filter by Selected Rep" : "Show All People & Reps"}
                  </button>
                </div>
                <div className="grid md:grid-cols-2 gap-4">
                  {repFindings.map((f) => {
                    const badge = STATUS_BADGE[f.status];
                    return (
                      <div
                        key={`${f.person_index}-${f.rep_index}-${f.criterion_id}`}
                        className="rounded-lg border border-slate-800 bg-slate-950/60 p-4 space-y-2"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h4 className="text-sm font-medium">
                              {showAllFindings && (
                                <span className="text-sky-400 mr-1.5">
                                  [P{f.person_index} R{f.rep_index}]
                                </span>
                              )}
                              {f.criterion_name}
                            </h4>
                            <span className="text-[11px] text-slate-500">
                              Ref pages: {f.source.reference_pages.join(", ") || "N/A"}
                              {f.evidence.frame_index !== null &&
                                ` • Frame ${f.evidence.frame_index}`}
                            </span>
                          </div>
                          <span
                            className={`text-xs px-2 py-0.5 rounded-full border flex items-center gap-1 shrink-0 ${badge.classes}`}
                          >
                            {badge.icon}
                            {badge.label}
                          </span>
                        </div>
                        <p className="text-xs text-slate-300">{f.explanation}</p>
                        <p className="text-xs text-sky-300/90">{f.actionable_feedback}</p>
                        <p className="text-[11px] text-slate-500 italic">{f.uncertainty}</p>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Limitations */}
            {result.summary && result.summary.limitations.length > 0 && (
              <div className="rounded-xl border border-slate-800 bg-slate-900/30 p-5 space-y-2">
                <h3 className="text-sm font-medium text-slate-300">Known Limitations</h3>
                <ul className="list-disc pl-5 text-xs text-slate-400 space-y-1">
                  {result.summary.limitations.map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
