import json
from app.ai.gemini_client import get_gemini_client
from app.config import settings
from app.schemas.analysis import CriterionFinding, RepSummary


def generate_plain_language_summary(
    reps: list[RepSummary],
    findings: list[CriterionFinding],
) -> tuple[str, bool]:
    """
    Use Gemini (if configured) to produce a concise, evidence-grounded summary.
    Never alters deterministic statuses or invents measurements.
    """
    if not reps:
        return (
            "No complete squat repetitions were detected in this video. "
            "Ensure a clear side-view recording with full-body visibility.",
            False,
        )

    meets = sum(1 for f in findings if f.status.value == "meets_standard")
    fails = sum(1 for f in findings if f.status.value == "does_not_meet_standard")
    cannot = sum(1 for f in findings if f.status.value == "cannot_assess")

    deterministic_summary = (
        f"Detected {len(reps)} repetition(s). Across {len(findings)} criterion checks: "
        f"{meets} met standard, {fails} did not meet standard, and {cannot} could not be assessed "
        f"from a 2D side-view recording."
    )

    client = get_gemini_client()
    if client is None:
        return deterministic_summary, False

    compact_payload = {
        "total_reps": len(reps),
        "reps": [
            {
                "rep_index": r.rep_index,
                "duration_ms": r.duration_ms,
                "min_knee_angle_deg": r.min_knee_angle_deg,
                "torso_angle_at_bottom_deg": r.torso_angle_at_bottom_deg,
                "hip_below_knee_px": r.hip_below_knee_px,
            }
            for r in reps
        ],
        "findings": [
            {
                "rep_index": f.rep_index,
                "criterion": f.criterion_name,
                "status": f.status.value,
                "explanation": f.explanation,
                "source_pages": f.source.reference_pages,
            }
            for f in findings
            if f.status.value != "cannot_assess"
        ],
    }

    prompt = (
        "You are a technical squat-analysis assistant. Summarize ONLY the validated "
        "measurements and deterministic statuses below in 2-3 clear, neutral sentences. "
        "Do NOT invent any numbers, do NOT change any status, and do NOT give medical advice.\n\n"
        f"{json.dumps(compact_payload)}"
    )

    try:
        resp = client.models.generate_content(
            model=settings.gemini_model or "gemini-2.5-flash",
            contents=prompt,
        )
        text = (resp.text or "").strip()
        if text:
            return text, True
    except Exception:
        pass

    return deterministic_summary, False
