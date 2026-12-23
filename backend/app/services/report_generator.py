from io import BytesIO
from docx import Document
from fpdf import FPDF

from app.schemas.analysis import AnalysisResult


def generate_docx_report(result: AnalysisResult) -> bytes:
    doc = Document()
    doc.add_heading("AI Squat Analysis Report", level=0)
    doc.add_paragraph(f"Job ID: {result.job_id}")
    if result.video_metadata:
        m = result.video_metadata
        doc.add_paragraph(
            f"Video: {m.filename} ({m.width}x{m.height}, {m.duration_seconds}s, {m.fps} fps)"
        )

    if result.summary:
        doc.add_heading("Summary", level=1)
        s = result.summary
        doc.add_paragraph(
            f"Total Reps: {s.total_reps} | Meets Standard: {s.meets_standard_count} | "
            f"Does Not Meet: {s.does_not_meet_standard_count} | Cannot Assess: {s.cannot_assess_count}"
        )
        doc.add_paragraph(s.overall_notes)

    if result.reps:
        doc.add_heading("Repetition Measurements", level=1)
        for rep in result.reps:
            doc.add_paragraph(
                f"Rep {rep.rep_index}: Duration {rep.duration_ms / 1000:.2f}s | "
                f"Bottom @ {rep.bottom_ms / 1000:.2f}s (frame {rep.bottom_frame}) | "
                f"Min Knee Angle: {rep.min_knee_angle_deg if rep.min_knee_angle_deg is not None else 'N/A'} deg | "
                f"Torso Angle: {rep.torso_angle_at_bottom_deg if rep.torso_angle_at_bottom_deg is not None else 'N/A'} deg | "
                f"Bar Drift: {rep.bar_drift_px if rep.bar_drift_px is not None else 'N/A'} px"
            )

    if result.findings:
        doc.add_heading("Criterion Findings", level=1)
        for f in result.findings:
            doc.add_heading(
                f"Rep {f.rep_index} - {f.criterion_name} [{f.status.value}]", level=2
            )
            pages = ", ".join(str(p) for p in f.source.reference_pages) or "N/A"
            doc.add_paragraph(f"Source Reference Pages: {pages}")
            doc.add_paragraph(f"Explanation: {f.explanation}")
            doc.add_paragraph(f"Feedback: {f.actionable_feedback}")
            doc.add_paragraph(f"Caveat: {f.uncertainty}")

    if result.summary and result.summary.limitations:
        doc.add_heading("Known Limitations", level=1)
        for lim in result.summary.limitations:
            doc.add_paragraph(lim, style="List Bullet")

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _safe_text(text: str) -> str:
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_pdf_report(result: AnalysisResult) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "AI Squat Analysis Report", ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _safe_text(f"Job ID: {result.job_id}"), ln=True)
    if result.video_metadata:
        m = result.video_metadata
        pdf.cell(
            0,
            6,
            _safe_text(
                f"Video: {m.filename} ({m.width}x{m.height}, {m.duration_seconds}s, {m.fps} fps)"
            ),
            ln=True,
        )

    if result.summary:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Summary", ln=True)
        pdf.set_font("Helvetica", "", 10)
        s = result.summary
        pdf.multi_cell(
            0,
            6,
            _safe_text(
                f"Total Reps: {s.total_reps} | Meets: {s.meets_standard_count} | "
                f"Does Not Meet: {s.does_not_meet_standard_count} | Cannot Assess: {s.cannot_assess_count}\n"
                f"{s.overall_notes}"
            ),
        )

    if result.reps:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Repetition Measurements", ln=True)
        pdf.set_font("Helvetica", "", 10)
        for rep in result.reps:
            pdf.multi_cell(
                0,
                6,
                _safe_text(
                    f"Rep {rep.rep_index}: Duration {rep.duration_ms / 1000:.2f}s | "
                    f"Bottom @ {rep.bottom_ms / 1000:.2f}s (frame {rep.bottom_frame}) | "
                    f"Min Knee: {rep.min_knee_angle_deg if rep.min_knee_angle_deg is not None else 'N/A'} deg | "
                    f"Torso: {rep.torso_angle_at_bottom_deg if rep.torso_angle_at_bottom_deg is not None else 'N/A'} deg | "
                    f"Bar Drift: {rep.bar_drift_px if rep.bar_drift_px is not None else 'N/A'} px"
                ),
            )

    if result.findings:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Criterion Findings", ln=True)
        for f in result.findings:
            pdf.set_font("Helvetica", "B", 10)
            pdf.multi_cell(
                0,
                6,
                _safe_text(f"Rep {f.rep_index} - {f.criterion_name} [{f.status.value}]"),
            )
            pdf.set_font("Helvetica", "", 9)
            pages = ", ".join(str(p) for p in f.source.reference_pages) or "N/A"
            pdf.multi_cell(
                0,
                5,
                _safe_text(
                    f"Ref Pages: {pages} | {f.explanation} | Feedback: {f.actionable_feedback} | Caveat: {f.uncertainty}"
                ),
            )
            pdf.ln(1)

    if result.summary and result.summary.limitations:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Known Limitations", ln=True)
        pdf.set_font("Helvetica", "", 9)
        for lim in result.summary.limitations:
            pdf.multi_cell(0, 5, _safe_text(f"- {lim}"))

    return bytes(pdf.output())
