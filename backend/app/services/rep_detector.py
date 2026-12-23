from dataclasses import dataclass
from typing import Optional

from app.schemas.analysis import FramePose


@dataclass
class DetectedRep:
    rep_index: int
    start_idx: int
    bottom_idx: int
    end_idx: int
    start_frame: int
    bottom_frame: int
    end_frame: int
    start_ms: int
    bottom_ms: int
    end_ms: int


def detect_reps(
    poses: list[FramePose],
    min_rep_duration_ms: int = 600,
    min_displacement_ratio: float = 0.12,
) -> list[DetectedRep]:
    """
    Segment squat repetitions from smoothed hip vertical trajectory.
    Image y increases downward, so standing has smaller y and bottom has larger y.
    Uses hysteresis state machine: STANDING -> DESCENDING -> ASCENDING -> STANDING.
    """
    valid_indices: list[int] = []
    hip_ys: list[float] = []
    heights: list[float] = []

    for i, p in enumerate(poses):
        hip = p.landmarks.get("hip")
        ankle = p.landmarks.get("ankle")
        if hip is not None and hip.visibility >= 0.35:
            valid_indices.append(i)
            hip_ys.append(hip.y)
            if ankle is not None and ankle.visibility >= 0.35:
                heights.append(abs(ankle.y - hip.y))

    if len(valid_indices) < 6:
        return []

    standing_y = float(min(hip_ys))
    max_y = float(max(hip_ys))
    total_range = max_y - standing_y

    ref_height = float(sum(heights) / len(heights)) if heights else total_range * 2.0
    if ref_height <= 1e-3 or total_range < ref_height * min_displacement_ratio:
        return []

    descend_thresh = standing_y + total_range * 0.22
    ascend_thresh = standing_y + total_range * 0.18

    state = "STANDING"
    rep_start_pos = 0
    bottom_pos = 0
    bottom_y = standing_y
    reps: list[DetectedRep] = []

    for pos, pose_idx in enumerate(valid_indices):
        y = hip_ys[pos]
        if state == "STANDING":
            if y > descend_thresh:
                state = "DESCENDING"
                rep_start_pos = max(0, pos - 1)
                bottom_pos = pos
                bottom_y = y
        elif state == "DESCENDING":
            if y > bottom_y:
                bottom_y = y
                bottom_pos = pos
            elif y < bottom_y - total_range * 0.12:
                state = "ASCENDING"
        elif state == "ASCENDING":
            if y > bottom_y:
                # Re-descended before finishing
                bottom_y = y
                bottom_pos = pos
                state = "DESCENDING"
            elif y <= ascend_thresh:
                start_i = valid_indices[rep_start_pos]
                bot_i = valid_indices[bottom_pos]
                end_i = pose_idx
                dur_ms = poses[end_i].timestamp_ms - poses[start_i].timestamp_ms
                amp = bottom_y - min(hip_ys[rep_start_pos], y)
                if dur_ms >= min_rep_duration_ms and amp >= ref_height * min_displacement_ratio:
                    reps.append(
                        DetectedRep(
                            rep_index=len(reps) + 1,
                            start_idx=start_i,
                            bottom_idx=bot_i,
                            end_idx=end_i,
                            start_frame=poses[start_i].frame_index,
                            bottom_frame=poses[bot_i].frame_index,
                            end_frame=poses[end_i].frame_index,
                            start_ms=poses[start_i].timestamp_ms,
                            bottom_ms=poses[bot_i].timestamp_ms,
                            end_ms=poses[end_i].timestamp_ms,
                        )
                    )
                state = "STANDING"

    return reps
