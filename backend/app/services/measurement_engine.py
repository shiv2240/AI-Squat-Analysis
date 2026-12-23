from typing import Optional
import numpy as np

from app.schemas.analysis import FramePose, RepSummary
from app.services.rep_detector import DetectedRep


def calculate_angle_deg(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]
) -> Optional[float]:
    """Calculate 2D angle ABC in degrees at vertex B. Returns None for zero-length vectors."""
    ba = np.array([a[0] - b[0], a[1] - b[1]], dtype=np.float64)
    bc = np.array([c[0] - b[0], c[1] - b[1]], dtype=np.float64)
    norm_ba = float(np.linalg.norm(ba))
    norm_bc = float(np.linalg.norm(bc))
    if norm_ba < 1e-6 or norm_bc < 1e-6:
        return None
    cos_angle = float(np.dot(ba, bc) / (norm_ba * norm_bc))
    cos_angle = float(np.clip(cos_angle, -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_angle)))


def calculate_torso_angle_horizontal_deg(
    hip: tuple[float, float], shoulder: tuple[float, float]
) -> Optional[float]:
    """Calculate 2D torso angle relative to image horizontal in degrees (0-90)."""
    dx = abs(shoulder[0] - hip[0])
    dy = abs(hip[1] - shoulder[1])
    if dx < 1e-6 and dy < 1e-6:
        return None
    return float(np.degrees(np.arctan2(dy, dx)))


def compute_rep_measurements(rep: DetectedRep, poses: list[FramePose]) -> RepSummary:
    """Compute supported 2D measurements for a single detected repetition."""
    rep_poses = poses[rep.start_idx : rep.end_idx + 1]
    bottom_pose = poses[rep.bottom_idx]

    knee_angles: list[float] = []
    for p in rep_poses:
        hip = p.landmarks.get("hip")
        knee = p.landmarks.get("knee")
        ankle = p.landmarks.get("ankle")
        if (
            hip is not None
            and knee is not None
            and ankle is not None
            and min(hip.visibility, knee.visibility, ankle.visibility) >= 0.4
        ):
            ang = calculate_angle_deg((hip.x, hip.y), (knee.x, knee.y), (ankle.x, ankle.y))
            if ang is not None:
                knee_angles.append(ang)

    min_knee_angle = round(min(knee_angles), 1) if knee_angles else None

    b_hip = bottom_pose.landmarks.get("hip")
    b_shoulder = bottom_pose.landmarks.get("shoulder")
    b_knee = bottom_pose.landmarks.get("knee")

    torso_angle = None
    if (
        b_hip is not None
        and b_shoulder is not None
        and min(b_hip.visibility, b_shoulder.visibility) >= 0.4
    ):
        ang = calculate_torso_angle_horizontal_deg(
            (b_hip.x, b_hip.y), (b_shoulder.x, b_shoulder.y)
        )
        if ang is not None:
            torso_angle = round(ang, 1)

    hip_below_knee_px = None
    depth_confidence = 0.0
    if b_hip is not None and b_knee is not None:
        depth_confidence = round(min(b_hip.visibility, b_knee.visibility), 2)
        if depth_confidence >= 0.4:
            # Image y increases downward: positive means hip is lower than knee
            hip_below_knee_px = round(b_hip.y - b_knee.y, 1)

    bar_xs = [
        p.bar_center[0]
        for p in rep_poses
        if p.bar_center is not None and p.bar_confidence >= 0.4
    ]
    bar_drift_px = None
    if len(bar_xs) >= max(3, len(rep_poses) // 2):
        ref_x = bar_xs[0]
        bar_drift_px = round(max(abs(x - ref_x) for x in bar_xs), 1)

    return RepSummary(
        rep_index=rep.rep_index,
        start_frame=rep.start_frame,
        bottom_frame=rep.bottom_frame,
        end_frame=rep.end_frame,
        start_ms=rep.start_ms,
        bottom_ms=rep.bottom_ms,
        end_ms=rep.end_ms,
        duration_ms=rep.end_ms - rep.start_ms,
        min_knee_angle_deg=min_knee_angle,
        torso_angle_at_bottom_deg=torso_angle,
        hip_below_knee_px=hip_below_knee_px,
        depth_confidence=depth_confidence,
        bar_drift_px=bar_drift_px,
    )
