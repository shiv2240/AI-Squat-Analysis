from typing import Optional
import cv2
import numpy as np

from app.schemas.analysis import FramePose


def _find_bar_candidate(
    gray: np.ndarray, shoulder_x: float, shoulder_y: float, search_radius: int = 80
) -> Optional[tuple[float, float]]:
    """Search near the shoulder for a circular barbell end-cap."""
    h, w = gray.shape[:2]
    x0 = max(0, int(shoulder_x - search_radius))
    y0 = max(0, int(shoulder_y - search_radius))
    x1 = min(w, int(shoulder_x + search_radius))
    y1 = min(h, int(shoulder_y + search_radius))
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None

    roi = cv2.GaussianBlur(gray[y0:y1, x0:x1], (5, 5), 1.2)
    circles = cv2.HoughCircles(
        roi,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=20,
        param1=60,
        param2=22,
        minRadius=6,
        maxRadius=40,
    )
    if circles is not None and len(circles[0]) > 0:
        # Pick circle closest to shoulder
        best = min(
            circles[0],
            key=lambda c: (c[0] + x0 - shoulder_x) ** 2 + (c[1] + y0 - shoulder_y) ** 2,
        )
        return float(best[0] + x0), float(best[1] + y0)
    return None


def track_barbell(
    frames: list[tuple[int, int, np.ndarray]],
    poses: list[FramePose],
    max_shoulder_dist_px: float = 140.0,
) -> list[FramePose]:
    """
    Track barbell center across frames using optical flow initialized near the shoulder.
    If visibility or tracking continuity is unreliable, leaves bar_center=None.
    """
    if not frames or len(frames) != len(poses):
        return poses

    prev_gray: Optional[np.ndarray] = None
    prev_pt: Optional[np.ndarray] = None
    lk_params = dict(
        winSize=(21, 21),
        maxLevel=3,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03),
    )

    for i, ((_, _, bgr), pose) in enumerate(zip(frames, poses)):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        shoulder = pose.landmarks.get("shoulder")
        if shoulder is None or shoulder.visibility < 0.4:
            prev_gray = gray
            prev_pt = None
            continue

        if prev_pt is None or prev_gray is None:
            cand = _find_bar_candidate(gray, shoulder.x, shoulder.y)
            if cand is not None:
                prev_pt = np.array([[[cand[0], cand[1]]]], dtype=np.float32)
                pose.bar_center = cand
                pose.bar_confidence = 0.75
        else:
            next_pt, status, err = cv2.calcOpticalFlowPyrLK(
                prev_gray, gray, prev_pt, None, **lk_params
            )
            if (
                next_pt is not None
                and status is not None
                and status[0][0] == 1
                and err is not None
                and err[0][0] < 25.0
            ):
                bx, by = float(next_pt[0][0][0]), float(next_pt[0][0][1])
                dist = float(np.hypot(bx - shoulder.x, by - shoulder.y))
                if dist <= max_shoulder_dist_px:
                    pose.bar_center = (bx, by)
                    pose.bar_confidence = max(0.4, min(0.95, 1.0 - float(err[0][0]) / 30.0))
                    prev_pt = next_pt
                else:
                    # Track drifted too far from shoulder
                    prev_pt = None
            else:
                prev_pt = None

        prev_gray = gray

    return poses
