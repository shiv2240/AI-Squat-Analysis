import json
from pathlib import Path
from typing import Any

from app.schemas.analysis import (
    CriterionFinding,
    CriterionStatus,
    EvidenceType,
    FindingEvidence,
    FramePose,
    RepSummary,
    SourceReference,
)


def load_skill(skill_path: Path) -> dict[str, Any]:
    with skill_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _source_ref(criterion: dict[str, Any]) -> SourceReference:
    pages = criterion.get("reference_pages", [])
    return SourceReference(
        reference_page=pages[0] if pages else None,
        reference_pages=pages,
        section=criterion.get("name", criterion.get("id", "")),
    )


def detect_camera_angle(poses: list[FramePose]) -> str:
    """
    Classify camera angle from bilateral shoulder width vs torso height:
    returns 'side', 'oblique', 'front', or 'rear'.
    """
    ratios: list[float] = []
    nose_vis: list[float] = []
    for p in poses:
        ls = p.landmarks.get("left_shoulder")
        rs = p.landmarks.get("right_shoulder")
        lh = p.landmarks.get("left_hip")
        rh = p.landmarks.get("right_hip")
        nose = p.landmarks.get("nose")
        if ls and rs and lh and rh and min(ls.visibility, rs.visibility, lh.visibility, rh.visibility) >= 0.4:
            sh_w = abs(ls.x - rs.x)
            torso_h = max(1.0, abs(((ls.y + rs.y) / 2.0) - ((lh.y + rh.y) / 2.0)))
            ratios.append(sh_w / torso_h)
            if nose:
                nose_vis.append(nose.visibility)

    if not ratios:
        return "side"
    avg_ratio = sum(ratios) / len(ratios)
    if avg_ratio < 0.35:
        return "side"
    if avg_ratio < 0.48:
        return "oblique"
    avg_nose = sum(nose_vis) / len(nose_vis) if nose_vis else 0.5
    return "front" if avg_nose >= 0.5 else "rear"


def assess_rep(
    rep: RepSummary,
    poses: list[FramePose],
    skill: dict[str, Any],
) -> list[CriterionFinding]:
    """Deterministically assess all skill criteria for a single repetition across any camera angle."""
    findings: list[CriterionFinding] = []
    bottom_pose = next((p for p in poses if p.frame_index == rep.bottom_frame), None)
    camera_angle = detect_camera_angle(poses)

    for criterion in skill.get("criteria", []):
        cid = criterion["id"]
        cname = criterion["name"]
        src = _source_ref(criterion)
        caveat = criterion.get(
            "caveat",
            "2D side-view estimate; not a full 3D biomechanical measurement.",
        )

        if cid == "depth":
            if rep.hip_below_knee_px is not None and rep.depth_confidence >= 0.5:
                meets = rep.hip_below_knee_px >= 0.0
                status = (
                    CriterionStatus.MEETS_STANDARD
                    if meets
                    else CriterionStatus.DOES_NOT_MEET_STANDARD
                )
                expl = (
                    f"At the bottom position (frame {rep.bottom_frame}), the hip landmark "
                    f"is {abs(rep.hip_below_knee_px):.1f} px "
                    f"{'below' if meets else 'above'} the knee landmark."
                )
                fb = (
                    "Depth meets the parallel/below-parallel standard."
                    if meets
                    else "Descend slightly deeper so the hip crease passes below the top of the knee."
                )
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"hip_below_knee_px": rep.hip_below_knee_px},
                    confidence=rep.depth_confidence,
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Hip or knee landmark confidence at the bottom position is insufficient."
                fb = "Ensure a clear, unobstructed side view of the hip and knee."
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.UNAVAILABLE,
                    confidence=rep.depth_confidence,
                )

        elif cid == "back_angle":
            if rep.torso_angle_at_bottom_deg is not None:
                status = CriterionStatus.MEETS_STANDARD
                expl = (
                    f"Estimated 2D torso angle relative to horizontal at the bottom is "
                    f"{rep.torso_angle_at_bottom_deg:.1f}°."
                )
                fb = "Maintain a consistent torso angle appropriate for low-bar balance over midfoot."
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"torso_angle_deg": rep.torso_angle_at_bottom_deg},
                    confidence=0.75,
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Shoulder or hip landmark is occluded or unreliable at the bottom frame."
                fb = "Keep shoulder and hip clearly visible from the side."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "knee_angle":
            if rep.min_knee_angle_deg is not None:
                status = CriterionStatus.MEETS_STANDARD
                expl = f"Minimum 2D hip-knee-ankle angle during the rep is {rep.min_knee_angle_deg:.1f}°."
                fb = "Knee flexion was tracked throughout the repetition."
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"min_knee_angle_deg": rep.min_knee_angle_deg},
                    confidence=0.75,
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Hip, knee, or ankle landmarks were not reliably visible."
                fb = "Ensure full lower-body visibility from hip to ankle."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "bar_path_midfoot":
            if rep.bar_drift_px is not None:
                meets = rep.bar_drift_px <= 45.0
                status = (
                    CriterionStatus.MEETS_STANDARD
                    if meets
                    else CriterionStatus.DOES_NOT_MEET_STANDARD
                )
                expl = f"Estimated horizontal barbell drift during the rep is {rep.bar_drift_px:.1f} px."
                fb = (
                    "Barbell path remained relatively vertical."
                    if meets
                    else "Keep the barbell path closer to a vertical line over the midfoot."
                )
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"bar_drift_px": rep.bar_drift_px},
                    confidence=0.65,
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Barbell end-cap could not be reliably tracked across this repetition."
                fb = "Use clear side lighting and keep the barbell sleeve unobstructed."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "hip_drive_ascent":
            if rep.end_ms > rep.bottom_ms and rep.torso_angle_at_bottom_deg is not None:
                status = CriterionStatus.MEETS_STANDARD
                expl = (
                    f"Ascent phase segmented from {rep.bottom_ms} ms to {rep.end_ms} ms "
                    f"with hip and shoulder trajectories tracked."
                )
                fb = "Drive hips upward out of the bottom while maintaining torso angle."
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"ascent_duration_ms": rep.end_ms - rep.bottom_ms},
                    confidence=0.7,
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Ascent phase or hip/shoulder trajectory could not be reliably segmented."
                fb = "Ensure full side-view visibility throughout ascent."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "eye_gaze":
            ear = bottom_pose.landmarks.get("ear") if bottom_pose else None
            if ear is not None and ear.visibility >= 0.5:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Head landmark is visible, but exact eye gaze target cannot be measured from a 2D side view."
                fb = "Look at a point on the floor several feet in front of you."
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.UNAVAILABLE,
                    confidence=round(ear.visibility, 2),
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = "Face/eye region is not resolvable in this side-view recording."
                fb = "Keep head neutral and gaze directed toward the floor ahead."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "knee_tracking" and camera_angle in ("front", "rear", "oblique") and bottom_pose:
            lk = bottom_pose.landmarks.get("left_knee")
            rk = bottom_pose.landmarks.get("right_knee")
            la = bottom_pose.landmarks.get("left_ankle")
            ra = bottom_pose.landmarks.get("right_ankle")
            if lk and rk and la and ra and min(lk.visibility, rk.visibility, la.visibility, ra.visibility) >= 0.4:
                knee_span = abs(lk.x - rk.x)
                ankle_span = max(1.0, abs(la.x - ra.x))
                ratio = round(knee_span / ankle_span, 2)
                meets = ratio >= 0.85
                status = CriterionStatus.MEETS_STANDARD if meets else CriterionStatus.DOES_NOT_MEET_STANDARD
                expl = f"Detected {camera_angle} view: knee-to-ankle span ratio at bottom is {ratio:.2f}."
                fb = (
                    "Knees track well in line with feet."
                    if meets
                    else "Push knees outward in line with toes to avoid inward collapse."
                )
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"knee_to_ankle_span_ratio": ratio, "camera_angle": camera_angle},
                    confidence=round(min(lk.visibility, rk.visibility, la.visibility, ra.visibility), 2),
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = f"Detected {camera_angle} view, but bilateral knee/ankle landmarks are occluded."
                fb = "Ensure both knees and ankles are clearly visible."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        elif cid == "foot_stance" and camera_angle in ("front", "rear", "oblique") and bottom_pose:
            la = bottom_pose.landmarks.get("left_ankle")
            ra = bottom_pose.landmarks.get("right_ankle")
            lh = bottom_pose.landmarks.get("left_hip")
            rh = bottom_pose.landmarks.get("right_hip")
            if la and ra and lh and rh and min(la.visibility, ra.visibility, lh.visibility, rh.visibility) >= 0.4:
                stance_w = abs(la.x - ra.x)
                hip_w = max(1.0, abs(lh.x - rh.x))
                ratio = round(stance_w / hip_w, 2)
                meets = 0.8 <= ratio <= 1.8
                status = CriterionStatus.MEETS_STANDARD if meets else CriterionStatus.DOES_NOT_MEET_STANDARD
                expl = f"Detected {camera_angle} view: stance-to-hip width ratio is {ratio:.2f}."
                fb = (
                    "Stance width is within a moderate range."
                    if meets
                    else "Adjust stance width closer to shoulder/hip width."
                )
                ev = FindingEvidence(
                    timestamp_ms=rep.bottom_ms,
                    frame_index=rep.bottom_frame,
                    type=EvidenceType.ESTIMATED,
                    measurements={"stance_to_hip_ratio": ratio, "camera_angle": camera_angle},
                    confidence=round(min(la.visibility, ra.visibility, lh.visibility, rh.visibility), 2),
                )
            else:
                status = CriterionStatus.CANNOT_ASSESS
                expl = f"Detected {camera_angle} view, but both feet/hips are not clearly visible."
                fb = "Ensure both feet and hips are unobstructed."
                ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        else:
            # Criteria not supported by the detected camera angle or 2D video
            status = CriterionStatus.CANNOT_ASSESS
            expl = (
                f"{cname} cannot be reliably assessed from this {camera_angle}-view 2D video "
                f"({criterion.get('side_view_assessability', 'limited')})."
            )
            fb = "This criterion requires a different camera angle or direct observation."
            ev = FindingEvidence(type=EvidenceType.UNAVAILABLE, confidence=0.0)

        findings.append(
            CriterionFinding(
                person_index=rep.person_index,
                rep_index=rep.rep_index,
                criterion_id=cid,
                criterion_name=cname,
                status=status,
                source=src,
                evidence=ev,
                explanation=expl,
                actionable_feedback=fb,
                uncertainty=caveat,
            )
        )

    return findings
