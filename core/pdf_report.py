"""
Downloadable PDF Report Generator (Table 1.1 Row 6 & Chapter 1 Objective 9).
Generates a clear, easy-to-read PDF report containing:
- Project Logo & Title (AI-Generated Image & Deepfake Detection System)
- Clear Real % vs Fake % Result & Verdict Type (Real Photo / Created by AI / Deepfake Face)
- Red-Marked Image showing changed/suspicious areas + Grad-CAM Heatmap + ELA Map
- Plain-English List of Where Changes Were Detected
- File & Camera Details (EXIF + Compression Warning + Metadata Notice)
- Safety & Risk Summary
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import Config
from core.forensics import METADATA_WARNING
from core.risk_engine import PROBABILISTIC_DISCLAIMER


def _safe_img(rel_path: str | None, max_w: float = 5.4 * cm, max_h: float = 4.5 * cm):
    if not rel_path:
        return None
    full = Config.STORAGE_DIR / rel_path
    if not full.exists():
        return None
    try:
        from PIL import Image as PILImage

        with PILImage.open(full) as im:
            w, h = im.size
        scale = min(max_w / max(w, 1), max_h / max(h, 1))
        return RLImage(str(full), width=w * scale, height=h * scale)
    except Exception:
        return None


def generate_pdf_report(analysis: dict[str, Any]) -> tuple[str, Path]:
    """Generate and persist a plain-English visual forensic PDF report."""
    Config.ensure_directories()
    analysis_id = analysis["analysis_id"]
    report_filename = f"Image_Check_Report_{analysis_id[:8]}.pdf"
    report_full = Config.REPORT_DIR / report_filename
    report_rel = f"reports/{report_filename}"

    doc = SimpleDocTemplate(
        str(report_full),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title=f"{Config.APP_NAME} - Report {analysis_id[:8]}",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0f172a")
    cyan = colors.HexColor("#0284c7")
    slate = colors.HexColor("#334155")
    light_bg = colors.HexColor("#f1f5f9")
    border_col = colors.HexColor("#cbd5e1")
    warn_bg = colors.HexColor("#fef3c7")
    warn_border = colors.HexColor("#d97706")
    red_bg = colors.HexColor("#fee2e2")
    red_border = colors.HexColor("#dc2626")
    green_bg = colors.HexColor("#dcfce7")
    green_border = colors.HexColor("#16a34a")

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.white,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#cbd5e1"),
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=navy,
        spaceBefore=11,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=slate,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569"),
    )

    story = []

    # 1. Header Banner with Project Logo
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    logo_path = Config.BASE_DIR / "static" / "img" / "logo.png"
    logo_flow = RLImage(str(logo_path), width=1.4 * cm, height=1.4 * cm) if logo_path.exists() else ""

    header_table = Table(
        [
            [
                logo_flow,
                [
                    Paragraph(Config.APP_NAME.upper(), title_style),
                    Paragraph(f"Image & Deepfake Check Report  |  Generated: {now_str}", subtitle_style),
                ],
            ]
        ],
        colWidths=[1.8 * cm, 15.6 * cm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), navy),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 8))

    # 2. Clear Real % vs Fake % Verdict Box
    results = analysis.get("results") or []
    primary = results[0] if results else {}
    p_details = primary.get("details") or {}
    real_pct = p_details.get("overall_real_percent", p_details.get("real_percent", 50.0))
    fake_pct = p_details.get("overall_fake_percent", p_details.get("fake_percent", 50.0))
    verdict_cat = p_details.get("verdict_category", primary.get("label", "Completed"))
    verdict_exp = p_details.get("verdict_explanation", "Check completed.")
    is_flagged = verdict_cat != "Real Photo" and ("AI" in verdict_cat or "Deepfake" in verdict_cat)

    verdict_box = Table(
        [
            [
                Paragraph(
                    f"<b>FINAL RESULT: {verdict_cat.upper()}</b><br/>"
                    f"<b>Real Score:</b> {real_pct}% Real &nbsp;&nbsp;|&nbsp;&nbsp; <b>Fake / Altered Score:</b> {fake_pct}% Fake<br/>"
                    f"{verdict_exp}",
                    body_style,
                )
            ]
        ],
        colWidths=[17.4 * cm],
    )
    verdict_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), red_bg if is_flagged else green_bg),
                ("BOX", (0, 0), (-1, -1), 1.0, red_border if is_flagged else green_border),
                ("PADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(verdict_box)
    story.append(Spacer(1, 7))

    # Disclaimer Box
    disc_table = Table(
        [[Paragraph(f"<b>IMPORTANT NOTE:</b> {PROBABILISTIC_DISCLAIMER}", small_style)]],
        colWidths=[17.4 * cm],
    )
    disc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), warn_bg),
                ("BOX", (0, 0), (-1, -1), 0.7, warn_border),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disc_table)

    # 3. File Summary
    forensics = analysis.get("forensics") or {}
    story.append(Paragraph("1. Picture & Check Information", h2_style))
    meta_rows = [
        ["Report ID", analysis_id[:16], "Checked By", analysis.get("user_email", "N/A")],
        ["File Name", analysis.get("file_name", "N/A"), "File Type", forensics.get("file_type", "N/A")],
        ["File Size", f"{round(analysis.get('file_size', 0) / 1024, 1)} KB", "Image Size", forensics.get("resolution", "N/A")],
        ["SHA-256 Hash", Paragraph(forensics.get("sha256_hash", "N/A"), small_style), "Scan Speed", f"{analysis.get('inference_ms', 0)} ms"],
    ]
    t_meta = Table(meta_rows, colWidths=[2.8 * cm, 6.4 * cm, 2.8 * cm, 5.4 * cm])
    t_meta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), light_bg),
                ("BACKGROUND", (2, 0), (2, -1), light_bg),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.3),
                ("TEXTCOLOR", (0, 0), (-1, -1), slate),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_meta)

    # 4. Detection Breakdown Table
    story.append(Paragraph("2. Detailed Real vs Fake Breakdown", h2_style))
    res_rows = [["Check Type", "Result", "Real %", "Fake %", "Model Used"]]
    for r in results:
        d = r.get("details") or {}
        dtype_label = {
            "ai_generated": "AI-Generated Image Check",
            "deepfake": "Face Deepfake Check",
            "video_deepfake": "Video Deepfake Check",
        }.get(r.get("detection_type", ""), r.get("detection_type", ""))
        rp = d.get("real_percent", round((1.0 - float(r.get("confidence", 0.5))) * 100, 1))
        fp = d.get("fake_percent", round(float(r.get("confidence", 0.5)) * 100, 1))
        res_rows.append([dtype_label, r.get("label", ""), f"{rp}%", f"{fp}%", f"{r.get('model_name', '')} {r.get('model_version', '')}"])

    t_res = Table(res_rows, colWidths=[4.2 * cm, 3.6 * cm, 1.8 * cm, 1.8 * cm, 6.0 * cm])
    t_res.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), cyan),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_res)

    # 5. Visual Proof: Original, Red-Marked Changed Regions, and Grad-CAM Heatmap
    story.append(Paragraph("3. Visual Proof — Where Changes Were Found (Marked in Red)", h2_style))
    if analysis.get("media_type") == "image":
        orig_img = _safe_img(analysis.get("storage_path"))
        red_img = _safe_img(p_details.get("red_mark_path"))
        hm_img = _safe_img(primary.get("heatmap_path"))

        img_cells = []
        cap_cells = []
        if orig_img:
            img_cells.append(orig_img)
            cap_cells.append(Paragraph("<b>Original Uploaded Picture</b>", small_style))
        if red_img:
            img_cells.append(red_img)
            cap_cells.append(Paragraph("<b>Changed Areas Marked in Red</b>", small_style))
        if hm_img:
            img_cells.append(hm_img)
            cap_cells.append(Paragraph("<b>Grad-CAM Heat Map</b>", small_style))

        if img_cells:
            col_w = 17.4 * cm / len(img_cells)
            t_vis = Table([img_cells, cap_cells], colWidths=[col_w] * len(img_cells))
            t_vis.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("BOX", (0, 0), (-1, -1), 0.5, border_col),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(t_vis)

        marked_regions = p_details.get("marked_regions") or []
        if marked_regions:
            story.append(Spacer(1, 5))
            story.append(Paragraph("<b>Areas Marked in Red on This Picture:</b>", body_style))
            for idx, mr in enumerate(marked_regions, 1):
                story.append(
                    Paragraph(
                        f"{idx}. <b>{mr.get('region')}</b> — {mr.get('type')} (Signal strength: {mr.get('score_percent')}%)",
                        small_style,
                    )
                )

    # 6. Camera & File Details (Forensics)
    story.append(Paragraph("4. Camera Information & File Checks", h2_style))
    comp = forensics.get("compression_indicators") or {}
    exif = forensics.get("exif_metadata") or {}
    f_rows = [
        ["Check Item", "Finding"],
        ["Camera Details (EXIF)", "Found" if exif.get("has_exif") else "Missing (Often missing in AI images or social media downloads)"],
        ["Camera Brand / Model", f"{exif.get('camera_make') or 'None'} / {exif.get('camera_model') or 'None'}"],
        ["AI Tool Tags in File", ", ".join(exif.get("ai_signature_matches", [])) or "None found"],
        ["Image Compression Level", str(comp.get("compression_level", "Standard"))],
        ["Heavy Compression Warning", "Yes — heavy compression can reduce accuracy" if comp.get("heavy_compression_warning") else "No"],
    ]
    t_for = Table(f_rows, colWidths=[5.6 * cm, 11.8 * cm])
    t_for.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t_for)
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<i>{METADATA_WARNING}</i>", small_style))

    # 7. Safety & Risk Warnings
    story.append(Paragraph("5. Safety & Misuse Risk Information", h2_style))
    risk_info = {}
    for r in results:
        if r.get("risk_categories"):
            risk_info = r["risk_categories"]
            break

    if risk_info:
        story.append(
            Paragraph(
                f"<b>Overall Risk Level:</b> {risk_info.get('risk_level', 'Low')} "
                f"({risk_info.get('risk_score', 0)} / 100)",
                body_style,
            )
        )
        story.append(Spacer(1, 4))
        rk_rows = [["Possible Risk", "Level", "Explanation"]]
        for cat in risk_info.get("categories", []):
            rk_rows.append(
                [
                    cat.get("name", ""),
                    f"{cat.get('severity', '')} ({cat.get('score', 0)}%)",
                    Paragraph(cat.get("description", ""), small_style),
                ]
            )
        t_rk = Table(rk_rows, colWidths=[4.5 * cm, 2.7 * cm, 10.2 * cm])
        t_rk.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), navy),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.1),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t_rk)

    doc.build(story)
    return report_rel, report_full
