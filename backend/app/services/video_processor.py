from pathlib import Path
from typing import Iterator
import cv2
import numpy as np

from app.schemas.analysis import VideoMetadata

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


class VideoValidationError(ValueError):
    """Raised when an uploaded video fails validation."""


def validate_video_file(
    file_path: Path,
    max_size_mb: int = 100,
    max_duration_seconds: int = 120,
) -> VideoMetadata:
    if not file_path.exists():
        raise VideoValidationError("Uploaded file does not exist.")

    ext = file_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise VideoValidationError(
            f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    size_mb = file_path.stat().st_size / (1024 * 1024)
    if size_mb > max_size_mb:
        raise VideoValidationError(
            f"File size ({size_mb:.1f} MB) exceeds maximum allowed ({max_size_mb} MB)."
        )

    cap = cv2.VideoCapture(str(file_path))
    if not cap.isOpened():
        raise VideoValidationError("Could not open or decode video file.")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        if width <= 0 or height <= 0:
            raise VideoValidationError("Video has invalid dimensions.")
        if fps <= 0:
            fps = 30.0
        if frame_count <= 0:
            # Fallback: count frames if metadata is missing
            count = 0
            while True:
                ok, _ = cap.read()
                if not ok:
                    break
                count += 1
            frame_count = count

        if frame_count <= 1:
            raise VideoValidationError("Video contains no playable frames.")

        duration_seconds = frame_count / fps
        if duration_seconds > max_duration_seconds:
            raise VideoValidationError(
                f"Video duration ({duration_seconds:.1f}s) exceeds maximum allowed ({max_duration_seconds}s)."
            )

        if duration_seconds <= 45:
            analyzed_fps = min(fps, 15.0)
        elif duration_seconds <= 120:
            analyzed_fps = min(fps, 10.0)
        else:
            analyzed_fps = min(fps, 8.0)
        return VideoMetadata(
            filename=file_path.name,
            width=width,
            height=height,
            fps=round(fps, 2),
            frame_count=frame_count,
            duration_seconds=round(duration_seconds, 2),
            analyzed_fps=round(analyzed_fps, 2),
        )
    finally:
        cap.release()


def iter_sampled_frames(
    file_path: Path, target_fps: float = 15.0, max_width: int = 640
) -> Iterator[tuple[int, int, np.ndarray]]:
    """Yield (frame_index, timestamp_ms, bgr_frame) sampled at ~target_fps and downscaled to max_width."""
    cap = cv2.VideoCapture(str(file_path))
    if not cap.isOpened():
        raise VideoValidationError("Could not open video for frame extraction.")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if fps <= 0:
            fps = 30.0
        step = max(1, int(round(fps / target_fps)))
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
                h, w = frame.shape[:2]
                if w > max_width:
                    scale = max_width / float(w)
                    frame = cv2.resize(
                        frame,
                        (max_width, max(1, int(round(h * scale)))),
                        interpolation=cv2.INTER_AREA,
                    )
                timestamp_ms = int(round((idx / fps) * 1000))
                yield idx, timestamp_ms, frame
            idx += 1
    finally:
        cap.release()
