import json
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.analysis import CriterionStatus, FrameLandmark, FramePose, RepSummary
from app.services.assessment_engine import assess_rep, load_skill
from app.services.measurement_engine import calculate_angle_deg, calculate_torso_angle_horizontal_deg
from app.services.rep_detector import detect_reps

client = TestClient(app)


def test_calculate_angle_deg_right_angle_and_zero_vector():
    ang = calculate_angle_deg((0.0, 1.0), (0.0, 0.0), (1.0, 0.0))
    assert ang is not None
    assert abs(ang - 90.0) < 1e-4

    # Zero-length vector must return None, not raise
    assert calculate_angle_deg((1.0, 1.0), (1.0, 1.0), (2.0, 3.0)) is None


def test_torso_angle_horizontal():
    ang = calculate_torso_angle_horizontal_deg((0.0, 100.0), (100.0, 0.0))
    assert ang is not None
    assert abs(ang - 45.0) < 1e-4


def test_rep_detector_segments_synthetic_squat():
    # Simulate 2 reps of hip y moving from 100 -> 220 -> 100
    ys = (
        [100] * 4
        + [120, 150, 185, 220, 190, 150, 115, 100]
        + [100] * 4
        + [125, 160, 195, 225, 190, 145, 110, 100]
    )
    poses = []
    for i, y in enumerate(ys):
        poses.append(
            FramePose(
                frame_index=i,
                timestamp_ms=i * 150,
                landmarks={
                    "hip": FrameLandmark(x=100.0, y=float(y), visibility=0.9),
                    "ankle": FrameLandmark(x=100.0, y=350.0, visibility=0.9),
                },
            )
        )
    reps = detect_reps(poses, min_rep_duration_ms=400)
    assert len(reps) == 2
    assert reps[0].bottom_frame == 7
    assert reps[1].bottom_frame == 19


def test_skill_schema_and_assessment_cannot_assess():
    skill_path = Path(__file__).resolve().parent.parent / "skills" / "squat-analysis.skill.json"
    skill = load_skill(skill_path)
    assert skill["skill_id"] == "low_bar_squat_reference_assessment"
    assert len(skill["criteria"]) >= 10

    rep = RepSummary(
        rep_index=1,
        start_frame=0,
        bottom_frame=10,
        end_frame=20,
        start_ms=0,
        bottom_ms=1000,
        end_ms=2000,
        duration_ms=2000,
        min_knee_angle_deg=85.0,
        torso_angle_at_bottom_deg=48.0,
        hip_below_knee_px=12.5,
        depth_confidence=0.9,
        bar_drift_px=None,
    )
    poses = [
        FramePose(
            frame_index=10,
            timestamp_ms=1000,
            landmarks={"ear": FrameLandmark(x=100.0, y=50.0, visibility=0.8)},
        )
    ]
    findings = assess_rep(rep, poses, skill)
    by_id = {f.criterion_id: f for f in findings}

    assert by_id["depth"].status == CriterionStatus.MEETS_STANDARD
    assert by_id["bar_path_midfoot"].status == CriterionStatus.CANNOT_ASSESS
    assert by_id["back_tightness"].status == CriterionStatus.CANNOT_ASSESS
    assert by_id["foot_stance"].status == CriterionStatus.CANNOT_ASSESS
    assert by_id["depth"].source.reference_pages == [1]


def test_api_health_and_validation():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

    bad_upload = client.post(
        "/api/upload",
        files={"file": ("not_a_video.txt", b"hello", "text/plain")},
    )
    assert bad_upload.status_code == 400

    invalid_id = client.get("/api/analysis/nonexistent/status")
    assert invalid_id.status_code == 400

    missing = client.get("/api/analysis/abcdef123456/status")
    assert missing.status_code == 404
