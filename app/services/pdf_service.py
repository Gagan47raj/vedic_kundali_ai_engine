"""Generate a printable Vedic Kundali PDF from a D1ChartResponse.

Pure rendering service:
- No database access.
- No ephemeris access.
- No independent astrological calculations.
"""

import logging
from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.chart import D1ChartResponse
from app.schemas.ashtakavarga import (
    SarvashtakavargaResponse,
    ShodhanaResponse,
    ShodhyaPindaResponse,
)
from app.schemas.avastha import AvasthaResponse
from app.schemas.bhavabala import BhavabalaResponse
from app.schemas.dasha import DashaTreeResponse
from app.schemas.divisional import DivisionalChartResponse
from app.schemas.doshas import DoshasResponse
from app.schemas.panchanga import PanchangaResponse
from app.schemas.profile import ProfileResponse
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.transit import (
    TransitConjunctionsResponse,
    TransitHousesResponse,
    TransitPositionsResponse,
)
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse
from app.schemas.yogas import YogasResponse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# Theme
# ---------------------------------------------------------

SAFFRON = colors.HexColor("#E9A800")
ORANGE = colors.HexColor("#C87825")
BROWN = colors.HexColor("#713B20")
DARK = colors.HexColor("#30251E")
CREAM = colors.HexColor("#FFF8E7")
LIGHT = colors.HexColor("#FFFDF7")
BORDER = colors.HexColor("#C99B45")
MUTED = colors.HexColor("#77685B")
WHITE = colors.white

SIGN_ABBREVIATIONS = [
    "ARI", "TAU", "GEM", "CAN",
    "LEO", "VIR", "LIB", "SCO",
    "SAG", "CAP", "AQU", "PIS",
]

PLANET_ORDER = [
    "SUN", "MOON", "MARS", "MERCURY", "JUPITER",
    "VENUS", "SATURN", "RAHU", "KETU",
]


# ---------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------

def _safe(value) -> str:
    """Escape text before inserting it into ReportLab Paragraphs."""
    return escape(str(value if value is not None else "—"))


def _planet_sort_key(item):
    name = item[0].upper()
    try:
        return PLANET_ORDER.index(name)
    except ValueError:
        return len(PLANET_ORDER)


def _make_styles():
    styles = getSampleStyleSheet()

    return {
        "title": ParagraphStyle(
            "KundaliTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=28,
            textColor=BROWN,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "subtitle": ParagraphStyle(
            "KundaliSubtitle",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "heading": ParagraphStyle(
            "KundaliHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=BROWN,
            spaceBefore=8,
            spaceAfter=9,
        ),
        # --- FIX: this was missing, causing KeyError in strength/AV sections ---
        "subheading": ParagraphStyle(
            "KundaliSubheading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=ORANGE,
            spaceBefore=10,
            spaceAfter=6,
        ),
        # ----------------------------------------------------------------------
        "body": ParagraphStyle(
            "KundaliBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=14,
            textColor=DARK,
        ),
        "small": ParagraphStyle(
            "KundaliSmall",
            parent=styles["BodyText"],
            fontSize=7.5,
            leading=10,
            textColor=MUTED,
        ),
        "table": ParagraphStyle(
            "KundaliTable",
            parent=styles["BodyText"],
            fontSize=7.5,
            leading=10,
            textColor=DARK,
        ),
        "table_header": ParagraphStyle(
            "KundaliTableHeader",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
            textColor=BROWN,
        ),
    }


def _paragraph(value, style):
    return Paragraph(_safe(value), style)


# ---------------------------------------------------------
# Table helpers
# ---------------------------------------------------------

def _styled_table(data, widths, repeat_rows=1):
    table = Table(
        data,
        colWidths=widths,
        repeatRows=repeat_rows,
        hAlign="LEFT",
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), SAFFRON),
        ("TEXTCOLOR", (0, 0), (-1, 0), BROWN),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, CREAM]),
    ]))

    return table


# ---------------------------------------------------------
# North Indian chart renderer
# ---------------------------------------------------------

class NorthIndianChart(Flowable):
    """Draw a North Indian diamond-style D1 chart."""

    HOUSE_CENTERS = {
        1: (0.50, 0.75),
        2: (0.25, 0.9167),
        3: (0.0833, 0.75),
        4: (0.25, 0.50),
        5: (0.0833, 0.25),
        6: (0.25, 0.0833),
        7: (0.50, 0.25),
        8: (0.75, 0.0833),
        9: (0.9167, 0.25),
        10: (0.75, 0.50),
        11: (0.9167, 0.75),
        12: (0.75, 0.9167),
    }

    def __init__(self, chart: D1ChartResponse, size=145 * mm):
        super().__init__()
        self.chart = chart
        self.size = size
        self.width = size
        self.height = size + 8 * mm

    def wrap(self, available_width, available_height):
        self.width = available_width
        return self.width, self.height

    def draw(self):
        c = self.canv

        size = min(self.size, self.width - 5 * mm)
        x = (self.width - size) / 2
        y = 4 * mm

        c.saveState()

        c.setFillColor(LIGHT)
        c.setStrokeColor(BORDER)
        c.setLineWidth(1.3)
        c.rect(x, y, size, size, fill=1, stroke=1)

        c.setStrokeColor(BORDER)
        c.setLineWidth(0.9)
        c.line(x, y, x + size, y + size)
        c.line(x + size, y, x, y + size)

        mid = size / 2
        c.line(x + mid, y + size, x + size, y + mid)
        c.line(x + size, y + mid, x + mid, y)
        c.line(x + mid, y, x, y + mid)
        c.line(x, y + mid, x + mid, y + size)

        planets_by_house = {}
        for name, planet in sorted(
            self.chart.planets.items(),
            key=_planet_sort_key,
        ):
            planets_by_house.setdefault(
                planet.house_number, []
            ).append(name.upper())

        ascendant_house = 1

        for house_number, (nx, ny) in self.HOUSE_CENTERS.items():
            cx = x + nx * size
            cy = y + ny * size

            house = self.chart.houses.get(house_number)
            if house is None:
                continue

            c.setFillColor(ORANGE)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawCentredString(cx, cy + 9, f"H{house_number}")

            sign_index = house.sign_index % 12
            sign_label = SIGN_ABBREVIATIONS[sign_index]

            c.setFillColor(BROWN)
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString(cx, cy, sign_label)

            occupants = planets_by_house.get(house_number, [])

            c.setFillColor(DARK)
            c.setFont("Helvetica", 6)
            for index, planet_name in enumerate(occupants[:4]):
                c.drawCentredString(cx, cy - 9 - index * 7, planet_name)

            if house_number == ascendant_house:
                c.setFillColor(ORANGE)
                c.setFont("Helvetica-Bold", 5.5)
                c.drawCentredString(
                    cx,
                    cy - 17 - min(len(occupants), 4) * 7,
                    "ASC",
                )

        c.restoreState()


# ---------------------------------------------------------
# PDF page decoration
# ---------------------------------------------------------

def _draw_page(canvas, doc):
    canvas.saveState()

    width, height = A4

    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(
            15 * mm,
            height - 12 * mm,
            width - 15 * mm,
            height - 12 * mm,
        )

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)

    canvas.drawString(
        15 * mm,
        9 * mm,
        "VEDIC KUNDALI  |  COMPLETE BIRTH CHART REPORT",
    )

    canvas.drawRightString(
        width - 15 * mm,
        9 * mm,
        f"Page {doc.page}",
    )

    canvas.restoreState()


# ---------------------------------------------------------
# Ranking helper
# ---------------------------------------------------------

def _ranked(items, key):
    """Return list of (rank, item) sorted by `key` descending."""
    ordered = sorted(items, key=lambda x: key(x), reverse=True)
    return [(i + 1, it) for i, it in enumerate(ordered)]


# ---------------------------------------------------------
# Strength section (Shadbala + Vimsopaka)
# ---------------------------------------------------------

def _render_strength_section(
    shadbala: ShadbalaResponse | None,
    vimsopaka: VimsopakaBalaResponse | None,
    styles,
) -> list:
    story: list = []
    story.append(Paragraph("Planetary Strength", styles["heading"]))

    if shadbala is not None:
        story.append(Paragraph(
            f"Shadbala — six-fold strength ({shadbala.method_version})",
            styles["subheading"],
        ))

        entries = list(shadbala.planets.items())
        totals = [p.total_rupas for _, p in entries]
        average = sum(totals) / len(totals) if totals else 0.0
        ranked = _ranked(entries, lambda kv: kv[1].total_rupas)
        strongest = ranked[0] if ranked else None

        if strongest is not None:
            story.append(Paragraph(
                f"Average: <b>{average:.2f}</b> rupas   |   "
                f"Strongest: <b>{strongest[1][0].upper()}</b> "
                f"({strongest[1][1].total_rupas:.2f})",
                styles["small"],
            ))
            story.append(Spacer(1, 4))

        sb = [[
            "#", "Graha", "Total", "Sthana", "Dig",
            "Kala", "Cheshta", "Naisargika", "Drik",
        ]]
        for rank, (name, p) in ranked:
            sb.append([
                str(rank),
                _paragraph(name.upper(), styles["table"]),
                _paragraph(f"{p.total_rupas:.2f}", styles["table"]),
                _paragraph(f"{p.sthana_bala:.2f}", styles["table"]),
                _paragraph(f"{p.dig_bala:.2f}", styles["table"]),
                _paragraph(f"{p.kala_bala:.2f}", styles["table"]),
                _paragraph(f"{p.cheshta_bala:.2f}", styles["table"]),
                _paragraph(f"{p.naisargika_bala:.2f}", styles["table"]),
                _paragraph(f"{p.drik_bala:.2f}", styles["table"]),
            ])
        story.append(_styled_table(
            sb,
            [8 * mm, 22 * mm, 18 * mm, 18 * mm, 18 * mm,
             18 * mm, 18 * mm, 22 * mm, 18 * mm],
        ))
        story.append(Spacer(1, 10))

    if vimsopaka is not None:
        story.append(Paragraph(
            f"Vimsopaka Bala — 20-point ({vimsopaka.method_version})",
            styles["subheading"],
        ))

        entries = list(vimsopaka.planets.items())
        totals = [p.total_score for _, p in entries]
        average = sum(totals) / len(totals) if totals else 0.0
        ranked = _ranked(entries, lambda kv: kv[1].total_score)
        highest = ranked[0] if ranked else None

        if highest is not None:
            story.append(Paragraph(
                f"Highest: <b>{highest[1][0].upper()}</b> "
                f"({highest[1][1].total_score:.1f}/20)   |   "
                f"Average: {average:.1f}",
                styles["small"],
            ))
            story.append(Spacer(1, 4))

        vb = [["#", "Graha", "Total", "D1", "D2", "D3", "D9", "D12", "D30"]]
        for rank, (name, p) in ranked:
            vb.append([
                str(rank),
                _paragraph(name.upper(), styles["table"]),
                _paragraph(f"{p.total_score:.1f}", styles["table"]),
                _paragraph(f"{p.d1_score:.1f}", styles["table"]),
                _paragraph(f"{p.d2_score:.1f}", styles["table"]),
                _paragraph(f"{p.d3_score:.1f}", styles["table"]),
                _paragraph(f"{p.d9_score:.1f}", styles["table"]),
                _paragraph(f"{p.d12_score:.1f}", styles["table"]),
                _paragraph(f"{p.d30_score:.1f}", styles["table"]),
            ])
        story.append(_styled_table(
            vb,
            [8 * mm, 22 * mm, 16 * mm, 14 * mm, 14 * mm,
             14 * mm, 14 * mm, 16 * mm, 16 * mm],
        ))
        story.append(Spacer(1, 10))

    if shadbala is None and vimsopaka is None:
        story.append(Paragraph(
            "No planetary strength data supplied.",
            styles["small"],
        ))
    return story


# ---------------------------------------------------------
# Ashtakavarga section (SAV + Shodhya Pinda)
# ---------------------------------------------------------

def _render_ashtakavarga_section(
    sav: SarvashtakavargaResponse | None,
    shodhya: ShodhyaPindaResponse | None,
    styles,
) -> list:
    story: list = []
    story.append(Paragraph("Ashtakavarga & Strength", styles["heading"]))

    if sav is not None:
        story.append(Paragraph(
            f"Sarvashtakavarga — total bindus: {sav.total} "
            f"(classical ideal 337)",
            styles["subheading"],
        ))

        header = (
            [_paragraph("Sign", styles["table_header"])]
            + [_paragraph(SIGN_ABBREVIATIONS[i], styles["table_header"])
               for i in range(12)]
            + [_paragraph("Total", styles["table_header"])]
        )
        row = (
            [_paragraph("Bindus", styles["table"])]
            + [_paragraph(str(b), styles["table"]) for b in sav.bindus]
            + [_paragraph(str(sav.total), styles["table"])]
        )
        story.append(_styled_table(
            [header, row],
            [14 * mm] + [12 * mm] * 12 + [14 * mm],
            repeat_rows=0,
        ))

        strong = sum(1 for b in sav.bindus if b >= 30)
        moderate = sum(1 for b in sav.bindus if 25 <= b < 30)
        weak = sum(1 for b in sav.bindus if b < 25)
        story.append(Paragraph(
            f"Strong (≥30): <b>{strong}</b>   |   "
            f"Moderate (25–29): <b>{moderate}</b>   |   "
            f"Weak (&lt;25): <b>{weak}</b>",
            styles["small"],
        ))
        story.append(Spacer(1, 10))

    if shodhya is not None:
        story.append(Paragraph("Shodhya Pinda", styles["subheading"]))

        total_pinda = sum(p.shodhya_pinda for p in shodhya.planets.values())
        story.append(Paragraph(
            f"Total Shodhya Pinda: <b>{total_pinda}</b>",
            styles["small"],
        ))
        story.append(Spacer(1, 4))

        sp = [["Graha", "Shodhya Pinda", "Share %"]]
        for name in PLANET_ORDER:
            if name not in shodhya.planets:
                continue
            p = shodhya.planets[name]
            pct = (p.shodhya_pinda / total_pinda * 100) if total_pinda else 0
            sp.append([
                _paragraph(name, styles["table"]),
                _paragraph(str(p.shodhya_pinda), styles["table"]),
                _paragraph(f"{pct:.1f}%", styles["table"]),
            ])
        story.append(_styled_table(sp, [30 * mm, 35 * mm, 25 * mm]))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Reduced Bindus per Planet", styles["subheading"]))
        rb_header = (
            ["Graha"]
            + [_paragraph(s, styles["table_header"]) for s in SIGN_ABBREVIATIONS]
        )
        rb_rows = [rb_header]
        for name in PLANET_ORDER:
            if name not in shodhya.planets:
                continue
            p = shodhya.planets[name]
            row = [
                _paragraph(name, styles["table"]),
                *[_paragraph(str(v), styles["table"]) for v in p.reduced_bindus],
            ]
            rb_rows.append(row)
        story.append(_styled_table(
            rb_rows,
            [22 * mm] + [11 * mm] * 12,
        ))

    if sav is None and shodhya is None:
        story.append(Paragraph(
            "No Ashtakavarga data supplied.",
            styles["small"],
        ))
    return story


# ---------------------------------------------------------
# Small shared helpers for the extended sections
# ---------------------------------------------------------

def _fmt_date(value) -> str:
    """Format a datetime/date for tables; tolerate strings and None."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return value[:10]
    return value.strftime("%d %b %Y")


def _fmt_datetime(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return value.strftime("%d %b %Y, %H:%M")


def _cell(value, styles, *, header: bool = False):
    return Paragraph(
        _safe(value), styles["table_header" if header else "table"]
    )


def _title_case(value) -> str:
    return str(value).replace("_", " ").title() if value else "—"


def _fit_widths(widths_mm: list[float], total_mm: float = 180.0) -> list:
    """Scale column widths down so a table never overflows the page."""
    total = sum(widths_mm)
    factor = min(1.0, total_mm / total) if total else 1.0
    return [w * factor * mm for w in widths_mm]


def _sign_abbr(index) -> str:
    try:
        return SIGN_ABBREVIATIONS[int(index) % 12]
    except (TypeError, ValueError):
        return "—"


# ---------------------------------------------------------
# South Indian chart renderer
# ---------------------------------------------------------

class SouthIndianChart(Flowable):
    """Draw a South Indian (fixed-sign, 4x4 grid) D1 chart."""

    # sign index -> (row, col) counted from the top-left
    SIGN_CELLS = {
        11: (0, 0), 0: (0, 1), 1: (0, 2), 2: (0, 3),
        10: (1, 0),                       3: (1, 3),
        9: (2, 0),                        4: (2, 3),
        8: (3, 0), 7: (3, 1), 6: (3, 2), 5: (3, 3),
    }

    def __init__(self, chart: D1ChartResponse, size=120 * mm):
        super().__init__()
        self.chart = chart
        self.size = size
        self.width = size
        self.height = size + 6 * mm

    def wrap(self, available_width, available_height):
        self.width = available_width
        return self.width, self.height

    def draw(self):
        c = self.canv
        size = min(self.size, self.width - 5 * mm)
        cell = size / 4
        x0 = (self.width - size) / 2
        y0 = 3 * mm

        planets_by_sign: dict[int, list[str]] = {}
        for name, planet in sorted(
            self.chart.planets.items(), key=_planet_sort_key
        ):
            planets_by_sign.setdefault(planet.sign_index, []).append(
                name.upper()[:3]
            )
        asc_sign = self.chart.ascendant.sign_index

        c.saveState()
        c.setLineWidth(0.9)
        for sign_index, (row, col) in self.SIGN_CELLS.items():
            x = x0 + col * cell
            y = y0 + (3 - row) * cell
            c.setFillColor(LIGHT)
            c.setStrokeColor(BORDER)
            c.rect(x, y, cell, cell, fill=1, stroke=1)

            c.setFillColor(ORANGE)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(x + 2.5, y + cell - 8, _sign_abbr(sign_index))

            c.setFillColor(DARK)
            c.setFont("Helvetica", 6.5)
            names = planets_by_sign.get(sign_index, [])
            for i, label in enumerate(names[:6]):
                c.drawString(
                    x + 3 + (i % 2) * (cell / 2 - 1),
                    y + cell - 18 - (i // 2) * 8,
                    label,
                )
            if sign_index == asc_sign:
                c.setFillColor(BROWN)
                c.setFont("Helvetica-Bold", 6)
                c.drawRightString(x + cell - 3, y + 3, "ASC")
                c.setStrokeColor(ORANGE)
                c.setLineWidth(1.4)
                c.line(x, y + cell, x + 9, y + cell - 9)
                c.setLineWidth(0.9)

        c.setFillColor(BROWN)
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(x0 + size / 2, y0 + size / 2 + 2, "RASHI")
        c.setFont("Helvetica", 7)
        c.setFillColor(MUTED)
        c.drawCentredString(x0 + size / 2, y0 + size / 2 - 9, "South Indian")
        c.restoreState()


# ---------------------------------------------------------
# Birth details + panchanga
# ---------------------------------------------------------

def _render_profile_block(profile: ProfileResponse | None, styles) -> list:
    if profile is None:
        return []
    rows = [
        ["Name", _cell(profile.name, styles)],
        ["Date of birth", _cell(profile.date_of_birth.strftime("%d %B %Y"), styles)],
        ["Time of birth", _cell(profile.time_of_birth.strftime("%H:%M:%S"), styles)],
        ["Place of birth", _cell(profile.place_of_birth, styles)],
        ["Latitude / Longitude",
         _cell(f"{profile.latitude:.4f}° / {profile.longitude:.4f}°", styles)],
        ["Time zone", _cell(profile.timezone, styles)],
        ["UTC birth time",
         _cell(profile.utc_birth_datetime.strftime("%d %b %Y, %H:%M:%S UTC"), styles)],
    ]
    table = Table(rows, colWidths=[42 * mm, 120 * mm], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (0, -1), BROWN),
        ("BACKGROUND", (0, 0), (0, -1), CREAM),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return [Paragraph("Birth Details", styles["heading"]), table, Spacer(1, 8)]


def _render_panchanga_section(panchanga: PanchangaResponse | None, styles) -> list:
    if panchanga is None:
        return []
    t, n, y, k, v = (
        panchanga.tithi, panchanga.nakshatra, panchanga.yoga,
        panchanga.karana, panchanga.vara,
    )
    data = [["Element", "Value", "Details"]]
    data.append(["Tithi", _cell(f"{t.tithi_name} ({t.paksha})", styles),
                 _cell(f"#{t.tithi_number}, {t.fraction_elapsed * 100:.0f}% elapsed", styles)])
    data.append(["Nakshatra", _cell(f"{n.nakshatra_name} - pada {n.pada}", styles),
                 _cell(f"Lord: {n.lord}", styles)])
    data.append(["Yoga", _cell(y.yoga_name, styles),
                 _cell(f"#{y.yoga_number}, {y.fraction_elapsed * 100:.0f}% elapsed", styles)])
    data.append(["Karana", _cell(k.karana_name, styles),
                 _cell("Movable" if k.is_movable else "Fixed", styles)])
    data.append(["Vara (weekday)", _cell(v.vara_name, styles),
                 _cell(f"Ruling planet: {v.ruling_planet}", styles)])
    return [
        Paragraph("Birth Panchanga", styles["heading"]),
        _styled_table(data, _fit_widths([34, 70, 76])),
        Spacer(1, 10),
    ]


# ---------------------------------------------------------
# Avastha + Bhavabala
# ---------------------------------------------------------

def _render_avastha_section(avastha: AvasthaResponse | None, styles) -> list:
    if avastha is None:
        return []
    data = [["Graha", "Baladi avastha", "Degree", "Sign parity",
             "Deepthadi avastha", "Dignity"]]
    for name, p in sorted(avastha.planets.items(), key=_planet_sort_key):
        data.append([
            _cell(name.upper(), styles),
            _cell(_title_case(p.baladi.avastha), styles),
            _cell(f"{p.baladi.degree_in_sign:.2f}°", styles),
            _cell("Odd" if p.baladi.is_odd_sign else "Even", styles),
            _cell(_title_case(p.deepthadi.avastha), styles),
            _cell(_title_case(p.deepthadi.dignity_primary), styles),
        ])
    return [
        Paragraph("Planetary States (Avastha)", styles["heading"]),
        _styled_table(data, _fit_widths([24, 34, 22, 24, 40, 36])),
        Spacer(1, 10),
    ]


def _render_bhavabala_section(bhavabala: BhavabalaResponse | None, styles) -> list:
    if bhavabala is None:
        return []
    data = [["House", "Sign", "Lord", "Adhipati", "Yuti", "Drishti", "Total (rupas)"]]
    for number in sorted(bhavabala.houses):
        h = bhavabala.houses[number]
        data.append([
            str(h.house_number),
            _cell(h.sign_name, styles),
            _cell(h.house_lord, styles),
            f"{h.bhavadhipati_bala:.2f}",
            f"{h.bhava_yuti_bala:.2f}",
            f"{h.bhava_drishti_bala:.2f}",
            f"{h.total_rupas:.2f}",
        ])
    return [
        Paragraph(
            f"House Strength - Bhavabala ({bhavabala.method_version})",
            styles["heading"],
        ),
        _styled_table(data, _fit_widths([14, 30, 28, 24, 22, 24, 30])),
        Spacer(1, 10),
    ]


# ---------------------------------------------------------
# Yogas + Doshas
# ---------------------------------------------------------

def _render_yogas_section(yogas: YogasResponse | None, styles) -> list:
    story: list = [Paragraph("Yogas", styles["heading"])]
    if yogas is None:
        return []
    story.append(Paragraph(f"Total yogas found: <b>{yogas.total}</b>", styles["small"]))
    story.append(Spacer(1, 4))
    data = [["Yoga", "Category", "Planets", "Strength", "Description"]]
    for y in yogas.yogas:
        data.append([
            _cell(y.name, styles),
            _cell(_title_case(y.category), styles),
            _cell(", ".join(y.planets) or "—", styles),
            _cell(_title_case(y.strength), styles),
            _cell(y.description, styles),
        ])
    if len(data) == 1:
        data.append(["—", "—", "—", "—", _cell("No yogas detected", styles)])
    story.append(_styled_table(data, _fit_widths([34, 24, 30, 20, 72])))
    story.append(Spacer(1, 10))
    return story


def _render_doshas_section(doshas: DoshasResponse | None, styles) -> list:
    if doshas is None:
        return []
    story: list = [
        Paragraph("Doshas", styles["heading"]),
        Paragraph(f"Total doshas found: <b>{doshas.total}</b>", styles["small"]),
        Spacer(1, 4),
    ]
    data = [["Dosha", "Severity", "Planets", "Houses", "Description"]]
    for d in doshas.doshas:
        data.append([
            _cell(d.name, styles),
            _cell(_title_case(d.severity), styles),
            _cell(", ".join(d.planets) or "—", styles),
            _cell(", ".join(str(h) for h in d.houses) or "—", styles),
            _cell(d.description, styles),
        ])
    if len(data) == 1:
        data.append(["—", "—", "—", "—", _cell("No doshas detected", styles)])
    story.append(_styled_table(data, _fit_widths([32, 20, 30, 18, 80])))
    story.append(Spacer(1, 10))
    return story


# ---------------------------------------------------------
# Bhinnashtakavarga (BAV) + Shodhana
# ---------------------------------------------------------

def _bindu_table(title, planets: dict, key: str, styles) -> list:
    header = ["Graha"] + [_sign_abbr(i) for i in range(12)] + ["Total"]
    rows = [header]
    for name in PLANET_ORDER:
        entry = planets.get(name)
        if not entry:
            continue
        values = list(entry.get(key, []))
        rows.append(
            [name] + [str(v) for v in values] + [str(sum(values))]
        )
    if len(rows) == 1:
        return []
    return [
        Paragraph(title, styles["subheading"]),
        _styled_table(rows, [22 * mm] + [11 * mm] * 12 + [14 * mm]),
        Spacer(1, 6),
    ]


def _render_bav_section(shodhana: ShodhanaResponse | None, styles) -> list:
    if shodhana is None:
        return []
    story: list = []
    story += _bindu_table(
        "Bhinnashtakavarga (BAV) - bindus per sign",
        shodhana.planets, "original_bindus", styles,
    )
    story += _bindu_table(
        "After Trikona Shodhana", shodhana.planets, "trikona_bindus", styles,
    )
    story += _bindu_table(
        "After Ekadhipatya Shodhana",
        shodhana.planets, "ekadhipatya_bindus", styles,
    )
    return story


# ---------------------------------------------------------
# Divisional charts (all supported vargas in one table)
# ---------------------------------------------------------

def _render_divisional_section(
    chart: D1ChartResponse,
    divisional: dict[str, DivisionalChartResponse] | None,
    styles,
) -> list:
    if not divisional:
        return []
    ordered = sorted(divisional.values(), key=lambda c: c.division)
    header = ["Graha", "D1"] + [c.chart_type.upper() for c in ordered]
    rows = [[_cell(h, styles, header=True) for h in header]]

    asc_row = [_cell("ASC", styles), _sign_abbr(chart.ascendant.sign_index)]
    asc_row += [_sign_abbr(c.ascendant_sign_index) for c in ordered]
    rows.append(asc_row)

    for name in PLANET_ORDER:
        d1 = chart.planets.get(name) or chart.planets.get(name.title())
        row = [_cell(name, styles), _sign_abbr(d1.sign_index) if d1 else "—"]
        for c in ordered:
            placement = c.placements.get(name)
            row.append(
                _sign_abbr(placement.divisional_sign_index) if placement else "—"
            )
        rows.append(row)

    n = len(header) - 1
    first = 20.0
    col = min(12.0, (180.0 - first) / n)
    return [
        Paragraph("Divisional Charts (Vargas)", styles["heading"]),
        Paragraph(
            "Sign occupied by each graha and by the ascendant in every "
            "divisional chart (D1 shown for reference).",
            styles["small"],
        ),
        Spacer(1, 4),
        _styled_table(rows, [first * mm] + [col * mm] * n),
        Spacer(1, 6),
    ]


# ---------------------------------------------------------
# Vimshottari dasha
# ---------------------------------------------------------

def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _find_active_dasha(tree: DashaTreeResponse, at: datetime):
    """Return (maha, antar, pratyantar) containing `at`, any may be None."""
    at = _aware(at)
    for md in tree.mahadashas:
        if not (_aware(md.start_date) <= at < _aware(md.end_date)):
            continue
        for ad in md.antardashas:
            if not (_aware(ad.start_date) <= at < _aware(ad.end_date)):
                continue
            for pd in ad.pratyantardashas:
                if _aware(pd.start_date) <= at < _aware(pd.end_date):
                    return md, ad, pd
            return md, ad, None
        return md, None, None
    return None, None, None


def _render_dasha_section(
    tree: DashaTreeResponse | None, styles, now: datetime
) -> list:
    if tree is None:
        return []
    story: list = [
        Paragraph("Vimshottari Dasha", styles["heading"]),
        Paragraph(
            f"Moon longitude at birth: {tree.moon_longitude:.4f}°",
            styles["small"],
        ),
        Spacer(1, 4),
    ]

    md, ad, pd = _find_active_dasha(tree, now)
    if md is not None:
        story.append(Paragraph(
            f"Running on {_fmt_date(now)}:  <b>{_safe(md.lord)}</b> Mahadasha"
            + (f"  /  <b>{_safe(ad.lord)}</b> Antardasha" if ad else "")
            + (f"  /  <b>{_safe(pd.lord)}</b> Pratyantardasha" if pd else ""),
            styles["body"],
        ))
        if pd is not None:
            story.append(Paragraph(
                f"Current Pratyantardasha: {_fmt_date(pd.start_date)} to "
                f"{_fmt_date(pd.end_date)}",
                styles["small"],
            ))
        story.append(Spacer(1, 6))

    story.append(Paragraph("Mahadasha Summary", styles["subheading"]))
    summary = [["Mahadasha", "Start", "End", "Years", "Note"]]
    for m in tree.mahadashas:
        note = []
        if m.is_balance:
            note.append("balance at birth")
        if md is not None and m is md:
            note.append("running now")
        summary.append([
            _cell(m.lord, styles),
            _fmt_date(m.start_date),
            _fmt_date(m.end_date),
            f"{m.duration_years:.2f}",
            _cell(", ".join(note) or "—", styles),
        ])
    story.append(_styled_table(summary, _fit_widths([34, 32, 32, 22, 50])))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Antardasha Periods", styles["subheading"]))
    for m in tree.mahadashas:
        rows = [["Antardasha", "Start", "End", "Years"]]
        for a in m.antardashas:
            label = a.lord + (" (running now)" if ad is not None and a is ad else "")
            rows.append([
                _cell(f"{m.lord} / {label}", styles),
                _fmt_date(a.start_date),
                _fmt_date(a.end_date),
                f"{a.duration_years:.2f}",
            ])
        story.append(KeepTogether([
            Paragraph(
                f"{_safe(m.lord)} Mahadasha  "
                f"({_fmt_date(m.start_date)} - {_fmt_date(m.end_date)})",
                styles["body"],
            ),
            Spacer(1, 3),
            _styled_table(rows, _fit_widths([70, 36, 36, 26])),
            Spacer(1, 8),
        ]))

    if md is not None and ad is not None:
        rows = [["Pratyantardasha", "Start", "End"]]
        for p in ad.pratyantardashas:
            label = p.lord + (" (running now)" if pd is not None and p is pd else "")
            rows.append([
                _cell(f"{md.lord} / {ad.lord} / {label}", styles),
                _fmt_date(p.start_date),
                _fmt_date(p.end_date),
            ])
        story.append(KeepTogether([
            Paragraph(
                f"Pratyantardashas inside the running "
                f"{_safe(md.lord)} / {_safe(ad.lord)} period",
                styles["subheading"],
            ),
            _styled_table(rows, _fit_widths([84, 40, 40])),
        ]))
    return story


# ---------------------------------------------------------
# Transits (snapshot at generation time)
# ---------------------------------------------------------

def _render_transit_section(
    positions: TransitPositionsResponse | None,
    houses: TransitHousesResponse | None,
    conjunctions: TransitConjunctionsResponse | None,
    styles,
    now: datetime,
) -> list:
    if positions is None and houses is None and conjunctions is None:
        return []
    story: list = [
        Paragraph("Transits (Gochar)", styles["heading"]),
        Paragraph(
            f"Snapshot calculated on {_fmt_datetime(now)} UTC. Transits change "
            "daily - regenerate the report for a current view.",
            styles["small"],
        ),
        Spacer(1, 6),
    ]

    if positions is not None:
        data = [["Graha", "Transit sign", "Degree", "Retrograde"]]
        for name, p in sorted(positions.positions.items(), key=_planet_sort_key):
            data.append([
                _cell(name.upper(), styles),
                _cell(p.sign_name, styles),
                f"{p.degree_in_sign:.2f}°",
                "R" if p.is_retrograde else "—",
            ])
        story.append(Paragraph("Current Transit Positions", styles["subheading"]))
        story.append(_styled_table(data, _fit_widths([36, 50, 34, 30])))
        story.append(Spacer(1, 8))

    if houses is not None:
        data = [["Graha", "Natal house", "Transit house", "Transit sign",
                 "Sign lord", "House lord"]]
        for r in sorted(houses.reports, key=lambda r: _planet_sort_key((r.graha,))):
            data.append([
                _cell(r.graha.upper(), styles),
                str(r.natal_house),
                str(r.transit_house),
                _cell(r.transit_sign_name, styles),
                _cell(r.transit_sign_lord, styles),
                _cell(r.house_lord, styles),
            ])
        story.append(Paragraph("Transit vs Natal Houses", styles["subheading"]))
        story.append(_styled_table(data, _fit_widths([26, 26, 28, 36, 32, 32])))
        story.append(Spacer(1, 8))

    if conjunctions is not None:
        data = [["Transit graha", "Over natal graha", "Sign", "House", "Sign lord"]]
        for c in conjunctions.conjunctions:
            data.append([
                _cell(c.transit_graha.upper(), styles),
                _cell(c.natal_graha.upper(), styles),
                _cell(c.sign_name, styles),
                str(c.house_number),
                _cell(c.transit_sign_lord, styles),
            ])
        if len(data) == 1:
            data.append(["—", _cell("No transit conjunctions over natal planets", styles),
                         "—", "—", "—"])
        story.append(Paragraph("Natal Conjunctions", styles["subheading"]))
        story.append(_styled_table(data, _fit_widths([34, 40, 38, 22, 36])))
    return story


def _safe_section(name: str, renderer, *args) -> list:
    """Run one section renderer; a failure drops that section, not the PDF."""
    try:
        return renderer(*args)
    except Exception:  # noqa: BLE001 - report must still be produced
        logger.exception("PDF section %r failed and was skipped", name)
        return []


# ---------------------------------------------------------
# Main PDF generator
# ---------------------------------------------------------

def generate_kundali_pdf(
    chart: D1ChartResponse,
    vimsopaka: VimsopakaBalaResponse | None = None,
    shadbala: ShadbalaResponse | None = None,
    sarvashtakavarga: SarvashtakavargaResponse | None = None,
    shodhya_pinda: ShodhyaPindaResponse | None = None,
    *,
    profile: ProfileResponse | None = None,
    panchanga: PanchangaResponse | None = None,
    avastha: AvasthaResponse | None = None,
    bhavabala: BhavabalaResponse | None = None,
    yogas: YogasResponse | None = None,
    doshas: DoshasResponse | None = None,
    shodhana: ShodhanaResponse | None = None,
    divisional: dict[str, DivisionalChartResponse] | None = None,
    dasha_tree: DashaTreeResponse | None = None,
    transit_positions: TransitPositionsResponse | None = None,
    transit_houses: TransitHousesResponse | None = None,
    transit_conjunctions: TransitConjunctionsResponse | None = None,
    generated_at: datetime | None = None,
) -> bytes:
    """Generate the complete, multi-page Kundali report.

    Every argument after `chart` is optional: a section whose data is not
    supplied (or whose renderer fails) is simply left out.
    """

    now = generated_at or datetime.now(timezone.utc)
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=18 * mm,
        bottomMargin=17 * mm,
        title=(
            f"Vedic Kundali - {profile.name}" if profile else "Vedic Kundali"
        ),
        author="Vedic Kundali",
    )

    styles = _make_styles()
    story = []

    # =====================================================
    # PAGE 1: Cover - birth details, ascendant, panchanga
    # =====================================================

    story.append(Paragraph("Vedic Kundali", styles["title"]))
    story.append(Paragraph(
        "Complete Birth Chart Report", styles["subtitle"]
    ))

    story.extend(_safe_section(
        "profile", _render_profile_block, profile, styles,
    ))

    asc = chart.ascendant
    story.append(Paragraph(
        f"<b>Ascendant (Lagna):</b> {_safe(asc.sign_name)} "
        f"({_safe(f'{asc.degree_in_sign:.2f}')}°)",
        styles["body"],
    ))

    conventions = chart.conventions_used
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "<b>Calculation conventions:</b> "
        f"Ayanamsa: {_safe(conventions.ayanamsa)} | "
        f"Nodes: {_safe(conventions.node_type)} | "
        f"Houses: {_safe(conventions.house_system)} | "
        f"Zodiac: {_safe(conventions.zodiac)}",
        styles["small"],
    ))
    story.append(Spacer(1, 8))

    story.extend(_safe_section(
        "panchanga", _render_panchanga_section, panchanga, styles,
    ))

    # =====================================================
    # PAGE 2: D1 charts (North + South Indian)
    # =====================================================

    story.append(PageBreak())
    story.append(Paragraph("D1 - Rashi Chart (North Indian)", styles["heading"]))
    story.append(NorthIndianChart(chart, size=105 * mm))
    story.append(Spacer(1, 4))
    story.append(Paragraph("D1 - Rashi Chart (South Indian)", styles["heading"]))
    story.append(SouthIndianChart(chart, size=92 * mm))

    # =====================================================
    # PAGE 2: Planetary positions
    # =====================================================

    story.append(PageBreak())
    story.append(Paragraph("Planetary Positions", styles["heading"]))

    planet_data = [[
        "Graha", "Sign", "Degree", "House",
        "Nakshatra", "Dignity", "Combust", "R",
    ]]

    for name, planet in sorted(chart.planets.items(), key=_planet_sort_key):
        combustion = (
            f"Yes ({planet.combustion.separation:.1f}°)"
            if planet.combustion.is_combust
            else "No"
        )
        planet_data.append([
            _paragraph(name.upper(), styles["table"]),
            _paragraph(planet.sign_name, styles["table"]),
            _paragraph(f"{planet.degree_in_sign:.2f}°", styles["table"]),
            _paragraph(str(planet.house_number), styles["table"]),
            _paragraph(f"{planet.nakshatra_name} {planet.pada}", styles["table"]),
            _paragraph(planet.dignity.primary, styles["table"]),
            _paragraph(combustion, styles["table"]),
            "R" if planet.is_retrograde else "—",
        ])

    planet_widths = [
        17 * mm, 23 * mm, 18 * mm, 13 * mm,
        34 * mm, 28 * mm, 32 * mm, 10 * mm,
    ]
    story.append(_styled_table(planet_data, planet_widths))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Dignity Details", styles["heading"]))

    dignity_data = [[
        "Graha", "Dignity states", "Exalted",
        "Debilitated", "Own sign", "Mool Trikona",
    ]]
    for name, planet in sorted(chart.planets.items(), key=_planet_sort_key):
        dignity = planet.dignity
        dignity_data.append([
            name.upper(),
            _paragraph(", ".join(dignity.states) or "—", styles["table"]),
            "Yes" if dignity.is_exalted else "No",
            "Yes" if dignity.is_debilitated else "No",
            "Yes" if dignity.is_own_sign else "No",
            "Yes" if dignity.is_mool_trikona else "No",
        ])

    dignity_widths = [22 * mm, 54 * mm, 24 * mm, 24 * mm, 26 * mm, 25 * mm]
    story.append(_styled_table(dignity_data, dignity_widths))

    # =====================================================
    # PAGE 3: House lords
    # =====================================================

    story.append(PageBreak())
    story.append(Paragraph("House Lords and Occupants", styles["heading"]))

    house_data = [[
        "House", "Sign", "Sign Index", "House Lord", "Occupying Planets",
    ]]
    for house_number in range(1, 13):
        house = chart.houses.get(house_number)
        if house is None:
            continue
        house_data.append([
            str(house_number),
            _paragraph(house.sign_name, styles["table"]),
            str(house.sign_index),
            _paragraph(house.house_lord, styles["table"]),
            _paragraph(
                ", ".join(house.planets) if house.planets else "—",
                styles["table"],
            ),
        ])

    house_widths = [17 * mm, 30 * mm, 25 * mm, 35 * mm, 68 * mm]
    story.append(_styled_table(house_data, house_widths))

    # =====================================================
    # PAGE 4: Conjunctions and aspects
    # =====================================================

    story.append(PageBreak())
    story.append(Paragraph("Conjunctions", styles["heading"]))

    conjunction_data = [["Sign", "House", "Planets", "Stellium"]]
    for conjunction in chart.conjunctions:
        conjunction_data.append([
            _paragraph(conjunction.sign_name, styles["table"]),
            str(conjunction.house_number),
            _paragraph(", ".join(conjunction.planets), styles["table"]),
            "Yes" if conjunction.is_stellium else "No",
        ])
    if len(conjunction_data) == 1:
        conjunction_data.append([
            "—", "—",
            _paragraph("No conjunctions returned", styles["table"]),
            "—",
        ])
    story.append(_styled_table(
        conjunction_data, [35 * mm, 25 * mm, 85 * mm, 30 * mm],
    ))
    story.append(Spacer(1, 14))

    story.append(Paragraph("Planetary Aspects", styles["heading"]))

    aspect_data = [[
        "Aspecting Planet", "Aspect Type",
        "Aspected House", "Aspected Sign", "Aspected Planets",
    ]]
    for aspect in chart.aspects:
        aspect_data.append([
            _paragraph(aspect.aspecting_planet, styles["table"]),
            _paragraph(aspect.aspect_type, styles["table"]),
            str(aspect.aspected_house),
            _paragraph(aspect.aspected_sign_name, styles["table"]),
            _paragraph(
                ", ".join(aspect.aspected_planets)
                if aspect.aspected_planets else "—",
                styles["table"],
            ),
        ])
    if len(aspect_data) == 1:
        aspect_data.append([
            "—", "—", "—", "—",
            _paragraph("No aspects returned", styles["table"]),
        ])
    story.append(_styled_table(
        aspect_data, [35 * mm, 34 * mm, 27 * mm, 35 * mm, 44 * mm],
    ))

    # =====================================================
    # Extended sections (each skipped if its data is missing)
    # =====================================================

    def add_section(*parts):
        """Start a new page and put every non-empty (name, fn, args) on it."""
        collected: list = []
        for name, renderer, *args in parts:
            collected.extend(_safe_section(name, renderer, *args))
        if collected:
            story.append(PageBreak())
            story.extend(collected)

    # Short sections share a page; long ones get their own.
    add_section(
        ("avastha", _render_avastha_section, avastha, styles),
        ("bhavabala", _render_bhavabala_section, bhavabala, styles),
    )
    add_section(
        ("yogas", _render_yogas_section, yogas, styles),
        ("doshas", _render_doshas_section, doshas, styles),
    )
    if shadbala is not None or vimsopaka is not None:
        add_section(
            ("strength", _render_strength_section, shadbala, vimsopaka, styles)
        )
    if sarvashtakavarga is not None or shodhya_pinda is not None:
        add_section((
            "ashtakavarga", _render_ashtakavarga_section,
            sarvashtakavarga, shodhya_pinda, styles,
        ))
    add_section(("bav", _render_bav_section, shodhana, styles))
    add_section(
        ("divisional", _render_divisional_section, chart, divisional, styles)
    )
    add_section(("dasha", _render_dasha_section, dasha_tree, styles, now))
    add_section((
        "transits", _render_transit_section,
        transit_positions, transit_houses, transit_conjunctions, styles, now,
    ))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        f"Generated on {_fmt_datetime(now)} UTC. Calculations are "
        "deterministic (sidereal, Lahiri ayanamsa). This report is for "
        "informational and educational use.",
        styles["small"],
    ))

    doc.build(
        story,
        onFirstPage=_draw_page,
        onLaterPages=_draw_page,
    )

    return buffer.getvalue()