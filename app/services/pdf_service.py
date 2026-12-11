"""Generate a printable Vedic Kundali PDF from a D1ChartResponse.

Pure rendering service:
- No database access.
- No ephemeris access.
- No independent astrological calculations.
"""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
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
    ShodhyaPindaResponse,
)
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse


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
        "VEDIC KUNDALI  |  D1 RASHI CHART",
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
# Main PDF generator
# ---------------------------------------------------------

def generate_kundali_pdf(
    chart: D1ChartResponse,
    vimsopaka: VimsopakaBalaResponse | None = None,
    shadbala: ShadbalaResponse | None = None,
    sarvashtakavarga: SarvashtakavargaResponse | None = None,
    shodhya_pinda: ShodhyaPindaResponse | None = None,
) -> bytes:
    """Generate a multi-page D1 Kundali PDF."""

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=18 * mm,
        bottomMargin=17 * mm,
        title="Vedic Kundali - D1 Rashi Chart",
        author="Vedic Kundali",
    )

    styles = _make_styles()
    story = []

    # =====================================================
    # PAGE 1: Cover, conventions and birth chart
    # =====================================================

    story.append(Paragraph("Vedic Kundali", styles["title"]))
    story.append(Paragraph("Birth Chart | D1 Rashi", styles["subtitle"]))

    asc = chart.ascendant
    story.append(Paragraph(
        f"<b>Ascendant:</b> {_safe(asc.sign_name)} "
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

    story.append(Paragraph("D1 - Rashi Chart", styles["heading"]))
    story.append(NorthIndianChart(chart))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "The chart uses the house and planetary placements "
        "returned by the D1 calculation service.",
        styles["small"],
    ))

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
    # PAGE 5+: Strength (optional)
    # =====================================================

    if shadbala is not None or vimsopaka is not None:
        story.append(PageBreak())
        story.extend(_render_strength_section(shadbala, vimsopaka, styles))

    # =====================================================
    # PAGE 6+: Ashtakavarga (optional)
    # =====================================================

    if sarvashtakavarga is not None or shodhya_pinda is not None:
        story.append(PageBreak())
        story.extend(_render_ashtakavarga_section(
            sarvashtakavarga, shodhya_pinda, styles,
        ))

    doc.build(
        story,
        onFirstPage=_draw_page,
        onLaterPages=_draw_page,
    )

    return buffer.getvalue()