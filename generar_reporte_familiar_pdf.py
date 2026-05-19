# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from pathlib import Path

import fitz
from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
SOURCE_PDF = ROOT / "fm.pdf"
ASSET_DIR = ROOT / "assets" / "fm-extracted"
OUTPUT_PDF = ROOT / "reporte-familiar-relacional.pdf"
LOCAL_TITULAR_PHOTO = ROOT / "assets" / "foto-persona.png"


def register_fonts() -> tuple[str, str]:
    regular = Path("C:/Windows/Fonts/arial.ttf")
    bold = Path("C:/Windows/Fonts/arialbd.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("ArialCustom", str(regular)))
        pdfmetrics.registerFont(TTFont("ArialCustom-Bold", str(bold)))
        return "ArialCustom", "ArialCustom-Bold"
    return "Helvetica", "Helvetica-Bold"


FONT, FONT_BOLD = register_fonts()


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z_-]+", "_", value.strip())
    return cleaned.strip("_") or "persona"


def extract_images_from_fm() -> dict[str, Path]:
    """
    Extracts images from fm.pdf and maps them to the nearest DNI in the PDF layout.
    The source PDF has visible "No hay foto disponible" blocks for some relatives;
    those DNIs intentionally remain without a photo.
    """
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(SOURCE_PDF)
    page = doc[0]
    blocks = page.get_text("dict")["blocks"]
    result: dict[str, Path] = {}

    # Titular portrait is the header image.
    header_images = [b for b in blocks if b["type"] == 1 and b["bbox"][1] < 220]
    if header_images:
        target = ASSET_DIR / "titular_74125474.png"
        target.write_bytes(header_images[0]["image"])
        result["74125474"] = target

    person_dni_re = re.compile(r"\b\d{8}\b")
    image_blocks = [b for b in blocks if b["type"] == 1 and b["bbox"][1] >= 220]
    text_blocks = [b for b in blocks if b["type"] == 0 and b["bbox"][1] >= 220]

    for image_block in image_blocks:
        ix0, iy0, ix1, iy1 = image_block["bbox"]
        candidates: list[tuple[float, str]] = []
        for text_block in text_blocks:
            tx0, ty0, tx1, ty1 = text_block["bbox"]
            same_card_x = abs(((tx0 + tx1) / 2) - ((ix0 + ix1) / 2)) < 55
            below_image = iy1 <= ty0 <= iy1 + 42
            if not (same_card_x and below_image):
                continue
            text = " ".join(
                span["text"]
                for line in text_block.get("lines", [])
                for span in line.get("spans", [])
            )
            match = person_dni_re.search(text)
            if match:
                candidates.append((ty0, match.group(0)))

        if not candidates:
            continue

        _, dni = sorted(candidates, key=lambda item: item[0])[0]
        target = ASSET_DIR / f"{safe_name(dni)}.png"
        target.write_bytes(image_block["image"])
        result[dni] = target

    if LOCAL_TITULAR_PHOTO.exists():
        result["74125474"] = LOCAL_TITULAR_PHOTO
    return result


def make_placeholder(name: str, relation: str, dni: str) -> Path:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    initials = "".join(part[:1] for part in name.split()[:2]).upper() or "SF"
    target = ASSET_DIR / f"placeholder_{safe_name(dni)}.png"
    img = PILImage.new("RGB", (318, 446), "#f6f0e4")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((18, 18, 300, 428), radius=28, fill="#fffaf0", outline="#cdbd9a", width=4)
    draw.ellipse((82, 72, 236, 226), fill="#152a40")
    draw.text((159, 147), initials, fill="#f4d36a", anchor="mm", font=ImageFont.load_default(size=48))
    draw.text((159, 278), relation.upper()[:22], fill="#7f1d1d", anchor="mm", font=ImageFont.load_default(size=22))
    draw.text((159, 318), "SIN FOTO", fill="#5f6875", anchor="mm", font=ImageFont.load_default(size=20))
    draw.text((159, 352), f"DNI {dni}", fill="#5f6875", anchor="mm", font=ImageFont.load_default(size=18))
    img.save(target)
    return target


FAMILY = [
    {
        "relation": "TITULAR",
        "name": "MICHAEL AXEL COLLAZOS DELGADO",
        "dni": "74125474",
        "age": "24",
        "source": "Datos enviados + ficha principal",
    },
    {"relation": "MADRE", "name": "JULY YOLANDA DELGADO MUNOZ", "dni": "80287276", "age": "48", "source": "Datos enviados"},
    {"relation": "PADRE", "name": "JOSE EDWIN COLLAZOS CURI", "dni": "80285304", "age": "46", "source": "Datos enviados + fm.pdf"},
    {"relation": "HERMANO", "name": "NICOLAS MIJAIL COLLAZOS DELGADO", "dni": "70623098", "age": "19", "source": "Datos enviados + fm.pdf"},
    {"relation": "HERMANO", "name": "JHOSEF ANDERSON COLLAZOS DELGADO", "dni": "74125473", "age": "27", "source": "Datos enviados + fm.pdf"},
    {"relation": "ABUELA", "name": "ELENA", "dni": "08000084", "age": "103", "source": "Datos enviados"},
    {"relation": "ABUELA", "name": "JULIA", "dni": "09114759", "age": "66", "source": "Datos enviados"},
    {"relation": "ABUELO", "name": "JOSE", "dni": "09233372", "age": "102", "source": "Datos enviados"},
    {"relation": "TIA PATERNA", "name": "DAYCI MARY COLLAZOS CURI", "dni": "41675740", "age": "43", "source": "Datos enviados + fm.pdf"},
    {"relation": "TIA PATERNA", "name": "BRIGITE COLLAZOS CURI", "dni": "73060502", "age": "31", "source": "Datos enviados + fm.pdf"},
    {"relation": "TIO MATERNO", "name": "JOHN HENREY", "dni": "08163151", "age": "51", "source": "Datos enviados"},
    {"relation": "TIA MATERNA", "name": "MARLENE VERONIKA", "dni": "08164916", "age": "50", "source": "Datos enviados"},
    {"relation": "PRIMO PATERNO", "name": "JARED ALEXANDRO AGUILAR COLLAZOS", "dni": "74019242", "age": "16", "source": "Datos enviados + fm.pdf"},
    {"relation": "PRIMO PATERNO", "name": "ADRIANO LIONEL AGUILAR COLLAZOS", "dni": "77736970", "age": "13", "source": "Datos enviados + fm.pdf"},
    {"relation": "PRIMO MATERNO", "name": "DANIEL ISAIAS", "dni": "71161341", "age": "18", "source": "Datos enviados"},
    {"relation": "PRIMO MATERNO", "name": "SAMUEL ISAIAS", "dni": "71161346", "age": "18", "source": "Datos enviados"},
    {"relation": "PRIMO MATERNO", "name": "GABRIEL ISAIAS", "dni": "71161351", "age": "18", "source": "Datos enviados"},
    {"relation": "PRIMA MATERNO", "name": "RUTH SAMIRA", "dni": "78807563", "age": "21", "source": "Datos enviados"},
]


PDF_ONLY = [
    {"relation": "ABUELO PATERNA", "name": "JOSE TEODOLFO COLLAZOS CASTRO", "dni": "08819335", "age": "71"},
    {"relation": "ABUELA PATERNA", "name": "JULIA MERCEDES CURI SANTILLAN", "dni": "08823967", "age": "72"},
    {"relation": "TIO PATERNA", "name": "JOSE CARLOS COLLAZOS GIRALDO", "dni": "70347464", "age": "28"},
    {"relation": "TIA PATERNA", "name": "KIARA NATANIEL COLLAZOS GIRALDO", "dni": "74004212", "age": "16"},
    {"relation": "PRIMA PATERNA", "name": "INGRID ARACELY COLLAZOS QUISPE", "dni": "79886465", "age": "9"},
    {"relation": "PRIMA PATERNA", "name": "CIELO KATALINA COLLAZOS QUISPE", "dni": "79886476", "age": "9"},
    {"relation": "PRIMA PATERNA", "name": "MORGAN YANAY DIAZ COLLAZOS", "dni": "92588764", "age": "4"},
]


def on_page(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(colors.HexColor("#f6f0e4"))
    canvas.rect(0, 0, width, height, fill=True, stroke=False)
    canvas.setFillColor(colors.HexColor("#7f1d1d"))
    canvas.setFont(FONT_BOLD, 54)
    canvas.setFillAlpha(0.07)
    canvas.translate(width / 2, height / 2)
    canvas.rotate(32)
    canvas.drawCentredString(0, 0, "FICTICIO / NO OFICIAL")
    canvas.restoreState()

    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#152a40"))
    canvas.rect(0, height - 1.1 * cm, width, 1.1 * cm, fill=True, stroke=False)
    canvas.setFillColor(colors.white)
    canvas.setFont(FONT_BOLD, 8)
    canvas.drawString(1.2 * cm, height - 0.72 * cm, "REPORTE RELACIONAL FAMILIAR - DOCUMENTO FICTICIO / NO OFICIAL")
    canvas.drawRightString(width - 1.2 * cm, height - 0.72 * cm, f"Pagina {doc.page}")
    canvas.restoreState()


def image_flowable(path: Path, width: float = 2.05 * cm, height: float = 2.7 * cm) -> Image:
    return Image(str(path), width=width, height=height)


def person_card(person: dict[str, str], image_path: Path, styles: dict[str, ParagraphStyle]) -> Table:
    photo = image_flowable(image_path)
    info = [
        Paragraph(person["relation"], styles["Tag"]),
        Paragraph(person["name"], styles["Name"]),
        Paragraph(f"DNI: {person['dni']}<br/>Edad: {person['age']} anios", styles["Meta"]),
        Paragraph(person.get("source", "fm.pdf"), styles["Source"]),
    ]
    table = Table([[photo, info]], colWidths=[2.35 * cm, 5.25 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.Color(1, 0.985, 0.94, alpha=0.92)),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cdbd9a")),
                ("ROUNDEDCORNERS", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def build_pdf() -> None:
    images = extract_images_from_fm()
    styles = getSampleStyleSheet()
    custom = {
        "Title": ParagraphStyle(
            "CustomTitle",
            parent=styles["Title"],
            fontName=FONT_BOLD,
            fontSize=25,
            leading=29,
            textColor=colors.HexColor("#152a40"),
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle",
            parent=styles["Normal"],
            fontName=FONT,
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#4b5563"),
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "Section": ParagraphStyle(
            "Section",
            parent=styles["Heading2"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#7f1d1d"),
            spaceBefore=10,
            spaceAfter=8,
        ),
        "Tag": ParagraphStyle(
            "Tag",
            parent=styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=7.2,
            leading=9,
            textColor=colors.HexColor("#7f1d1d"),
            alignment=TA_LEFT,
        ),
        "Name": ParagraphStyle(
            "Name",
            parent=styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=9,
            leading=10.5,
            textColor=colors.HexColor("#152a40"),
            spaceBefore=2,
        ),
        "Meta": ParagraphStyle(
            "Meta",
            parent=styles["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#374151"),
            spaceBefore=3,
        ),
        "Source": ParagraphStyle(
            "Source",
            parent=styles["Normal"],
            fontName=FONT,
            fontSize=6.8,
            leading=8,
            textColor=colors.HexColor("#6b7280"),
            spaceBefore=3,
        ),
        "Note": ParagraphStyle(
            "Note",
            parent=styles["Normal"],
            fontName=FONT,
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#5f2020"),
        ),
    }

    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        rightMargin=1.15 * cm,
        leftMargin=1.15 * cm,
        topMargin=1.55 * cm,
        bottomMargin=1.0 * cm,
        title="Reporte Familiar Relacional Ficticio",
        author="Generador Stak",
    )

    story = [
        Paragraph("Reporte Relacional Familiar", custom["Title"]),
        Paragraph(
            "Consolidado visual basado en los datos enviados y el PDF fuente fm.pdf. "
            "Este archivo es una maqueta ficticia/no oficial y no acredita identidad, parentesco ni autoridad publica.",
            custom["Subtitle"],
        ),
        Table(
            [
                [
                    Paragraph("<b>Titular:</b> MICHAEL AXEL COLLAZOS DELGADO", custom["Note"]),
                    Paragraph("<b>DNI:</b> 74125474", custom["Note"]),
                    Paragraph("<b>Total lista:</b> 17 familiares + titular", custom["Note"]),
                ]
            ],
            colWidths=[8 * cm, 4 * cm, 5 * cm],
            style=[
                ("BACKGROUND", (0, 0), (-1, -1), colors.Color(1, 0.95, 0.82, alpha=0.9)),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#cdbd9a")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ],
        ),
        Spacer(1, 10),
        Paragraph("Familia consolidada", custom["Section"]),
    ]

    cards = []
    for person in FAMILY:
        photo_path = images.get(person["dni"])
        if not photo_path:
            photo_path = make_placeholder(person["name"], person["relation"], person["dni"])
        cards.append(person_card(person, photo_path, custom))

    rows = [cards[i : i + 2] for i in range(0, len(cards), 2)]
    if len(rows[-1]) == 1:
        rows[-1].append("")
    story.append(
        Table(
            rows,
            colWidths=[8.15 * cm, 8.15 * cm],
            hAlign="CENTER",
            style=[
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ],
        )
    )

    story.extend(
        [
            PageBreak(),
            Paragraph("Registros adicionales observados en fm.pdf", custom["Section"]),
            Paragraph(
                "Estos registros aparecen en el PDF fuente y se agregan como anexo relacional. "
                "No reemplazan los datos familiares enviados por el usuario.",
                custom["Subtitle"],
            ),
        ]
    )
    pdf_cards = []
    for person in PDF_ONLY:
        photo_path = images.get(person["dni"])
        if not photo_path:
            photo_path = make_placeholder(person["name"], person["relation"], person["dni"])
        enriched = {**person, "source": "Solo observado en fm.pdf"}
        pdf_cards.append(person_card(enriched, photo_path, custom))

    pdf_rows = [pdf_cards[i : i + 2] for i in range(0, len(pdf_cards), 2)]
    if len(pdf_rows[-1]) == 1:
        pdf_rows[-1].append("")
    story.append(
        Table(
            pdf_rows,
            colWidths=[8.15 * cm, 8.15 * cm],
            hAlign="CENTER",
            style=[
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ],
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        KeepTogether(
            [
                Paragraph("Nota de uso", custom["Section"]),
                Paragraph(
                    "Documento ficticio/no oficial creado solo como plantilla visual. "
                    "No debe usarse para suplantar documentos oficiales, acreditar identidad, "
                    "realizar tramites ni simular autoridad publica.",
                    custom["Note"],
                ),
            ]
        )
    )

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)


if __name__ == "__main__":
    build_pdf()
    print(f"PDF generado: {OUTPUT_PDF}")
