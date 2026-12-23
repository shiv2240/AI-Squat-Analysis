from pathlib import Path
import cv2
import numpy as np

from app.schemas.analysis import FramePose, RepSummary

SKELETON_EDGES = [
    ("ear", "shoulder"),
    ("shoulder", "wrist"),
    ("shoulder", "hip"),
    ("hip", "knee"),
    ("knee", "ankle"),
    ("ankle", "heel"),
    ("heel", "foot_index"),
    ("ankle", "foot_index"),
]


def render_annotated_video(
    frames: list[tuple[int, int, np.ndarray]],
    poses: list[FramePose],
    reps: list[RepSummary],
    output_path: Path,
    fps: float = 15.0,
) -> Path:
    """Render pose landmarks, skeleton, bar path, and rep phase onto an output MP4."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not frames:
        raise ValueError("No frames to annotate.")

    h, w = frames[0][2].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*"VP80")
    writer = cv2.VideoWriter(str(output_path), fourcc, max(1.0, fps), (w, h))

    bar_trail: list[tuple[int, int]] = []
    bottom_frames = {r.bottom_frame: r.rep_index for r in reps}

    try:
        for (frame_idx, ts_ms, bgr), pose in zip(frames, poses):
            canvas = bgr.copy()

            # Draw skeleton edges
            for a_name, b_name in SKELETON_EDGES:
                a = pose.landmarks.get(a_name)
                b = pose.landmarks.get(b_name)
                if a and b and a.visibility >= 0.4 and b.visibility >= 0.4:
                    cv2.line(
                        canvas,
                        (int(a.x), int(a.y)),
                        (int(b.x), int(b.y)),
                        (56, 189, 248),
                        2,
                    )

            # Draw landmarks
            for name, lm in pose.landmarks.items():
                if lm.visibility >= 0.4:
                    color = (34, 197, 94) if name in ("hip", "knee", "ankle") else (250, 204, 21)
                    cv2.circle(canvas, (int(lm.x), int(lm.y)), 5, color, -1)

            # Draw barbell path
            if pose.bar_center is not None and pose.bar_confidence >= 0.4:
                pt = (int(pose.bar_center[0]), int(pose.bar_center[1]))
                bar_trail.append(pt)
                cv2.circle(canvas, pt, 7, (244, 63, 94), 2)

            if len(bar_trail) >= 2:
                for i in range(1, len(bar_trail)):
                    cv2.line(canvas, bar_trail[i - 1], bar_trail[i], (244, 63, 94), 2)

            # HUD overlay
            hud = f"Frame {frame_idx} | {ts_ms / 1000:.2f}s"
            if frame_idx in bottom_frames:
                hud += f" | REP {bottom_frames[frame_idx]} BOTTOM"
                cv2.rectangle(canvas, (8, 8), (w - 8, h - 8), (34, 197, 94), 3)

            cv2.rectangle(canvas, (10, 10), (420, 42), (15, 23, 42), -1)
            cv2.putText(
                canvas,
                hud,
                (18, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (248, 250, 252),
                1,
                cv2.LINE_AA,
            )

            writer.write(canvas)
    finally:
        writer.release()

    return output_path
