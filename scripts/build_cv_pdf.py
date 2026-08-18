from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
CV_MARKDOWN = ROOT / "content" / "cv" / "index.md"
CV_PDF = ROOT / "static" / "CV_Junle_ZHONG.pdf"


@dataclass
class Entry:
    title: str
    date: str = ""
    lines: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)


@dataclass
class Section:
    title: str
    lines: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)
    entries: list[Entry] = field(default_factory=list)


def strip_front_matter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return text.strip()


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)


def parse_cv(text: str):
    text = strip_html_comments(strip_front_matter(text))
    lines = [line.rstrip() for line in text.splitlines()]

    name = "Junle ZHONG"
    intro: list[str] = []
    sections: list[Section] = []
    current_section: Section | None = None
    current_entry: Entry | None = None
    before_sections = True

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("[Download PDF]") or 'CV_Junle_ZHONG.pdf' in line:
            continue
        if line.startswith("# "):
            name = line[2:].strip()
            continue
        if line.startswith("## "):
            before_sections = False
            current_section = Section(title=line[3:].strip())
            sections.append(current_section)
            current_entry = None
            continue
        if line.startswith("### ") and current_section:
            heading = line[4:].strip()
            if " | " in heading:
                title, date = heading.rsplit(" | ", 1)
            else:
                title, date = heading, ""
            current_entry = Entry(title=title.strip(), date=date.strip())
            current_section.entries.append(current_entry)
            continue
        if before_sections:
            intro.append(line)
            continue
        if current_section is None:
            continue
        if line.startswith("- "):
            target = current_entry.bullets if current_entry else current_section.bullets
            target.append(line[2:].strip())
        else:
            target = current_entry.lines if current_entry else current_section.lines
            target.append(line)

    return name, intro, sections


def inline_markup(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.*?)\*", r"<i>\1</i>", text)
    text = re.sub(r"^([A-Za-z][A-Za-z ]+): ", r"<b>\1:</b> ", text)
    return text


def paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(inline_markup(text), style)


def no_break(text: str) -> str:
    return html.escape(text).replace(" ", "&nbsp;")


def section_title(title: str, styles: dict[str, ParagraphStyle]):
    return [
        Spacer(1, 3),
        Paragraph(title.upper(), styles["Section"]),
        HRFlowable(width="100%", thickness=0.6, color=colors.black, spaceBefore=1, spaceAfter=6),
    ]


def entry_flowables(entry: Entry, styles: dict[str, ParagraphStyle]):
    title_row = Table(
        [[
            Paragraph(f"<b>{html.escape(entry.title)}</b>", styles["EntryTitle"]),
            Paragraph(no_break(entry.date), styles["Date"]),
        ]],
        colWidths=[116 * mm, 58 * mm],
        hAlign="LEFT",
    )
    title_row.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    details = []
    for line in entry.lines:
        details.append(paragraph(line, styles["Body"]))
    for bullet in entry.bullets:
        details.append(Paragraph(f"&bull;&nbsp;{inline_markup(bullet)}", styles["Bullet"]))

    details_table = Table([[details]], colWidths=[174 * mm], hAlign="LEFT")
    details_table.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    return KeepTogether([title_row, details_table, Spacer(1, 2)])


def build_pdf():
    name, intro, sections = parse_cv(CV_MARKDOWN.read_text(encoding="utf-8"))

    sample = getSampleStyleSheet()
    styles = {
        "Name": ParagraphStyle(
            "Name",
            parent=sample["Title"],
            fontName="Times-Roman",
            fontSize=29,
            leading=32,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.4,
            leading=12.1,
            spaceAfter=1,
        ),
        "Intro": ParagraphStyle(
            "Intro",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.7,
            leading=12.8,
            alignment=TA_CENTER,
            spaceAfter=7,
        ),
        "ContactLeft": ParagraphStyle(
            "ContactLeft",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.6,
            leading=12.2,
        ),
        "ContactRight": ParagraphStyle(
            "ContactRight",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.6,
            leading=12.2,
            alignment=TA_RIGHT,
        ),
        "Section": ParagraphStyle(
            "Section",
            parent=sample["Heading2"],
            fontName="Times-Bold",
            fontSize=12.5,
            leading=14,
            spaceAfter=0,
        ),
        "EntryTitle": ParagraphStyle(
            "EntryTitle",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=11.4,
            leading=12.8,
            spaceAfter=1,
        ),
        "Date": ParagraphStyle(
            "Date",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.2,
            leading=12,
            alignment=TA_RIGHT,
        ),
        "Bullet": ParagraphStyle(
            "Bullet",
            parent=sample["BodyText"],
            fontName="Times-Roman",
            fontSize=10.2,
            leading=11.8,
            leftIndent=10,
            firstLineIndent=-8,
            spaceAfter=1,
        ),
    }

    contact = next((section for section in sections if section.title == "Contact"), None)
    contact_map: dict[str, str] = {}
    if contact:
        for item in contact.bullets:
            if ":" in item:
                key, value = item.split(":", 1)
                contact_map[key.strip().lower()] = value.strip()

    story = [Paragraph(html.escape(name.upper()), styles["Name"])]

    left_contact = "Laboratory of Signals and Systems (L2S)<br/>CentraleSupélec, Université Paris-Saclay<br/>91190 Gif-sur-Yvette, France"
    right_contact = "<br/>".join(
        html.escape(value)
        for key, value in (
            ("email", contact_map.get("email", "")),
            ("web", contact_map.get("web", "")),
        )
        if value
    )
    contact_table = Table(
        [[Paragraph(left_contact, styles["ContactLeft"]), Paragraph(right_contact, styles["ContactRight"])]],
        colWidths=[87 * mm, 87 * mm],
    )
    contact_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(contact_table)

    for item in intro:
        story.append(paragraph(item, styles["Intro"]))

    for section in sections:
        if section.title == "Contact":
            continue
        story.append(CondPageBreak(36 * mm))
        story.extend(section_title(section.title, styles))
        for line in section.lines:
            story.append(paragraph(line, styles["Body"]))
        for bullet in section.bullets:
            story.append(Paragraph(f"&bull;&nbsp;{inline_markup(bullet)}", styles["Bullet"]))
        for entry in section.entries:
            story.append(entry_flowables(entry, styles))

    doc = SimpleDocTemplate(
        str(CV_PDF),
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=14 * mm,
        title="CV - Junle ZHONG",
        author="Junle ZHONG",
    )
    doc.build(story)


if __name__ == "__main__":
    build_pdf()
