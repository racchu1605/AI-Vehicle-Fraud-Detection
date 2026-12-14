import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import BASE_DIR
from app.db.database import utc_now_iso
from app.services.verification_service import get_verification_by_id, list_verifications

NAVY_DARK = colors.HexColor("#0A1628")
NAVY_MID = colors.HexColor("#132A4E")
SLATE_LIGHT = colors.HexColor("#F1F5F9")
BORDER_COLOR = colors.HexColor("#CBD5E1")


def _status_color(status: str) -> colors.Color:
    mapping = {
        "VERIFIED": colors.HexColor("#059669"),
        "SUSPICIOUS": colors.HexColor("#D97706"),
        "FRAUD ALERT": colors.HexColor("#DC2626"),
        "UNKNOWN": colors.HexColor("#475569"),
        "MANUAL REVIEW": colors.HexColor("#4F46E5"),
    }
    return mapping.get(status, NAVY_MID)


def generate_csv_bytes(status_filter: Optional[str] = None) -> bytes:
    data = list_verifications(status=status_filter, limit=2000, offset=0)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Transaction ID",
            "Detected Plate",
            "Corrected Plate",
            "Final Plate",
            "Status",
            "OCR Confidence",
            "Detection Confidence",
            "AI Engine",
            "OCR Engine",
            "Checkpoint",
            "Observed Type",
            "Observed Colour",
            "Blockchain Block Index",
            "Blockchain SHA-256 Hash",
            "Reasons",
            "Checked By",
            "Timestamp (UTC)",
        ]
    )
    for item in data["items"]:
        writer.writerow(
            [
                item["transaction_id"],
                item["detected_plate"],
                item.get("corrected_plate") or "",
                item["final_plate"],
                item["status"],
                f"{item['ocr_confidence']:.4f}",
                f"{item['detection_confidence']:.4f}",
                item["ai_engine"],
                item["ocr_engine"],
                item["checkpoint_name"],
                item.get("observed_vehicle_type") or "",
                item.get("observed_colour") or "",
                item.get("block_index") if item.get("block_index") is not None else "",
                item.get("block_hash") or "",
                " | ".join(item.get("reasons", [])),
                item["checked_by"],
                item["created_at"],
            ]
        )
    return output.getvalue().encode("utf-8-sig")


def generate_individual_pdf_bytes(transaction_id: str) -> bytes:
    record = get_verification_by_id(transaction_id)
    if not record:
        raise ValueError(f"Transaction '{transaction_id}' not found.")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleNavy",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.white,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SubtitleLight",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#CBD5E1"),
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=NAVY_DARK,
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "BodySmall",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )

    elements: List[Any] = []

    # Header banner
    banner_table = Table(
        [
            [Paragraph("SMART TRAFFIC MANAGEMENT & ANPR VERIFICATION REPORT", title_style)],
            [Paragraph(f"Transaction ID: {record['transaction_id']}  |  Generated: {utc_now_iso()}", subtitle_style)],
        ],
        colWidths=[178 * mm],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY_DARK),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, 1), (0, 1), 10),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 8))

    # Status summary strip
    st_color = _status_color(record["status"])
    status_table = Table(
        [
            [
                Paragraph(f"<b>Registration:</b> {record['final_plate']}", body_style),
                Paragraph(f"<b>Classification:</b> <font color='white'><b> {record['status']} </b></font>", body_style),
                Paragraph(f"<b>OCR Confidence:</b> {record['ocr_confidence']:.1%}", body_style),
            ]
        ],
        colWidths=[62 * mm, 64 * mm, 52 * mm],
    )
    status_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), SLATE_LIGHT),
                ("BACKGROUND", (1, 0), (1, 0), st_color),
                ("BACKGROUND", (2, 0), (2, 0), SLATE_LIGHT),
                ("TEXTCOLOR", (1, 0), (1, 0), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(status_table)

    # Verification details table
    elements.append(Paragraph("1. Detection & Verification Metadata", section_style))
    meta_rows = [
        ["Detected Plate (OCR)", record["detected_plate"], "Corrected Plate", record.get("corrected_plate") or "N/A"],
        ["AI Detection Engine", record["ai_engine"], "OCR Engine", record["ocr_engine"]],
        ["Detection Confidence", f"{record['detection_confidence']:.1%}", "Mode", record["detection_mode"]],
        ["Checkpoint", record["checkpoint_name"], "Checked By", record["checked_by"]],
        ["Observed Vehicle Type", record.get("observed_vehicle_type") or "Not specified", "Observed Colour", record.get("observed_colour") or "Not specified"],
        ["Timestamp (UTC)", record["created_at"], "Block Index", f"#{record.get('block_index', 'N/A')}"],
    ]
    meta_table = Table(meta_rows, colWidths=[38 * mm, 51 * mm, 38 * mm, 51 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SLATE_LIGHT),
                ("BACKGROUND", (2, 0), (2, -1), SLATE_LIGHT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(meta_table)

    # Matched DB Record
    elements.append(Paragraph("2. Local Sample Vehicle Registry Match", section_style))
    mv = record.get("matched_vehicle")
    if mv:
        db_rows = [
            ["Registration No.", mv["registration_number"], "Status", mv["registration_status"]],
            ["Manufacturer", mv["manufacturer"], "Model", mv["vehicle_model"]],
            ["Vehicle Type", mv["vehicle_type"], "Colour", mv["colour"]],
            ["Fuel Type", mv["fuel_type"], "RTO (Sample)", mv["rto_location"]],
        ]
        db_table = Table(db_rows, colWidths=[38 * mm, 51 * mm, 38 * mm, 51 * mm])
        db_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), SLATE_LIGHT),
                    ("BACKGROUND", (2, 0), (2, -1), SLATE_LIGHT),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(db_table)
    else:
        elements.append(Paragraph("No matching record found in local fictional SQLite vehicle database.", body_style))

    # Reasons
    elements.append(Paragraph("3. Fraud & Compliance Evaluation Reasons", section_style))
    for idx, reason in enumerate(record.get("reasons", []), start=1):
        elements.append(Paragraph(f"{idx}. {reason}", body_style))

    # Images if present
    img_cells: List[Any] = []
    for rel_key, label in [("annotated_image_path", "Annotated Detection"), ("cropped_plate_path", "Cropped Number Plate")]:
        rel = record.get(rel_key)
        if rel:
            disk_path = BASE_DIR / "data" / rel.replace("/media/", "")
            if disk_path.exists():
                try:
                    img_cells.append([Paragraph(f"<b>{label}</b>", body_style), RLImage(str(disk_path), width=78 * mm, height=46 * mm, kind="proportional")])
                except Exception:
                    pass
    if img_cells:
        elements.append(Paragraph("4. Visual Evidence", section_style))
        for label_p, rl_img in img_cells:
            elements.append(label_p)
            elements.append(rl_img)
            elements.append(Spacer(1, 4))

    # Blockchain proof
    elements.append(Paragraph("5. Blockchain Integrity Proof (SHA-256 Ledger)", section_style))
    bc_table = Table(
        [
            ["Block Index", f"#{record.get('block_index', 'N/A')}"],
            ["Block SHA-256 Hash", record.get("block_hash") or "N/A"],
        ],
        colWidths=[42 * mm, 136 * mm],
    )
    bc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SLATE_LIGHT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(bc_table)
    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "<i>Disclaimer: This report is generated by an academic software prototype using a local fictional SQLite vehicle dataset. "
            "It does not access live government VAHAN or RTO databases.</i>",
            ParagraphStyle("Disclaimer", parent=body_style, fontSize=7.5, textColor=colors.HexColor("#64748B")),
        )
    )

    doc.build(elements)
    return buffer.getvalue()


def generate_summary_pdf_bytes(status_filter: Optional[str] = None) -> bytes:
    data = list_verifications(status=status_filter, limit=150, offset=0)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("SumTitle", parent=styles["Heading1"], fontSize=14, textColor=colors.white)
    sub_style = ParagraphStyle("SumSub", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#CBD5E1"))
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=7.5, leading=10)

    elements: List[Any] = []
    header = Table(
        [
            [Paragraph("SMART TRAFFIC MANAGEMENT - AUDIT & FRAUD SUMMARY REPORT", title_style)],
            [Paragraph(f"Filter: {status_filter or 'ALL'}  |  Records: {len(data['items'])}  |  Generated: {utc_now_iso()}", sub_style)],
        ],
        colWidths=[186 * mm],
    )
    header.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY_DARK),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(header)
    elements.append(Spacer(1, 8))

    rows = [["Txn ID", "Plate", "Status", "OCR", "Checkpoint", "Block #", "Primary Reason"]]
    for item in data["items"]:
        first_reason = item["reasons"][0] if item.get("reasons") else "-"
        rows.append(
            [
                Paragraph(item["transaction_id"], cell_style),
                Paragraph(f"<b>{item['final_plate']}</b>", cell_style),
                Paragraph(item["status"], cell_style),
                Paragraph(f"{item['ocr_confidence']:.0%}", cell_style),
                Paragraph(item["checkpoint_name"][:24], cell_style),
                Paragraph(f"#{item.get('block_index', '-')}", cell_style),
                Paragraph(first_reason[:95], cell_style),
            ]
        )

    table = Table(rows, colWidths=[25 * mm, 24 * mm, 24 * mm, 12 * mm, 33 * mm, 13 * mm, 55 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_MID),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 8))
    elements.append(
        Paragraph(
            "<i>Note: Academic prototype backed by local SQLite sample records and SHA-256 hash-linked ledger. No live VAHAN/RTO access.</i>",
            ParagraphStyle("Foot", parent=cell_style, textColor=colors.HexColor("#64748B")),
        )
    )
    doc.build(elements)
    return buffer.getvalue()
