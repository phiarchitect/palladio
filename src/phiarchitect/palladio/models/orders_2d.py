"""Exact-rational 2D architectural models for Palladio *I Quattro Libri* Book I (1570).

Encodes:

1. **Palladio's Five Classical Orders (Book I, Ch. 14–18)** in Palladio's canonical
   **1-diameter = 60-minute** module (``D = 60'``), distinct from Vignola's half-diameter radius.
2. **Book I, Ch. 21 Seven Ideal Room Shapes** (Circular, ``1:1``, ``1:sqrt(2)``, ``3:4``,
   ``2:3``, ``3:5``, ``1:2``) and **Book I, Ch. 23 Three Harmonic Ceiling Means** (Arithmetic,
   Geometric, and Harmonic).
3. Static, theme-safe ``.euclid-graphic`` SVG diagrams (strict XML, zero ``<script>`` tags).
"""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

__all__ = [
    "HARMONIC_ROOM_SHAPES",
    "PALLADIO_ORDERS",
    "HarmonicRoomSpec",
    "PalladioOrderSpec",
    "arithmetic_mean",
    "geometric_mean",
    "harmonic_mean",
    "render_five_orders_svg",
    "render_harmonic_rooms_svg",
]


@dataclass(frozen=True, slots=True)
class PalladioOrderSpec:
    """Exact rational specification of a Palladian Order in lower column diameters ``D``."""

    slug: str
    title: str
    italian_title: str
    book_ref: str
    minutes_per_module: int
    pedestal_d: Fraction
    column_base_d: Fraction
    column_shaft_d: Fraction
    column_capital_d: Fraction
    architrave_d: Fraction
    frieze_d: Fraction
    cornice_d: Fraction
    upper_diameter_ratio: Fraction
    flutes: int
    notes: str

    @property
    def column_d(self) -> Fraction:
        """Total column height (base + shaft + capital) in lower column diameters ``D``."""
        return self.column_base_d + self.column_shaft_d + self.column_capital_d

    @property
    def entablature_d(self) -> Fraction:
        """Total entablature height (architrave + frieze + cornice) in diameters ``D``."""
        return self.architrave_d + self.frieze_d + self.cornice_d

    @property
    def total_d(self) -> Fraction:
        """Total height (pedestal + column + entablature) in lower column diameters ``D``."""
        return self.pedestal_d + self.column_d + self.entablature_d

    def to_dict(self) -> dict[str, Any]:
        """Serialize exact rational ratios and decimal equivalents."""
        return {
            "slug": self.slug,
            "title": self.title,
            "italian_title": self.italian_title,
            "book_ref": self.book_ref,
            "minutes_per_module": self.minutes_per_module,
            "pedestal_d": str(self.pedestal_d),
            "column_d": str(self.column_d),
            "entablature_d": str(self.entablature_d),
            "total_d": str(self.total_d),
            "upper_diameter_ratio": str(self.upper_diameter_ratio),
            "flutes": self.flutes,
        }


PALLADIO_ORDERS: dict[str, PalladioOrderSpec] = {
    "tuscan": PalladioOrderSpec(
        slug="tuscan",
        title="Tuscan Order",
        italian_title="Ordine Toscano",
        book_ref="Book I, Ch. 14",
        minutes_per_module=60,
        pedestal_d=Fraction(1, 1),
        column_base_d=Fraction(1, 2),
        column_shaft_d=Fraction(6, 1),
        column_capital_d=Fraction(1, 2),
        architrave_d=Fraction(7, 12),
        frieze_d=Fraction(13, 30),
        cornice_d=Fraction(11, 15),
        upper_diameter_ratio=Fraction(3, 4),
        flutes=0,
        notes=(
            "Simplest rusticated order: plain 1 D cube pedestal, stout 7 D smooth shaft, "
            "and 1/4-column entablature."
        ),
    ),
    "doric": PalladioOrderSpec(
        slug="doric",
        title="Doric Order",
        italian_title="Ordine Dorico",
        book_ref="Book I, Ch. 15",
        minutes_per_module=60,
        pedestal_d=Fraction(7, 3),
        column_base_d=Fraction(1, 2),
        column_shaft_d=Fraction(7, 1),
        column_capital_d=Fraction(1, 2),
        architrave_d=Fraction(1, 2),
        frieze_d=Fraction(3, 4),
        cornice_d=Fraction(7, 12),
        upper_diameter_ratio=Fraction(7, 8),
        flutes=20,
        notes=(
            "8 D freestanding column with Attic base option, 20 sharp-arris flutes, triglyphs, "
            "bucrania/phiale metopes, and mutules."
        ),
    ),
    "ionic": PalladioOrderSpec(
        slug="ionic",
        title="Ionic Order",
        italian_title="Ordine Ionico",
        book_ref="Book I, Ch. 16",
        minutes_per_module=60,
        pedestal_d=Fraction(21, 8),
        column_base_d=Fraction(1, 2),
        column_shaft_d=Fraction(49, 6),
        column_capital_d=Fraction(1, 3),
        architrave_d=Fraction(3, 5),
        frieze_d=Fraction(9, 20),
        cornice_d=Fraction(3, 4),
        upper_diameter_ratio=Fraction(7, 8),
        flutes=24,
        notes=(
            "9 D fluted shaft, Book I Ch. 16 cathetus-eye Ionic volute capital, pulvinated "
            "frieze, and 1/5-column modillion entablature."
        ),
    ),
    "corinthian": PalladioOrderSpec(
        slug="corinthian",
        title="Corinthian Order",
        italian_title="Ordine Corintio",
        book_ref="Book I, Ch. 17",
        minutes_per_module=60,
        pedestal_d=Fraction(5, 2),
        column_base_d=Fraction(1, 2),
        column_shaft_d=Fraction(47, 6),
        column_capital_d=Fraction(7, 6),
        architrave_d=Fraction(19, 30),
        frieze_d=Fraction(19, 40),
        cornice_d=Fraction(19, 24),
        upper_diameter_ratio=Fraction(7, 8),
        flutes=24,
        notes=(
            "9 1/2 D column with 1 1/6 D two-tier acanthus capital, concave abacus, and rich "
            "1/5-column modillion cornice."
        ),
    ),
    "composite": PalladioOrderSpec(
        slug="composite",
        title="Composite Order",
        italian_title="Ordine Composito",
        book_ref="Book I, Ch. 18",
        minutes_per_module=60,
        pedestal_d=Fraction(10, 3),
        column_base_d=Fraction(1, 2),
        column_shaft_d=Fraction(25, 3),
        column_capital_d=Fraction(7, 6),
        architrave_d=Fraction(2, 3),
        frieze_d=Fraction(1, 2),
        cornice_d=Fraction(5, 6),
        upper_diameter_ratio=Fraction(7, 8),
        flutes=24,
        notes=(
            "Tallest 10 D Roman triumphant column uniting Corinthian acanthus bells with "
            "diagonal Ionic corner volutes and 1/3-height pedestal."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class HarmonicRoomSpec:
    """Palladio Book I, Ch. 21 ideal room shape paired with musical interval."""

    slug: str
    title: str
    italian_name: str
    width_ratio: float
    length_ratio: float
    ratio_label: str
    musical_interval: str


HARMONIC_ROOM_SHAPES: tuple[HarmonicRoomSpec, ...] = (
    HarmonicRoomSpec("circle", "Circular", "Rotonda", 1.0, 1.0, "1 : 1 (○)", "Unison"),
    HarmonicRoomSpec("square", "Square", "Quadrata", 1.0, 1.0, "1 : 1", "Unison (1:1)"),
    HarmonicRoomSpec(
        "root2",
        "Diagonal of Square",
        "Diagonale del Quadrato",
        1.0,
        math.sqrt(2.0),
        "1 : √2",
        "Irrational Diagonal",
    ),
    HarmonicRoomSpec(
        "four_thirds",
        "Square & a Third",
        "Un Quadro e un Terzo",
        3.0,
        4.0,
        "3 : 4",
        "Fourth (Diatessaron)",
    ),
    HarmonicRoomSpec(
        "three_halves",
        "Square & a Half",
        "Un Quadro e Mezzo",
        2.0,
        3.0,
        "2 : 3",
        "Fifth (Diapente)",
    ),
    HarmonicRoomSpec(
        "five_thirds",
        "Square & Two-Thirds",
        "Un Quadro e Due Terzi",
        3.0,
        5.0,
        "3 : 5",
        "Major Sixth",
    ),
    HarmonicRoomSpec(
        "double_square",
        "Two Squares",
        "Due Quadri",
        1.0,
        2.0,
        "1 : 2",
        "Octave (Diapason)",
    ),
)


def arithmetic_mean(a: Fraction, b: Fraction) -> Fraction:
    """Palladio Book I Ch. 23 Arithmetic ceiling height mean ``(a + b) / 2``."""
    return (a + b) / 2


def geometric_mean(a: float | Fraction, b: float | Fraction) -> float:
    """Palladio Book I Ch. 23 Geometric ceiling height mean ``sqrt(a * b)``."""
    return math.sqrt(float(a) * float(b))


def harmonic_mean(a: Fraction, b: Fraction) -> Fraction:
    """Palladio Book I Ch. 23 Harmonic ceiling height mean ``2ab / (a + b)``."""
    return (2 * a * b) / (a + b)


def _fmt_frac(val: Fraction) -> str:
    if val.denominator == 1:
        return str(val.numerator)
    w, r = divmod(val.numerator, val.denominator)
    return f"{w} {r}/{val.denominator}" if w else f"{r}/{val.denominator}"


def render_five_orders_svg() -> str:
    """Render Palladio's Book I Five Orders at equal diameter ``D = 60'`` (.euclid-graphic SVG)."""
    w, h = 980, 540
    base_y = 460.0
    scale = 22.5
    order_keys = ("tuscan", "doric", "ionic", "corinthian", "composite")

    t_main = "Andrea Palladio (1570) — Book I Five Classical Orders (Module D = 60')"
    t_sub = (
        "Exact rational heights in lower column diameters D: "
        "Tuscan 9 3/4 D through Composite 15 1/3 D"
    )
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        'class="euclid-graphic" role="img" aria-label="Palladio 1570 Five Classical Orders">',
        "  <style>",
        "    .bg { fill: #0e121a; }",
        "    .title { fill: #f2ece0; font: 700 18px system-ui, sans-serif; }",
        "    .sub { fill: #9ba8bc; font: 400 12px system-ui, sans-serif; }",
        "    .lbl { fill: #ebbc5c; font: 700 13px system-ui, sans-serif; text-anchor: middle; }",
        "    .meta { fill: #b4c0d0; font: 400 11px ui-monospace, monospace; text-anchor: middle; }",
        "    .grid { stroke: rgba(255,255,255,0.08); stroke-width: 1; stroke-dasharray: 4 4; }",
        "    .ped { fill: #2a3444; stroke: #8aa2c2; stroke-width: 1.4; }",
        "    .col { fill: #c8beaa; stroke: #f0e8d6; stroke-width: 1.4; }",
        "    .ent { fill: #705a38; stroke: #ebbc5c; stroke-width: 1.4; }",
        "  </style>",
        f'  <rect class="bg" x="0" y="0" width="{w}" height="{h}" rx="8"/>',
        f'  <text class="title" x="30" y="34">{html.escape(t_main)}</text>',
        f'  <text class="sub" x="30" y="54">{html.escape(t_sub)}</text>',
    ]

    for d_mark in (0, 5, 10, 15):
        gy = base_y - d_mark * scale
        lines.append(f'  <line class="grid" x1="60" y1="{gy:.1f}" x2="{w - 30}" y2="{gy:.1f}"/>')
        lines.append(f'  <text class="meta" x="34" y="{gy + 4:.1f}">{d_mark} D</text>')

    for idx, slug in enumerate(order_keys):
        spec = PALLADIO_ORDERS[slug]
        cx = 155.0 + idx * 175.0
        ped_h = float(spec.pedestal_d) * scale
        col_h = float(spec.column_d) * scale
        ent_h = float(spec.entablature_d) * scale
        d_px = 1.0 * scale

        y_ped = base_y - ped_h
        y_col = y_ped - col_h
        y_ent = y_col - ent_h

        lines.append(
            f'  <rect class="ped" x="{cx - 0.85 * d_px:.1f}" y="{y_ped:.1f}" '
            f'width="{1.7 * d_px:.1f}" height="{ped_h:.1f}"/>'
        )
        r_bot = 0.5 * d_px
        r_top = r_bot * float(spec.upper_diameter_ratio)
        pts = (
            f"{cx - r_bot:.1f},{y_ped:.1f} {cx + r_bot:.1f},{y_ped:.1f} "
            f"{cx + r_top:.1f},{y_col:.1f} {cx - r_top:.1f},{y_col:.1f}"
        )
        lines.append(f'  <polygon class="col" points="{pts}"/>')
        lines.append(
            f'  <rect class="ent" x="{cx - 0.95 * d_px:.1f}" y="{y_ent:.1f}" '
            f'width="{1.9 * d_px:.1f}" height="{ent_h:.1f}"/>'
        )
        lines.append(
            f'  <text class="lbl" x="{cx:.1f}" y="{base_y + 24:.1f}">'
            f"{html.escape(spec.title)}</text>"
        )
        lines.append(
            f'  <text class="meta" x="{cx:.1f}" y="{base_y + 42:.1f}">'
            f"Col {_fmt_frac(spec.column_d)} D · Tot {_fmt_frac(spec.total_d)} D</text>"
        )
        lines.append(
            f'  <text class="meta" x="{cx:.1f}" y="{y_ent - 8:.1f}">'
            f"{_fmt_frac(spec.total_d)} D</text>"
        )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_harmonic_rooms_svg() -> str:
    """Render Palladio Book I Ch. 21 Seven Ideal Room Shapes & Ch. 23 Harmonic Means SVG."""
    w, h = 980, 490
    t_main = "Andrea Palladio (1570) — Book I Ch. 21 & 23: Seven Ideal Rooms & Harmonic Means"
    t_sub = (
        "Plan proportions tied to musical consonances + "
        "Arithmetic, Geometric & Harmonic vaulted ceiling heights"
    )
    h1 = "1. Seven Most Beautiful Room Proportions (Book I, Ch. 21)"
    h2 = "2. Three Vaulted Ceiling Height Means (Book I, Ch. 23)"
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        'class="euclid-graphic" role="img" '
        'aria-label="Palladio Book I Ch. 21-23 Seven Ideal Room Shapes and Harmonic Means">',
        "  <style>",
        "    .bg { fill: #0e121a; }",
        "    .title { fill: #f2ece0; font: 700 18px system-ui, sans-serif; }",
        "    .sub { fill: #9ba8bc; font: 400 12px system-ui, sans-serif; }",
        "    .hdr { fill: #ebbc5c; font: 700 13px system-ui, sans-serif; }",
        "    .lbl { fill: #dce4f0; font: 600 11px system-ui, sans-serif; text-anchor: middle; }",
        "    .meta { fill: #9ba8bc; font: 400 10px ui-monospace, monospace; text-anchor: middle; }",
        "    .plan { fill: rgba(201,146,26,0.16); stroke: #ebbc5c; stroke-width: 1.8; }",
        "    .diag { stroke: rgba(120,180,240,0.65); stroke-width: 1.2; stroke-dasharray: 4 3; }",
        "    .barA { fill: #6fa8dc; } .barG { fill: #ebbc5c; } .barH { fill: #e07a5f; }",
        "  </style>",
        f'  <rect class="bg" x="0" y="0" width="{w}" height="{h}" rx="8"/>',
        f'  <text class="title" x="28" y="34">{html.escape(t_main)}</text>',
        f'  <text class="sub" x="28" y="54">{html.escape(t_sub)}</text>',
        f'  <text class="hdr" x="28" y="88">{html.escape(h1)}</text>',
    ]

    unit = 54.0
    x_cur = 38.0
    y_row = 108.0
    for rm in HARMONIC_ROOM_SHAPES:
        rw = unit
        rl = unit * (rm.length_ratio / rm.width_ratio)
        cx = x_cur + 0.5 * rl
        if rm.slug == "circle":
            cy_c = y_row + 0.5 * rw
            lines.append(
                f'  <circle class="plan" cx="{cx:.1f}" cy="{cy_c:.1f}" r="{0.5 * rw:.1f}"/>'
            )
        else:
            lines.append(
                f'  <rect class="plan" x="{x_cur:.1f}" y="{y_row:.1f}" '
                f'width="{rl:.1f}" height="{rw:.1f}"/>'
            )
            if rm.slug == "root2":
                lines.append(
                    f'  <line class="diag" x1="{x_cur:.1f}" y1="{y_row + rw:.1f}" '
                    f'x2="{x_cur + rw:.1f}" y2="{y_row:.1f}"/>'
                )
        lines.append(
            f'  <text class="lbl" x="{cx:.1f}" y="{y_row + rw + 18:.1f}">'
            f"{html.escape(rm.ratio_label)}</text>"
        )
        lines.append(
            f'  <text class="meta" x="{cx:.1f}" y="{y_row + rw + 33:.1f}">'
            f"{html.escape(rm.title)}</text>"
        )
        lines.append(
            f'  <text class="meta" x="{cx:.1f}" y="{y_row + rw + 47:.1f}">'
            f"{html.escape(rm.musical_interval)}</text>"
        )
        x_cur += rl + 28.0

    lines.append(f'  <text class="hdr" x="28" y="268">{html.escape(h2)}</text>')
    examples = [
        ("Double Square Room (6 × 12)", Fraction(6), Fraction(12), 48.0),
        ("Geometric Room (4 × 9)", Fraction(4), Fraction(9), 360.0),
        ("Fifth Room (6 × 9)", Fraction(6), Fraction(9), 672.0),
    ]
    for title, a, b, x0 in examples:
        ha = float(arithmetic_mean(a, b))
        hg = geometric_mean(a, b)
        hh = float(harmonic_mean(a, b))
        lines.append(
            f'  <text class="lbl" x="{x0 + 115:.1f}" y="294">{html.escape(title)}</text>'
        )
        base = 442.0
        sc = 11.5
        bars = [
            ("Arithmetic", "(a+b)/2", ha, "barA", 0),
            ("Geometric", "√(ab)", hg, "barG", 82),
            ("Harmonic", "2ab/(a+b)", hh, "barH", 164),
        ]
        for bname, formula, hv, cls, dx in bars:
            bh = hv * sc
            bx = x0 + dx
            lines.append(
                f'  <rect class="{cls}" x="{bx:.1f}" y="{base - bh:.1f}" '
                f'width="64" height="{bh:.1f}" rx="3"/>'
            )
            lines.append(
                f'  <text class="lbl" x="{bx + 32:.1f}" y="{base - bh - 6:.1f}">{hv:.2f}</text>'
            )
            lines.append(
                f'  <text class="meta" x="{bx + 32:.1f}" y="{base + 15:.1f}">{bname}</text>'
            )
            lines.append(
                f'  <text class="meta" x="{bx + 32:.1f}" y="{base + 29:.1f}">'
                f"{html.escape(formula)}</text>"
            )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"
