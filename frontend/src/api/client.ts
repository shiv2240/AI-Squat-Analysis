import axios from "axios";
import type { AnalysisResult, JobStatusResponse } from "../types/analysis";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
});

export async function uploadSquatVideo(
  file: File,
  onProgress?: (pct: number) => void,
  force: boolean = false
): Promise<{ job_id: string }> {
  const form = new FormData();
  form.append("file", file);
  const res = await api.post(`/api/upload${force ? "?force=true" : ""}`, form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (evt) => {
      if (onProgress && evt.total) {
        onProgress(Math.round((evt.loaded / evt.total) * 100));
      }
    },
  });
  return res.data;
}

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  const res = await api.get(`/api/analysis/${jobId}/status`);
  return res.data;
}

export async function getAnalysisResult(jobId: string): Promise<AnalysisResult> {
  const res = await api.get(`/api/analysis/${jobId}`);
  return res.data;
}
