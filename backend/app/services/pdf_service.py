from io import BytesIO
import json
from pathlib import Path
import zipfile

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import Project


BURGUNDY = colors.HexColor("#731430")
GOLD = colors.HexColor("#D4AF37")
OBSIDIAN = colors.HexColor("#111115")
SOFT_BG = colors.HexColor("#FAF7F8")


def build_brand_package_pdf(project: Project) -> bytes:
    """Compile a downloadable BrandCraft PDF dossier for an existing project."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=f"{project.business_name} - Brand Identity Package",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BrandTitle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=24,
        textColor=BURGUNDY,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=14,
        textColor=BURGUNDY,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BrandBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=OBSIDIAN,
    )
    muted_style = ParagraphStyle(
        "MutedMeta",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=9.5,
        textColor=colors.HexColor("#555555"),
    )

    story = [
        Paragraph(f"{project.business_name} — Brand Identity Package", title_style),
        Paragraph(
            f"Project: {project.project_name} | Industry: {project.industry} | Style: {project.brand_style}",
            muted_style,
        ),
        Spacer(1, 14),
        Paragraph("Business Profile", heading_style),
        Paragraph(f"<b>Description:</b> {project.business_description}", body_style),
        Spacer(1, 4),
        Paragraph(f"<b>Target Audience:</b> {project.target_audience}", body_style),
    ]

    # Brand Palette Block
    story.append(Paragraph("Signature Brand Colors", heading_style))
    palette_table = Table(
        [["Primary Burgundy", "Accent Gold", "Obsidian Black"], ["#731430", "#D4AF37", "#111115"]],
        colWidths=[2.2 * inch, 2.2 * inch, 2.2 * inch],
    )
    palette_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), BURGUNDY),
                ("TEXTCOLOR", (0, 0), (0, 0), colors.white),
                ("BACKGROUND", (1, 0), (1, 0), GOLD),
                ("TEXTCOLOR", (1, 0), (1, 0), OBSIDIAN),
                ("BACKGROUND", (2, 0), (2, 0), OBSIDIAN),
                ("TEXTCOLOR", (2, 0), (2, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, 1), SOFT_BG),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("BOX", (0, 0), (-1, -1), 0.75, GOLD),
            ]
        )
    )
    story.append(palette_table)

    # Brand Identities
    story.append(Paragraph("Brand Identities", heading_style))
    if project.brand_identities:
        for idx, identity in enumerate(project.brand_identities, start=1):
            story.append(Paragraph(f"<b>Identity Concept #{idx}</b>", body_style))
            if identity.brand_names:
                story.append(
                    Paragraph(f"<b>Brand Names:</b> {', '.join(identity.brand_names)}", body_style)
                )
            if identity.slogans:
                story.append(Paragraph(f"<b>Slogans:</b> {', '.join(identity.slogans)}", body_style))
            if identity.taglines:
                story.append(Paragraph(f"<b>Taglines:</b> {', '.join(identity.taglines)}", body_style))
            story.append(Paragraph(f"<b>Mission:</b> {identity.mission}", body_style))
            story.append(Paragraph(f"<b>Vision:</b> {identity.vision}", body_style))
            if identity.brand_personality:
                story.append(
                    Paragraph(f"<b>Brand Personality:</b> {identity.brand_personality}", body_style)
                )
            if identity.brand_positioning:
                story.append(
                    Paragraph(f"<b>Brand Positioning:</b> {identity.brand_positioning}", body_style)
                )
            story.append(Spacer(1, 8))
    else:
        story.append(Paragraph("No brand identities generated for this project yet.", muted_style))

    # Generated Marketing Content
    story.append(Paragraph("Generated Marketing Content", heading_style))
    if project.generated_contents:
        for item in project.generated_contents:
            story.append(
                Paragraph(
                    f"<b>{item.content_type} ({item.tone}):</b> {item.generated_text}",
                    body_style,
                )
            )
            story.append(Spacer(1, 6))
    else:
        story.append(Paragraph("No marketing content generated yet.", muted_style))

    # Visual Assets
    story.append(Paragraph("Visual Assets", heading_style))
    if project.generated_assets:
        for asset in project.generated_assets:
            story.append(Paragraph(f"<b>{asset.asset_type}:</b> {asset.prompt}", body_style))
            asset_path = Path(asset.file_path)
            if asset_path.is_file():
                try:
                    img = RLImage(str(asset_path), width=2.8 * inch, height=2.8 * inch)
                    story.append(Spacer(1, 4))
                    story.append(img)
                except Exception:
                    story.append(Paragraph(f"Asset file stored at: {asset.file_path}", muted_style))
            else:
                story.append(Paragraph(f"Asset path: {asset.file_path}", muted_style))
            story.append(Spacer(1, 8))
    else:
        story.append(Paragraph("No visual assets generated yet.", muted_style))

    doc.build(story)
    return buffer.getvalue()


def build_brand_package_zip(project: Project) -> bytes:
    """Bundle the Brand Identity PDF, structured JSON dossier, and visual assets into a ZIP."""
    pdf_bytes = build_brand_package_pdf(project)
    zip_buffer = BytesIO()

    summary_payload = {
        "project_name": project.project_name,
        "business_name": project.business_name,
        "industry": project.industry,
        "target_audience": project.target_audience,
        "brand_style": project.brand_style,
        "business_description": project.business_description,
        "brand_identities": [
            {
                "language": item.language,
                "brand_names": item.brand_names,
                "slogans": item.slogans,
                "taglines": item.taglines,
                "mission": item.mission,
                "vision": item.vision,
                "brand_personality": item.brand_personality,
                "brand_positioning": item.brand_positioning,
            }
            for item in project.brand_identities
        ],
        "generated_contents": [
            {
                "content_type": c.content_type,
                "tone": c.tone,
                "generated_text": c.generated_text,
            }
            for c in project.generated_contents
        ],
    }

    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("brand_identity_package.pdf", pdf_bytes)
        zf.writestr("brand_dossier.json", json.dumps(summary_payload, indent=2, ensure_ascii=False))
        for asset in project.generated_assets:
            asset_path = Path(asset.file_path)
            if asset_path.is_file():
                zf.write(asset_path, arcname=f"assets/{asset_path.name}")

    return zip_buffer.getvalue()
