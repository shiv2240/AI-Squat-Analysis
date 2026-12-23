from pathlib import Path
from typing import Optional
import cv2
import numpy as np

from app.schemas.analysis import FrameLandmark, FramePose

try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision
except ImportError:  # pragma: no cover
    mp = None
    mp_python = None
    mp_vision = None


SIDE_LANDMARKS = {
    "left": {
        "ear": 7,
        "shoulder": 11,
        "wrist": 15,
        "hip": 23,
        "knee": 25,
        "ankle": 27,
        "heel": 29,
        "foot_index": 31,
    },
    "right": {
        "ear": 8,
        "shoulder": 12,
        "wrist": 16,
        "hip": 24,
        "knee": 26,
        "ankle": 28,
        "heel": 30,
        "foot_index": 32,
    },
}

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "pose_landmarker_lite.task"


def smooth_poses(poses: list[FramePose], alpha: float = 0.45) -> list[FramePose]:
    """Exponential moving average smoothing on landmarks with confidence > 0.3."""
    if not poses:
        return poses
    prev: dict[str, FrameLandmark] = {}
    smoothed: list[FramePose] = []
    for pose in poses:
        new_lms: dict[str, FrameLandmark] = {}
        for name, lm in pose.landmarks.items():
            if name in prev and lm.visibility >= 0.3 and prev[name].visibility >= 0.3:
                nx = alpha * lm.x + (1.0 - alpha) * prev[name].x
                ny = alpha * lm.y + (1.0 - alpha) * prev[name].y
                new_lms[name] = FrameLandmark(x=nx, y=ny, visibility=lm.visibility)
            else:
                new_lms[name] = lm
            if lm.visibility >= 0.3:
                prev[name] = new_lms[name]
        smoothed.append(
            FramePose(
                frame_index=pose.frame_index,
                timestamp_ms=pose.timestamp_ms,
                landmarks=new_lms,
                bar_center=pose.bar_center,
                bar_confidence=pose.bar_confidence,
            )
        )
    return smoothed


class PoseDetector:
    """Extracts 2D side-view pose landmarks using MediaPipe PoseLandmarker."""

    def __init__(
        self,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        model_path: Path = DEFAULT_MODEL_PATH,
    ):
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence
        self._landmarker = None

        if mp is not None and mp_vision is not None and model_path.exists():
            base_options = mp_python.BaseOptions(model_asset_path=str(model_path))
            options = mp_vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=mp_vision.RunningMode.VIDEO,
                num_poses=4,
                min_pose_detection_confidence=min_detection_confidence,
                min_pose_presence_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
            self._landmarker = mp_vision.PoseLandmarker.create_from_options(options)

    def detect_frames(
        self, frames: list[tuple[int, int, np.ndarray]]
    ) -> list[FramePose]:
        if self._landmarker is None:
            return [
                FramePose(frame_index=idx, timestamp_ms=ts, landmarks={})
                for idx, ts, _ in frames
            ]

        raw_results: list[tuple[int, int, Optional[list], int, int]] = []
        left_vis_sum = 0.0
        right_vis_sum = 0.0
        last_ts = -1

        for idx, ts, bgr in frames:
            h, w = bgr.shape[:2]
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            # MediaPipe VIDEO mode requires strictly increasing timestamps
            safe_ts = max(ts, last_ts + 1)
            last_ts = safe_ts
            res = self._landmarker.detect_for_video(mp_image, safe_ts)
            pose_lms = res.pose_landmarks[0] if res.pose_landmarks else None
            raw_results.append((idx, ts, pose_lms, w, h))
            if pose_lms:
                left_vis_sum += sum(float(pose_lms[i].visibility or 0.0) for i in SIDE_LANDMARKS["left"].values())
                right_vis_sum += sum(float(pose_lms[i].visibility or 0.0) for i in SIDE_LANDMARKS["right"].values())

        chosen_side = "left" if left_vis_sum >= right_vis_sum else "right"
        mapping = SIDE_LANDMARKS[chosen_side]

        poses: list[FramePose] = []
        for idx, ts, pose_lms, w, h in raw_results:
            landmarks: dict[str, FrameLandmark] = {}
            if pose_lms:
                for name, lm_idx in mapping.items():
                    lm = pose_lms[lm_idx]
                    landmarks[name] = FrameLandmark(
                        x=float(lm.x * w),
                        y=float(lm.y * h),
                        visibility=float(lm.visibility or 0.0),
                    )
                # Also store bilateral landmarks for multi-angle (front/rear/oblique) analysis
                for side_name, side_map in SIDE_LANDMARKS.items():
                    for part, lm_idx in side_map.items():
                        lm = pose_lms[lm_idx]
                        landmarks[f"{side_name}_{part}"] = FrameLandmark(
                            x=float(lm.x * w),
                            y=float(lm.y * h),
                            visibility=float(lm.visibility or 0.0),
                        )
                nose = pose_lms[0]
                landmarks["nose"] = FrameLandmark(
                    x=float(nose.x * w),
                    y=float(nose.y * h),
                    visibility=float(nose.visibility or 0.0),
                )
            poses.append(FramePose(frame_index=idx, timestamp_ms=ts, landmarks=landmarks))

        return smooth_poses(poses)

    def detect_frames_multi(
        self, frames: list[tuple[int, int, np.ndarray]]
    ) -> dict[int, list[FramePose]]:
        """Detect up to 4 people per frame and track each person's pose sequence separately."""
        if self._landmarker is None or not frames:
            return {1: [FramePose(frame_index=idx, timestamp_ms=ts, landmarks={}) for idx, ts, _ in frames]}

        tracks_x: dict[int, float] = {}
        tracks_poses: dict[int, dict[int, FramePose]] = {}
        last_ts = -1

        for idx, ts, bgr in frames:
            h, w = bgr.shape[:2]
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            safe_ts = max(ts, last_ts + 1)
            last_ts = safe_ts
            res = self._landmarker.detect_for_video(mp_image, safe_ts)

            for pose_lms in res.pose_landmarks or []:
                left_vis = sum(float(pose_lms[i].visibility or 0.0) for i in SIDE_LANDMARKS["left"].values())
                right_vis = sum(float(pose_lms[i].visibility or 0.0) for i in SIDE_LANDMARKS["right"].values())
                chosen_side = "left" if left_vis >= right_vis else "right"
                mapping = SIDE_LANDMARKS[chosen_side]

                landmarks: dict[str, FrameLandmark] = {}
                for name, lm_idx in mapping.items():
                    lm = pose_lms[lm_idx]
                    landmarks[name] = FrameLandmark(
                        x=float(lm.x * w), y=float(lm.y * h), visibility=float(lm.visibility or 0.0)
                    )
                for side_name, side_map in SIDE_LANDMARKS.items():
                    for part, lm_idx in side_map.items():
                        lm = pose_lms[lm_idx]
                        landmarks[f"{side_name}_{part}"] = FrameLandmark(
                            x=float(lm.x * w), y=float(lm.y * h), visibility=float(lm.visibility or 0.0)
                        )
                nose = pose_lms[0]
                landmarks["nose"] = FrameLandmark(
                    x=float(nose.x * w), y=float(nose.y * h), visibility=float(nose.visibility or 0.0)
                )

                hip_x = landmarks["hip"].x if "hip" in landmarks else w / 2.0
                # Match to closest existing person track within 120px
                best_pid = None
                best_dist = 120.0
                for pid, tx in tracks_x.items():
                    dist = abs(hip_x - tx)
                    if dist < best_dist:
                        best_dist = dist
                        best_pid = pid
                if best_pid is None:
                    best_pid = len(tracks_x) + 1
                    tracks_poses[best_pid] = {}
                tracks_x[best_pid] = hip_x
                tracks_poses[best_pid][idx] = FramePose(
                    frame_index=idx, timestamp_ms=ts, landmarks=landmarks
                )

        if not tracks_poses:
            return {1: [FramePose(frame_index=idx, timestamp_ms=ts, landmarks={}) for idx, ts, _ in frames]}

        result: dict[int, list[FramePose]] = {}
        for pid, frame_map in tracks_poses.items():
            seq = [
                frame_map.get(idx, FramePose(frame_index=idx, timestamp_ms=ts, landmarks={}))
                for idx, ts, _ in frames
            ]
            result[pid] = smooth_poses(seq)
        return result

    def close(self) -> None:
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None
