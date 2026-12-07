"""Watertight 3D component models for Andrea Palladio's Four Iconic Monuments (Books II–IV).

Models **4 landmark architectural compositions** from *I Quattro Libri dell'Architettura* (1570),
each decomposed into individually watertight 2-manifold 3D components (**27 closed solids**):

1. ``la_rotonda`` — **Villa Almerico Capra ("La Rotonda")** (Book II, Ch. 3 · 7 components)
2. ``basilica_serliana`` — **Basilica Palladiana Serliana Bay** (Book III, Ch. 20 · 7 components)
3. ``cismone_bridge`` — **Cismone Wooden Truss Bridge** (Book III, Ch. 7 · 6 components)
4. ``pantheon_rome`` — **The Pantheon, Rome (Palladio Survey)** (Book IV, Ch. 20 · 7 components)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .mesh_primitives import (
    Tri,
    Vec3,
    append_arch_ring_y,
    append_box,
    append_concave_abacus,
    append_extruded_polygon_y,
    append_fluted_shaft,
    append_molded_box,
    append_revolved_solid,
    append_ring_wall,
    append_triangular_prism,
    append_volute_scroll,
)
from .orders_3d import (
    PalladioComponentMesh3D,
    pack_component_webgl,
    verify_watertight,
)

__all__ = [
    "MONUMENT_CATALOG",
    "MonumentSpec",
    "PalladioMonumentMesh3D",
    "build_monument_components_3d",
    "build_monument_mesh_3d",
    "export_all_monuments_webgl_scene",
    "export_monument_freecad_spec",
    "export_monument_ingetrazo_spec",
    "export_monument_mtl",
    "export_monument_obj",
    "export_monument_webgl_scene",
]


@dataclass(frozen=True, slots=True)
class MonumentSpec:
    """Metadata for a canonical Palladian 3D architectural monument study."""

    slug: str
    title: str
    italian_title: str
    book_ref: str
    scale_label: str
    description: str


MONUMENT_CATALOG: dict[str, MonumentSpec] = {
    "la_rotonda": MonumentSpec(
        slug="la_rotonda",
        title="Villa Almerico Capra ('La Rotonda')",
        italian_title="Villa Capra detta La Rotonda · Vicenza",
        book_ref="Book II, Ch. 3",
        scale_label="4 × Hexastyle Porticos · Central Dome",
        description=(
            "Palladio's supreme centrally-planned cubic villa uniting four identical hexastyle "
            "Ionic temple porticos and grand staircases around a circular domed rotunda."
        ),
    ),
    "basilica_serliana": MonumentSpec(
        slug="basilica_serliana",
        title="Basilica Palladiana — Serliana Bay",
        italian_title="Loggia della Basilica Palladiana · Vicenza",
        book_ref="Book III, Ch. 20",
        scale_label="Tripartite Palladian Motif · Pierced Oculi",
        description=(
            "Palladio's world-famous elastic tripartite Serliana bay uniting a central arched "
            "portal, coupled freestanding columns, flanking lintels, pierced circular spandrel "
            "oculi, and rooftop balustrade."
        ),
    ),
    "cismone_bridge": MonumentSpec(
        slug="cismone_bridge",
        title="Cismone Wooden Truss Bridge",
        italian_title="Ponte di Legno sul Cismone",
        book_ref="Book III, Ch. 7",
        scale_label="100 Vicentine Feet · Clear-Span Truss",
        description=(
            "The first engineered clear-span timber truss bridge published in architectural "
            "history: twin tension tie-beams, king/queen hanger posts, diagonal struts, and "
            "sheltering Venetian roof."
        ),
    ),
    "pantheon_rome": MonumentSpec(
        slug="pantheon_rome",
        title="The Pantheon, Rome (Palladio Survey)",
        italian_title="Tempio del Panteon · Roma",
        book_ref="Book IV, Ch. 20",
        scale_label="Octastyle Portico · 43.3 m Open-Oculus Dome",
        description=(
            "Palladio's celebrated archaeological reconstruction of Hadrian's Pantheon: "
            "16-column octastyle Corinthian portico, double-pediment avant-corps, massive "
            "ringed rotunda drum, and 7-stepped dome crowned by an open circular oculus."
        ),
    ),
}


@dataclass(frozen=True, slots=True)
class PalladioMonumentMesh3D:
    """Watertight multi-component 3D assembly of one Palladian monument (meters)."""

    monument_slug: str
    vertices: tuple[Vec3, ...]
    faces: tuple[Tri, ...]
    part_groups: dict[str, tuple[int, int]]
    components: tuple[PalladioComponentMesh3D, ...]


def _rotate_z_into(
    dst_v: list[Vec3],
    dst_f: list[Tri],
    src_v: list[Vec3],
    src_f: list[Tri],
    angle_rad: float,
) -> None:
    """Rotate a watertight mesh copy about the Z axis and append into ``dst_v`` / ``dst_f``."""
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    off = len(dst_v)
    for x, y, z in src_v:
        dst_v.append((x * ca - y * sa, x * sa + y * ca, z))
    for a, b, c in src_f:
        dst_f.append((a + off, b + off, c + off))


def _append_pierced_oculus_wall(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    x0: float,
    x1: float,
    z0: float,
    z1: float,
    oc_x: float,
    oc_z: float,
    oc_r: float,
    y0: float,
    y1: float,
    segments: int = 16,
) -> None:
    """Append a watertight wall panel pierced cleanly by a circular oculus window."""
    # Map radial rays from oculus center onto the enclosing rectangular boundary
    outer_pts: list[tuple[float, float]] = []
    inner_pts: list[tuple[float, float]] = []
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        dx, dz = math.cos(th), math.sin(th)
        inner_pts.append((oc_x + oc_r * dx, oc_z + oc_r * dz))
        ts: list[float] = []
        if dx > 1e-8:
            ts.append((x1 - oc_x) / dx)
        elif dx < -1e-8:
            ts.append((x0 - oc_x) / dx)
        if dz > 1e-8:
            ts.append((z1 - oc_z) / dz)
        elif dz < -1e-8:
            ts.append((z0 - oc_z) / dz)
        t_hit = min(t for t in ts if t > 0.0)
        outer_pts.append((oc_x + t_hit * dx, oc_z + t_hit * dz))

    for k in range(segments):
        kn = (k + 1) % segments
        poly = [inner_pts[k], outer_pts[k], outer_pts[kn], inner_pts[kn]]
        append_extruded_polygon_y(verts, faces, poly, y0, y1)


def _append_beam_y_slab(
    verts: list[Vec3],
    faces: list[Tri],
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness: float,
    y0: float,
    y1: float,
) -> None:
    """Append a watertight sloped rectangular timber beam in XZ extruded along Y."""
    dx = p1[0] - p0[0]
    dz = p1[1] - p0[1]
    mag = math.hypot(dx, dz) or 1.0
    nx, nz = (-dz / mag) * (0.5 * thickness), (dx / mag) * (0.5 * thickness)
    poly = [
        (p0[0] - nx, p0[1] - nz),
        (p1[0] - nx, p1[1] - nz),
        (p1[0] + nx, p1[1] + nz),
        (p0[0] + nx, p0[1] + nz),
    ]
    append_extruded_polygon_y(verts, faces, poly, y0, y1)


# ---------------------------------------------------------------------------
# 1. VILLA ALMERICO CAPRA — "LA ROTONDA" (Book II, Ch. 3 · 7 Components)
# ---------------------------------------------------------------------------


def _build_la_rotonda() -> tuple[PalladioComponentMesh3D, ...]:
    bref = "Book II, Ch. 3"
    # Scale in meters: 24 m square villa block, 4 projecting hexastyle Ionic porticos
    bhw = 12.0  # block half-width
    z_pod = 3.2  # rusticated podium height
    col_h = 7.4
    d_col = 0.80
    r_bot = 0.5 * d_col
    r_top = r_bot * 0.87
    ent_h = 1.65
    z_ent = z_pod + col_h
    z_roof = z_ent + ent_h
    port_hw = 6.8
    port_depth = 5.4
    y_col = -(bhw + port_depth - 0.65)
    col_xs = [-port_hw + 0.55 + i * ((2.0 * port_hw - 1.1) / 5.0) for i in range(6)]

    # 1. Podium & 4 Monumental Cardinal Staircases
    v_pod, f_pod = [], []
    append_box(v_pod, f_pod, -bhw - 0.35, bhw + 0.35, -bhw - 0.35, bhw + 0.35, 0.0, z_pod)
    sv, sf = [], []
    # Portico podium floor extension + 10 grand steps + 2 solid flanking cheek walls
    append_box(sv, sf, -port_hw - 0.3, port_hw + 0.3, -(bhw + port_depth + 0.3), -bhw, 0.0, z_pod)
    n_steps = 10
    st_depth = 4.6
    y_st_start = -(bhw + port_depth + 0.3)
    for i in range(n_steps):
        z1 = z_pod * (1.0 - i / n_steps)
        z0 = z_pod * (1.0 - (i + 1) / n_steps)
        y0 = y_st_start - (i + 1) * (st_depth / n_steps)
        y1 = y_st_start - i * (st_depth / n_steps)
        append_box(sv, sf, -port_hw + 0.75, port_hw - 0.75, y0, y1, 0.0, z1)
        _ = z0
    for sx in (-1.0, 1.0):
        wx0 = sx * (port_hw - 0.75) if sx > 0 else sx * (port_hw + 0.3)
        wx1 = sx * (port_hw + 0.3) if sx > 0 else sx * (port_hw - 0.75)
        append_box(sv, sf, wx0, wx1, y_st_start - st_depth - 0.2, y_st_start, 0.0, z_pod + 0.75)
    for k in range(4):
        _rotate_z_into(v_pod, f_pod, sv, sf, k * 0.5 * math.pi)

    # 2. Cubic Piano Nobile Block + Classical Windows + Attic Cornice
    v_blk, f_blk = [], []
    append_box(v_blk, f_blk, -bhw, bhw, -bhw, bhw, z_pod, z_roof + 1.45)
    # Stringcourse belt & eaves cornice wrapping the cube
    append_box(
        v_blk, f_blk, -bhw - 0.28, bhw + 0.28, -bhw - 0.28, bhw + 0.28, z_pod - 0.22, z_pod + 0.16
    )
    append_box(
        v_blk, f_blk, -bhw - 0.38, bhw + 0.38, -bhw - 0.38, bhw + 0.38, z_roof + 1.15, z_roof + 1.55
    )
    # Projecting classical window surrounds & triangular pediments on all 4 facades
    wv, wf = [], []
    for wx in (-9.2, 9.2):
        # Main floor window frame + pediment
        append_box(wv, wf, wx - 0.95, wx + 0.95, -bhw - 0.22, -bhw, z_pod + 1.4, z_pod + 4.3)
        append_triangular_prism(
            wv, wf, wx - 1.25, wx + 1.25, -bhw - 0.42, -bhw, z_pod + 4.3, z_pod + 5.05
        )
        # Mezzanine attic square window frame
        append_box(wv, wf, wx - 0.75, wx + 0.75, -bhw - 0.18, -bhw, z_pod + 6.3, z_pod + 7.7)
    # Central cardinal portal frame beneath each portico
    append_box(wv, wf, -1.65, 1.65, -bhw - 0.25, -bhw, z_pod, z_pod + 4.9)
    append_box(wv, wf, -2.05, 2.05, -bhw - 0.45, -bhw, z_pod + 4.9, z_pod + 5.45)
    for k in range(4):
        _rotate_z_into(v_blk, f_blk, wv, wf, k * 0.5 * math.pi)

    # 3. Four Hexastyle Portico Shafts & Bases (24 Ionic columns!)
    v_sh, f_sh = [], []
    sh_one_v, sh_one_f = [], []
    base_h = 0.42
    cap_h = 0.44
    z_s0 = z_pod + base_h
    z_s1 = z_ent - cap_h
    stations = [
        (r_bot * 1.05, z_s0),
        (r_bot, z_s0 + 0.33 * (z_s1 - z_s0)),
        (r_bot * 0.95, z_s0 + 0.68 * (z_s1 - z_s0)),
        (r_top, z_s1 - 0.18),
        (r_top * 1.08, z_s1 - 0.08),
        (r_top, z_s1),
    ]
    for cx in col_xs:
        append_box(
            sh_one_v,
            sh_one_f,
            cx - 0.56,
            cx + 0.56,
            y_col - 0.56,
            y_col + 0.56,
            z_pod,
            z_pod + 0.18,
        )
        append_revolved_solid(
            sh_one_v,
            sh_one_f,
            [(0.52, z_pod + 0.18), (0.55, z_pod + 0.30), (0.44, z_s0)],
            segments=14,
            cx=cx,
            cy=y_col,
        )
        append_fluted_shaft(
            sh_one_v,
            sh_one_f,
            stations,
            cx=cx,
            cy=y_col,
            flute_count=16,
            steps_per_flute=2,
            flute_depth_ratio=0.055,
        )
    # Flanking side-wall piers of each portico (La Rotonda's iconic pierced loggia flanks!)
    for sx in (-1.0, 1.0):
        px = sx * (port_hw - 0.55)
        append_box(sh_one_v, sh_one_f, px - 0.45, px + 0.45, y_col + 1.6, -bhw, z_pod, z_ent)
    for k in range(4):
        _rotate_z_into(v_sh, f_sh, sh_one_v, sh_one_f, k * 0.5 * math.pi)

    # 4. Four Porticos Sculpted Ionic Capitals (24 volute capitals!)
    v_cap, f_cap = [], []
    cp_one_v, cp_one_f = [], []
    for cx in col_xs:
        append_revolved_solid(
            cp_one_v,
            cp_one_f,
            [(r_top, z_s1), (r_top * 1.28, z_s1 + 0.65 * cap_h), (r_top * 1.18, z_ent)],
            segments=14,
            cx=cx,
            cy=y_col,
        )
        for sx in (-1.0, 1.0):
            ex = cx + sx * 0.44
            append_volute_scroll(
                cp_one_v,
                cp_one_f,
                eye_x=ex,
                eye_z=z_s1 + 0.25 * cap_h,
                y_front=y_col - 0.44,
                y_back=y_col - 0.34,
                outer_radius=0.21,
                side_sign=sx,
            )
            append_volute_scroll(
                cp_one_v,
                cp_one_f,
                eye_x=ex,
                eye_z=z_s1 + 0.25 * cap_h,
                y_front=y_col + 0.34,
                y_back=y_col + 0.44,
                outer_radius=0.21,
                side_sign=sx,
            )
        append_box(
            cp_one_v,
            cp_one_f,
            cx - 0.50,
            cx + 0.50,
            y_col - 0.50,
            y_col + 0.50,
            z_ent - 0.14,
            z_ent,
        )
    for k in range(4):
        _rotate_z_into(v_cap, f_cap, cp_one_v, cp_one_f, k * 0.5 * math.pi)

    # 5. Four Portico Entablatures (Architrave + Frieze + Cornice)
    v_ent, f_ent = [], []
    en_one_v, en_one_f = [], []
    y_ef = -(bhw + port_depth)
    append_box(en_one_v, en_one_f, -port_hw, port_hw, y_ef, -bhw, z_ent, z_ent + 0.55)
    append_box(
        en_one_v,
        en_one_f,
        -port_hw + 0.06,
        port_hw - 0.06,
        y_ef + 0.06,
        -bhw,
        z_ent + 0.55,
        z_ent + 1.15,
    )
    append_box(
        en_one_v, en_one_f, -port_hw - 0.48, port_hw + 0.48, y_ef - 0.48, -bhw, z_ent + 1.15, z_roof
    )
    for k in range(4):
        _rotate_z_into(v_ent, f_ent, en_one_v, en_one_f, k * 0.5 * math.pi)

    # 6. Four Recessed Pediments, Raking Roofs & 12 Acroteria Plinths
    v_ped, f_ped = [], []
    pd_one_v, pd_one_f = [], []
    ped_span = 2.0 * (port_hw + 0.55)
    ped_h = 2.45
    roof_t = 0.34
    # Recessed tympanum
    append_triangular_prism(
        pd_one_v,
        pd_one_f,
        -port_hw - 0.05,
        port_hw + 0.05,
        y_ef + 0.05,
        -bhw + 0.5,
        z_roof,
        z_roof + ped_h * 0.94,
    )
    # Left & Right sloped raking geison roof slabs
    left_s = [
        (-0.5 * ped_span, z_roof),
        (0.0, z_roof + ped_h),
        (0.0, z_roof + ped_h + roof_t),
        (-0.5 * ped_span, z_roof + roof_t),
    ]
    right_s = [
        (0.0, z_roof + ped_h),
        (0.5 * ped_span, z_roof),
        (0.5 * ped_span, z_roof + roof_t),
        (0.0, z_roof + ped_h + roof_t),
    ]
    append_extruded_polygon_y(pd_one_v, pd_one_f, left_s, y_ef - 0.55, -bhw + 1.2)
    append_extruded_polygon_y(pd_one_v, pd_one_f, right_s, y_ef - 0.55, -bhw + 1.2)
    # 3 Acroteria sculpture plinths per portico (12 total!)
    append_box(
        pd_one_v,
        pd_one_f,
        -0.45,
        0.45,
        y_ef - 0.45,
        y_ef + 0.25,
        z_roof + ped_h + roof_t,
        z_roof + ped_h + roof_t + 1.15,
    )
    for sx in (-1.0, 1.0):
        ax = sx * (0.5 * ped_span - 0.65)
        append_box(
            pd_one_v,
            pd_one_f,
            ax - 0.36,
            ax + 0.36,
            y_ef - 0.42,
            y_ef + 0.20,
            z_roof + roof_t,
            z_roof + roof_t + 0.95,
        )
    for k in range(4):
        _rotate_z_into(v_ped, f_ped, pd_one_v, pd_one_f, k * 0.5 * math.pi)

    # 7. Pyramidal Hip Roof, Central Drum, Stepped Saucer Dome & Cupola Lantern
    v_dom, f_dom = [], []
    z_hip0 = z_roof + 1.55
    z_hip1 = z_hip0 + 3.4
    append_molded_box(v_dom, f_dom, [(bhw + 0.45, bhw + 0.45, z_hip0), (5.8, 5.8, z_hip1)])
    # Cylindrical rotunda drum + cornice + 5-stepped saucer dome + cupola lantern
    drum_r = 6.2
    z_dr0 = z_hip0 + 1.8
    z_dr1 = z_hip1 + 1.6
    dome_prof: list[tuple[float, float]] = [
        (drum_r, z_dr0),
        (drum_r, z_dr1),
        (drum_r + 0.38, z_dr1 + 0.30),
        (drum_r + 0.38, z_dr1 + 0.65),
    ]
    # 4 classical Roman exterior saucer steps + spherical cap
    for step_i in range(4):
        r_s = drum_r - 0.42 * step_i
        z_s = z_dr1 + 0.65 + 0.42 * step_i
        dome_prof.append((r_s, z_s))
        dome_prof.append((r_s, z_s + 0.42))
    z_cap0 = z_dr1 + 0.65 + 1.68
    for k in range(1, 7):
        ang = (0.48 * math.pi * k) / 6.0
        r_c = (drum_r - 1.6) * math.cos(ang)
        z_c = z_cap0 + 2.35 * math.sin(ang)
        dome_prof.append((max(r_c, 1.35), z_c))
    # Crowning cupola lantern drum + conical cap
    z_lan = z_cap0 + 2.35
    dome_prof.extend(
        [
            (1.35, z_lan),
            (1.35, z_lan + 1.55),
            (1.55, z_lan + 1.75),
            (0.25, z_lan + 2.55),
        ]
    )
    append_revolved_solid(v_dom, f_dom, dome_prof, segments=32)

    raw = (
        (
            "podium_stairs",
            "Podium & Four Grand Staircases",
            "Basamento & Scalinate",
            "IfcStair",
            (0.76, 0.72, 0.65),
            v_pod,
            f_pod,
        ),
        (
            "villa_block",
            "Cubic Piano Nobile Block",
            "Corpo Cubico",
            "IfcWall",
            (0.85, 0.81, 0.74),
            v_blk,
            f_blk,
        ),
        (
            "four_porticos_shafts",
            "Four Porticos — 24 Ionic Shafts",
            "Quattro Pronai (Colonne)",
            "IfcColumn",
            (0.91, 0.87, 0.80),
            v_sh,
            f_sh,
        ),
        (
            "four_porticos_capitals",
            "Four Porticos — 24 Ionic Capitals",
            "Capitelli Ionici",
            "IfcColumn",
            (0.89, 0.81, 0.66),
            v_cap,
            f_cap,
        ),
        (
            "four_porticos_entablatures",
            "Four Portico Entablatures",
            "Trabeazioni dei Pronai",
            "IfcBeam",
            (0.84, 0.80, 0.72),
            v_ent,
            f_ent,
        ),
        (
            "four_porticos_pediments",
            "Four Pediments & 12 Acroteria",
            "Frontoni & Acroteri",
            "IfcRoof",
            (0.88, 0.84, 0.76),
            v_ped,
            f_ped,
        ),
        (
            "hip_roof_drum_dome",
            "Hip Roof, Rotunda Drum & Dome",
            "Tamburo, Cupola & Lanterna",
            "IfcRoof",
            (0.80, 0.68, 0.58),
            v_dom,
            f_dom,
        ),
    )
    return tuple(
        PalladioComponentMesh3D("la_rotonda", n, t, it, bref, ifc, col, tuple(vv), tuple(ff))
        for n, t, it, ifc, col, vv, ff in raw
    )


# ---------------------------------------------------------------------------
# 2. BASILICA PALLADIANA — SERLIANA / PALLADIAN BAY (Book III, Ch. 20 · 7 Components)
# ---------------------------------------------------------------------------


def _build_basilica_serliana() -> tuple[PalladioComponentMesh3D, ...]:
    bref = "Book III, Ch. 20"
    bay_hw = 4.6
    arch_r = 2.05
    z_plinth = 1.15
    col_h = 5.15
    z_lintel = z_plinth + col_h
    z_arch_top = z_lintel + arch_r + 0.55
    z_ent1 = z_arch_top + 1.55
    col_xs = [-arch_r - 0.36, arch_r + 0.36]
    pier_xs = [-bay_hw + 0.48, bay_hw - 0.48]

    # 1. Stepped Stylobate & Coupled Pedestals
    v_pl, f_pl = [], []
    append_box(v_pl, f_pl, -bay_hw - 0.3, bay_hw + 0.3, -1.6, 2.2, 0.0, 0.42)
    for x in (*pier_xs, *col_xs):
        append_box(v_pl, f_pl, x - 0.44, x + 0.44, -0.95, 0.65, 0.42, z_plinth)
        append_box(v_pl, f_pl, x - 0.50, x + 0.50, -1.02, 0.72, z_plinth - 0.16, z_plinth)

    # 2. Giant Outer Pilasters & Coupled Freestanding Twin Columns
    v_col, f_col = [], []
    for px in pier_xs:
        # Outer engaged giant order pier + half-column
        append_box(v_col, f_col, px - 0.46, px + 0.46, -0.78, 0.78, z_plinth, z_arch_top)
        append_revolved_solid(
            v_col,
            f_col,
            [
                (0.38, z_plinth),
                (0.38, z_plinth + 2.4),
                (0.33, z_arch_top - 0.45),
                (0.45, z_arch_top),
            ],
            segments=16,
            cx=px,
            cy=-0.78,
        )
    for cx in col_xs:
        for cy in (-0.52, 0.32):
            append_box(
                v_col, f_col, cx - 0.36, cx + 0.36, cy - 0.36, cy + 0.36, z_plinth, z_plinth + 0.18
            )
            append_fluted_shaft(
                v_col,
                f_col,
                [(0.28, z_plinth + 0.18), (0.28, z_plinth + 1.9), (0.24, z_lintel - 0.34)],
                cx=cx,
                cy=cy,
                flute_count=20,
                sharp_arris=True,
                steps_per_flute=2,
            )
            append_revolved_solid(
                v_col,
                f_col,
                [(0.24, z_lintel - 0.34), (0.34, z_lintel - 0.14), (0.36, z_lintel - 0.08)],
                segments=16,
                cx=cx,
                cy=cy,
            )
            append_box(
                v_col, f_col, cx - 0.36, cx + 0.36, cy - 0.36, cy + 0.36, z_lintel - 0.10, z_lintel
            )

    # 3. Side Flat-Lintel Architraves & Central Semicircular Arch Ring + Keystone
    v_ar, f_ar = [], []
    append_box(v_ar, f_ar, -bay_hw + 0.90, -arch_r, -0.92, 0.72, z_lintel, z_lintel + 0.52)
    append_box(v_ar, f_ar, arch_r, bay_hw - 0.90, -0.92, 0.72, z_lintel, z_lintel + 0.52)
    append_arch_ring_y(
        v_ar,
        f_ar,
        cx=0.0,
        cz=z_lintel + 0.25,
        r_inner=arch_r,
        r_outer=arch_r + 0.44,
        y0=-0.88,
        y1=0.68,
        segments=18,
    )
    # Projecting sculpted keystone at arch crown
    append_box(v_ar, f_ar, -0.26, 0.26, -1.02, 0.72, z_lintel + 0.25 + arch_r - 0.08, z_arch_top)

    # 4. Pierced Spandrel Walls with Paired Circular Renaissance Oculi!
    v_oc, f_oc = [], []
    oc_r = 0.56
    oc_z = z_lintel + 1.48
    for sx in (-1.0, 1.0):
        wx0 = -bay_hw + 0.92 if sx < 0 else arch_r + 0.10
        wx1 = -arch_r - 0.10 if sx < 0 else bay_hw - 0.92
        oc_x = 0.5 * (wx0 + wx1)
        _append_pierced_oculus_wall(
            v_oc,
            f_oc,
            x0=wx0,
            x1=wx1,
            z0=z_lintel + 0.52,
            z1=z_arch_top,
            oc_x=oc_x,
            oc_z=oc_z,
            oc_r=oc_r,
            y0=-0.52,
            y1=0.45,
            segments=16,
        )
        # Molded circular ring trim framing each oculus
        for k in range(16):
            a0 = (2.0 * math.pi * k) / 16
            a1 = (2.0 * math.pi * (k + 1)) / 16
            poly = [
                (oc_x + oc_r * math.cos(a0), oc_z + oc_r * math.sin(a0)),
                (oc_x + (oc_r + 0.12) * math.cos(a0), oc_z + (oc_r + 0.12) * math.sin(a0)),
                (oc_x + (oc_r + 0.12) * math.cos(a1), oc_z + (oc_r + 0.12) * math.sin(a1)),
                (oc_x + oc_r * math.cos(a1), oc_z + oc_r * math.sin(a1)),
            ]
            append_extruded_polygon_y(v_oc, f_oc, poly, -0.62, 0.52)

    # 5. Main Continuous Entablature (Architrave + Triglyph Frieze + Cornice)
    v_me, f_me = [], []
    append_box(v_me, f_me, -bay_hw - 0.1, bay_hw + 0.1, -1.05, 0.95, z_arch_top, z_arch_top + 0.45)
    append_box(
        v_me, f_me, -bay_hw - 0.05, bay_hw + 0.05, -0.98, 0.90, z_arch_top + 0.45, z_arch_top + 1.05
    )
    for k in range(9):
        tx = -bay_hw + 0.5 + k * ((2.0 * bay_hw - 1.0) / 8.0)
        append_box(
            v_me, f_me, tx - 0.18, tx + 0.18, -1.10, -0.98, z_arch_top + 0.45, z_arch_top + 1.05
        )
    append_molded_box(
        v_me,
        f_me,
        [
            (bay_hw + 0.10, 1.05, z_arch_top + 1.05),
            (bay_hw + 0.48, 1.42, z_arch_top + 1.28),
            (bay_hw + 0.56, 1.48, z_ent1),
        ],
    )

    # 6. Rooftop Palladian Balustrade & Crowning Pedestals
    v_bal, f_bal = [], []
    append_box(v_bal, f_bal, -bay_hw - 0.05, bay_hw + 0.05, -0.92, -0.45, z_ent1, z_ent1 + 0.24)
    append_box(
        v_bal, f_bal, -bay_hw - 0.08, bay_hw + 0.08, -0.96, -0.42, z_ent1 + 1.05, z_ent1 + 1.25
    )
    for px in pier_xs:
        append_box(v_bal, f_bal, px - 0.48, px + 0.48, -1.00, -0.38, z_ent1, z_ent1 + 1.35)
        append_revolved_solid(
            v_bal,
            f_bal,
            [
                (0.26, z_ent1 + 1.35),
                (0.14, z_ent1 + 1.65),
                (0.22, z_ent1 + 1.95),
                (0.04, z_ent1 + 2.25),
            ],
            segments=12,
            cx=px,
            cy=-0.69,
        )
    for i in range(13):
        bx = -bay_hw + 1.15 + i * ((2.0 * bay_hw - 2.30) / 12.0)
        append_revolved_solid(
            v_bal,
            f_bal,
            [
                (0.11, z_ent1 + 0.24),
                (0.07, z_ent1 + 0.44),
                (0.13, z_ent1 + 0.72),
                (0.08, z_ent1 + 0.92),
                (0.11, z_ent1 + 1.05),
            ],
            segments=10,
            cx=bx,
            cy=-0.69,
        )

    # 7. Loggia Floor Deck & Inner Vaulted Gallery Backing
    v_gal, f_gal = [], []
    append_box(v_gal, f_gal, -bay_hw, bay_hw, 0.72, 3.6, 0.0, 0.42)
    append_box(v_gal, f_gal, -bay_hw, bay_hw, 3.1, 3.6, 0.42, z_ent1)
    append_box(v_gal, f_gal, -bay_hw, bay_hw, 0.72, 3.6, z_arch_top, z_ent1)

    raw = (
        (
            "plinth_pedestals",
            "Stylobate & Coupled Pedestals",
            "Basamento & Piedistalli",
            "IfcFooting",
            (0.76, 0.72, 0.65),
            v_pl,
            f_pl,
        ),
        (
            "coupled_columns",
            "Giant Piers & Coupled Columns",
            "Pilastri & Colonne Binati",
            "IfcColumn",
            (0.91, 0.87, 0.80),
            v_col,
            f_col,
        ),
        (
            "arch_entablature",
            "Central Arch & Side Lintels",
            "Arco Serliano & Architravi",
            "IfcBeam",
            (0.89, 0.81, 0.66),
            v_ar,
            f_ar,
        ),
        (
            "spandrel_oculi",
            "Pierced Spandrel Oculi",
            "Pennacchi con Oculi",
            "IfcWall",
            (0.84, 0.80, 0.73),
            v_oc,
            f_oc,
        ),
        (
            "main_entablature",
            "Continuous Main Entablature",
            "Trabeazione Principale",
            "IfcBeam",
            (0.86, 0.82, 0.74),
            v_me,
            f_me,
        ),
        (
            "attic_balustrade",
            "Rooftop Balustrade & Finials",
            "Balaustra & Pinnacoli",
            "IfcRailing",
            (0.88, 0.84, 0.76),
            v_bal,
            f_bal,
        ),
        (
            "gallery_vault",
            "Loggia Floor & Gallery Wall",
            "Pavimento & Galleria",
            "IfcSlab",
            (0.78, 0.74, 0.67),
            v_gal,
            f_gal,
        ),
    )
    return tuple(
        PalladioComponentMesh3D("basilica_serliana", n, t, it, bref, ifc, col, tuple(vv), tuple(ff))
        for n, t, it, ifc, col, vv, ff in raw
    )


# ---------------------------------------------------------------------------
# 3. CISMONE WOODEN TRUSS BRIDGE (Book III, Ch. 7 · 6 Timber Engineering Components)
# ---------------------------------------------------------------------------


def _build_cismone_bridge() -> tuple[PalladioComponentMesh3D, ...]:
    bref = "Book III, Ch. 7"
    span_h = 14.0  # 28 m clear span (100 Vicentine feet ~ 35 m scaled cleanly)
    bw = 3.2  # half-width of bridge carriageway
    z_deck = 3.6
    truss_h = 4.2

    # 1. Stepped Masonry River Abutments
    v_ab, f_ab = [], []
    for sx in (-1.0, 1.0):
        x0 = -span_h - 3.6 if sx < 0 else span_h
        x1 = -span_h if sx < 0 else span_h + 3.6
        append_box(v_ab, f_ab, x0, x1, -bw - 0.8, bw + 0.8, 0.0, z_deck)
        append_box(v_ab, f_ab, x0 - 0.3 * sx, x1 + 0.3 * sx, -bw - 1.1, bw + 1.1, 0.0, 1.2)
        # Wing parapet walls on abutments
        for sy in (-1.0, 1.0):
            append_box(v_ab, f_ab, x0, x1, sy * bw - 0.32, sy * bw + 0.32, z_deck, z_deck + 1.1)

    # 2. Carriageway Timber Deck & Transverse Floor Joists
    v_dk, f_dk = [], []
    append_box(
        v_dk, f_dk, -span_h - 0.8, span_h + 0.8, -bw + 0.35, bw - 0.35, z_deck, z_deck + 0.30
    )
    for k in range(11):
        jx = -span_h + k * (2.0 * span_h / 10.0)
        append_box(v_dk, f_dk, jx - 0.18, jx + 0.18, -bw - 0.45, bw + 0.45, z_deck - 0.34, z_deck)

    # 3. Twin Heavy Horizontal Tension Bottom Chords
    v_bc, f_bc = [], []
    for sy in (-1.0, 1.0):
        yc = sy * bw
        append_box(
            v_bc, f_bc, -span_h - 1.2, span_h + 1.2, yc - 0.24, yc + 0.24, z_deck, z_deck + 0.46
        )

    # 4. Sloped Top Compression Chords & Horizontal Collar Straining Beam
    v_tc, f_tc = [], []
    z_top = z_deck + truss_h
    knee_x = 0.55 * span_h
    for sy in (-1.0, 1.0):
        y0, y1 = sy * bw - 0.22, sy * bw + 0.22
        _append_beam_y_slab(v_tc, f_tc, (-span_h, z_deck + 0.35), (-knee_x, z_top), 0.42, y0, y1)
        _append_beam_y_slab(v_tc, f_tc, (-knee_x, z_top), (knee_x, z_top), 0.44, y0, y1)
        _append_beam_y_slab(v_tc, f_tc, (knee_x, z_top), (span_h, z_deck + 0.35), 0.42, y0, y1)

    # 5. King/Queen Vertical Hanger Posts & Diagonal Compression Braces (Triangulated Truss!)
    v_kp, f_kp = [], []
    panel_xs = [-span_h + i * (2.0 * span_h / 6.0) for i in range(1, 6)]
    for sy in (-1.0, 1.0):
        y0, y1 = sy * bw - 0.18, sy * bw + 0.18
        for px in panel_xs:
            # Interpolate truss top height at px
            if abs(px) <= knee_x:
                zt = z_top
            else:
                frac = (span_h - abs(px)) / (span_h - knee_x)
                zt = z_deck + 0.35 + frac * (z_top - z_deck - 0.35)
            append_box(v_kp, f_kp, px - 0.16, px + 0.16, y0, y1, z_deck - 0.32, zt + 0.10)
        # Diagonal Palladian counter-braces across the 4 interior bays
        for i in range(len(panel_xs) - 1):
            x_a, x_b = panel_xs[i], panel_xs[i + 1]
            _append_beam_y_slab(
                v_kp, f_kp, (x_a, z_deck + 0.45), (x_b, z_top - 0.15), 0.26, y0 + 0.03, y1 - 0.03
            )
            _append_beam_y_slab(
                v_kp, f_kp, (x_a, z_top - 0.15), (x_b, z_deck + 0.45), 0.26, y0 + 0.03, y1 - 0.03
            )
        # Top tie beams linking left and right trusses overhead
    # Vertical end-portal posts supporting roof eaves cleanly onto the masonry abutments
    for sx in (-1.0, 1.0):
        ex = sx * (span_h - 0.15)
        for sy in (-1.0, 1.0):
            append_box(
                v_kp,
                f_kp,
                ex - 0.18,
                ex + 0.18,
                sy * bw - 0.18,
                sy * bw + 0.18,
                z_deck,
                z_top + 0.30,
            )
        append_box(
            v_kp, f_kp, ex - 0.18, ex + 0.18, -bw - 0.3, bw + 0.3, z_top + 0.10, z_top + 0.38
        )
    for px in panel_xs:
        if abs(px) <= knee_x + 0.5:
            append_box(
                v_kp, f_kp, px - 0.16, px + 0.16, -bw - 0.3, bw + 0.3, z_top + 0.10, z_top + 0.38
            )

    # 6. Sheltering Venetian Timber Bridge Roof seated directly on the portal & overhead tie-beams
    v_rf, f_rf = [], []
    z_eave = z_top + 0.32
    ridge_h = 1.75
    roof_t = 0.22
    for sx_s in (-1.0, 1.0):
        p_eave_y = sx_s * (bw + 0.90)
        yv = [
            (p_eave_y, z_eave),
            (0.0, z_eave + ridge_h),
            (0.0, z_eave + ridge_h + roof_t),
            (p_eave_y, z_eave + roof_t),
        ]
        if sx_s > 0:
            yv = [
                (0.0, z_eave + ridge_h),
                (p_eave_y, z_eave),
                (p_eave_y, z_eave + roof_t),
                (0.0, z_eave + ridge_h + roof_t),
            ]
        tmp_v, tmp_f = [], []
        append_extruded_polygon_y(tmp_v, tmp_f, yv, -span_h - 0.6, span_h + 0.6)
        _rotate_z_into(v_rf, f_rf, tmp_v, tmp_f, 0.5 * math.pi)

    raw = (
        (
            "stone_abutments",
            "Masonry River Abutments",
            "Spalle in Pietra",
            "IfcFooting",
            (0.76, 0.72, 0.65),
            v_ab,
            f_ab,
        ),
        (
            "deck_and_joists",
            "Carriageway Deck & Joists",
            "Impalcato & Traverse",
            "IfcSlab",
            (0.78, 0.64, 0.46),
            v_dk,
            f_dk,
        ),
        (
            "bottom_chords",
            "Tension Bottom Tie-Beams",
            "Catene Inferiori",
            "IfcBeam",
            (0.72, 0.55, 0.36),
            v_bc,
            f_bc,
        ),
        (
            "top_chords_rafters",
            "Compression Top Chords",
            "Puntoni Superiori",
            "IfcBeam",
            (0.82, 0.66, 0.44),
            v_tc,
            f_tc,
        ),
        (
            "king_queen_posts",
            "King/Queen Hangers & Struts",
            "Colonnette & Saette",
            "IfcMember",
            (0.90, 0.74, 0.42),
            v_kp,
            f_kp,
        ),
        (
            "covered_roof",
            "Venetian Timber Roof Canopy",
            "Tetto di Copertura",
            "IfcRoof",
            (0.72, 0.46, 0.36),
            v_rf,
            f_rf,
        ),
    )
    return tuple(
        PalladioComponentMesh3D("cismone_bridge", n, t, it, bref, ifc, col, tuple(vv), tuple(ff))
        for n, t, it, ifc, col, vv, ff in raw
    )


# ---------------------------------------------------------------------------
# 4. THE PANTHEON, ROME — PALLADIO SURVEY (Book IV, Ch. 20 · 7 Components)
# ---------------------------------------------------------------------------


def _build_pantheon_rome() -> tuple[PalladioComponentMesh3D, ...]:
    bref = "Book IV, Ch. 20"
    # Authentic Hadrianic proportions at 1:2 scale (21.6 m inner dia, 28 m outer drum!)
    r_in = 10.8
    r_out = 13.8
    z_pod = 1.2
    z_drum1 = z_pod + 15.6
    y_rot_c = 10.5  # rotunda center Y (portico projects toward -Y)
    port_hw = 8.4
    y_int_b = y_rot_c - 10.6
    y_int_f = y_int_b - 4.4
    y_port_f = y_int_f - 7.8
    col_h = 7.4
    z_ent = z_pod + col_h
    ent_h = 1.95
    z_ped = z_ent + ent_h

    # 1. Portico Podium Steps & Rotunda Foundation Ring
    v_pod, f_pod = [], []
    append_box(
        v_pod, f_pod, -port_hw - 0.6, port_hw + 0.6, y_port_f - 1.2, y_int_b + 1.0, 0.0, z_pod
    )
    append_revolved_solid(
        v_pod, f_pod, [(r_out + 0.8, 0.0), (r_out + 0.8, z_pod)], segments=36, cx=0.0, cy=y_rot_c
    )

    # 2. Hollow Circular Rotunda Drum with 3 Classical Cornice String-Courses!
    v_dr, f_dr = [], []
    drum_profile = [
        (r_in, r_out, z_pod),
        (r_in, r_out, z_pod + 5.8),
        (r_in, r_out + 0.42, z_pod + 6.05),
        (r_in, r_out + 0.42, z_pod + 6.45),
        (r_in, r_out, z_pod + 6.60),
        (r_in, r_out, z_pod + 10.8),
        (r_in, r_out + 0.45, z_pod + 11.05),
        (r_in, r_out + 0.45, z_pod + 11.50),
        (r_in, r_out, z_pod + 11.65),
        (r_in, r_out, z_drum1 - 0.85),
        (r_in, r_out + 0.62, z_drum1 - 0.45),
        (r_in, r_out + 0.62, z_drum1),
    ]
    append_ring_wall(v_dr, f_dr, drum_profile, segments=36, cx=0.0, cy=y_rot_c)

    # 3. Intermediate Avant-Corps Block with Iconic Upper "Second Pediment"!
    v_int, f_int = [], []
    append_box(
        v_int, f_int, -port_hw - 0.35, port_hw + 0.35, y_int_f, y_int_b + 1.5, z_pod, z_drum1 - 0.2
    )
    append_box(
        v_int,
        f_int,
        -port_hw - 0.72,
        port_hw + 0.72,
        y_int_f - 0.35,
        y_int_b + 1.6,
        z_drum1 - 1.0,
        z_drum1 - 0.1,
    )
    # Upper blind triangular pediment on the intermediate block
    append_triangular_prism(
        v_int,
        f_int,
        -port_hw - 0.70,
        port_hw + 0.70,
        y_int_f - 0.38,
        y_int_b + 1.4,
        z_drum1 - 0.1,
        z_drum1 + 3.4,
    )

    # 4. Octastyle Portico — 16 Monolithic Shafts (8 front + 4 + 4 triple-aisle inner!)
    v_sh, f_sh = [], []
    front_xs = [-port_hw + 0.85 + i * ((2.0 * port_hw - 1.7) / 7.0) for i in range(8)]
    inner_xs = [front_xs[0], front_xs[2], front_xs[5], front_xs[7]]
    col_pts = [(x, y_port_f + 0.7) for x in front_xs]
    col_pts.extend((x, y_port_f + 3.4) for x in inner_xs)
    col_pts.extend((x, y_port_f + 6.1) for x in inner_xs)

    r_b, r_t = 0.40, 0.35
    z_s0 = z_pod + 0.42
    z_s1 = z_ent - 0.92
    for cx, cy in col_pts:
        append_box(v_sh, f_sh, cx - 0.56, cx + 0.56, cy - 0.56, cy + 0.56, z_pod, z_pod + 0.20)
        append_revolved_solid(
            v_sh,
            f_sh,
            [(0.50, z_pod + 0.20), (0.52, z_pod + 0.32), (0.42, z_s0)],
            segments=14,
            cx=cx,
            cy=cy,
        )
        # Roman Pantheon shafts are smooth monolithic Egyptian granite!
        append_revolved_solid(
            v_sh,
            f_sh,
            [
                (r_b, z_s0),
                (r_b, z_s0 + 0.33 * (z_s1 - z_s0)),
                (r_t, z_s1 - 0.12),
                (r_t * 1.07, z_s1 - 0.05),
                (r_t, z_s1),
            ],
            segments=16,
            cx=cx,
            cy=cy,
        )

    # 5. 16 Sculpted Corinthian Capitals
    v_cap, f_cap = [], []
    for cx, cy in col_pts:
        append_revolved_solid(
            v_cap,
            f_cap,
            [(r_t, z_s1), (r_t * 1.12, z_s1 + 0.45), (r_t * 1.32, z_ent - 0.18)],
            segments=14,
            cx=cx,
            cy=cy,
        )
        append_concave_abacus(
            v_cap, f_cap, half_width=0.58, concavity=0.09, z0=z_ent - 0.18, z1=z_ent, cx=cx, cy=cy
        )

    # 6. Octastyle Entablature & Steep Roman Recessed Triangular Pediment
    v_ep, f_ep = [], []
    append_box(v_ep, f_ep, -port_hw, port_hw, y_port_f, y_int_f + 0.2, z_ent, z_ent + 0.62)
    append_box(
        v_ep,
        f_ep,
        -port_hw + 0.08,
        port_hw - 0.08,
        y_port_f + 0.08,
        y_int_f + 0.2,
        z_ent + 0.62,
        z_ent + 1.32,
    )
    append_box(
        v_ep,
        f_ep,
        -port_hw - 0.55,
        port_hw + 0.55,
        y_port_f - 0.55,
        y_int_f + 0.2,
        z_ent + 1.32,
        z_ped,
    )
    ped_span = 2.0 * (port_hw + 0.65)
    ped_h = 3.85  # Steep Roman Pantheon gable (~23 deg)
    roof_t = 0.42
    append_triangular_prism(
        v_ep,
        f_ep,
        -port_hw - 0.06,
        port_hw + 0.06,
        y_port_f + 0.10,
        y_int_f + 0.2,
        z_ped,
        z_ped + ped_h * 0.94,
    )
    left_s = [
        (-0.5 * ped_span, z_ped),
        (0.0, z_ped + ped_h),
        (0.0, z_ped + ped_h + roof_t),
        (-0.5 * ped_span, z_ped + roof_t),
    ]
    right_s = [
        (0.0, z_ped + ped_h),
        (0.5 * ped_span, z_ped),
        (0.5 * ped_span, z_ped + roof_t),
        (0.0, z_ped + ped_h + roof_t),
    ]
    append_extruded_polygon_y(v_ep, f_ep, left_s, y_port_f - 0.62, y_int_f + 0.4)
    append_extruded_polygon_y(v_ep, f_ep, right_s, y_port_f - 0.62, y_int_f + 0.4)

    # 7. Hadrianic 7-Stepped Dome Shell with Real Open Circular Oculus!
    v_dm, f_dm = [], []
    # Smooth spherical interior cavity from r_in=10.8 up to open oculus r_oc=2.4;
    # Exterior has Hadrian's 7 compression step rings then smooth upper dome to oculus collar!
    dome_stations: list[tuple[float, float, float]] = []
    # 7 exterior stepped rings covering lower half of dome
    for s in range(7):
        frac0 = s / 14.0
        frac1 = (s + 1) / 14.0
        ang0 = 0.46 * math.pi * frac0
        ang1 = 0.46 * math.pi * frac1
        r_in_0 = max(2.4, r_in * math.cos(ang0))
        r_in_1 = max(2.4, r_in * math.cos(ang1))
        r_ext = r_out - 0.44 * s
        z0 = z_drum1 + 0.42 * s
        z1 = z_drum1 + 0.42 * (s + 1)
        dome_stations.append((r_in_0, r_ext, z0))
        dome_stations.append((r_in_1, r_ext, z1))
    # Smooth upper hemispherical dome shell up to the open oculus compression ring
    z_step_top = z_drum1 + 7 * 0.42
    r_step_top = r_out - 7 * 0.44
    for k in range(1, 9):
        t = k / 8.0
        th = (0.24 + 0.64 * t) * (0.5 * math.pi)
        r_i = max(2.35, r_in * math.cos(th))
        r_o = max(2.95, r_step_top * math.cos(0.5 * math.pi * t * 0.80))
        if r_o <= r_i + 0.45:
            r_o = r_i + 0.45
        z_v = z_step_top + 4.8 * math.sin(0.5 * math.pi * t)
        dome_stations.append((r_i, r_o, z_v))
    # Oculus bronze-style compression collar lip
    z_oc = dome_stations[-1][2]
    dome_stations.append((2.35, 3.15, z_oc + 0.35))
    append_ring_wall(v_dm, f_dm, dome_stations, segments=36, cx=0.0, cy=y_rot_c)

    raw = (
        (
            "crepidoma_podium",
            "Portico Podium & Rotunda Base",
            "Basamento & Crepidoma",
            "IfcSlab",
            (0.76, 0.72, 0.65),
            v_pod,
            f_pod,
        ),
        (
            "rotunda_drum",
            "Ringed Circular Rotunda Drum",
            "Tamburo Circolare",
            "IfcWall",
            (0.83, 0.78, 0.70),
            v_dr,
            f_dr,
        ),
        (
            "intermediate_block",
            "Double-Pediment Avant-Corps",
            "Avancorpo & Secondo Frontone",
            "IfcWall",
            (0.85, 0.80, 0.73),
            v_int,
            f_int,
        ),
        (
            "octastyle_portico_shafts",
            "Octastyle Portico — 16 Shafts",
            "Pronao Ottastilo (16 Colonne)",
            "IfcColumn",
            (0.78, 0.75, 0.72),
            v_sh,
            f_sh,
        ),
        (
            "octastyle_portico_capitals",
            "16 Corinthian Capitals",
            "Capitelli Corinzi",
            "IfcColumn",
            (0.90, 0.82, 0.67),
            v_cap,
            f_cap,
        ),
        (
            "portico_entablature_pediment",
            "Portico Entablature & Pediment",
            "Trabeazione & Frontone",
            "IfcRoof",
            (0.88, 0.84, 0.76),
            v_ep,
            f_ep,
        ),
        (
            "stepped_coffered_dome",
            "7-Stepped Dome & Open Oculus",
            "Cupola a Gradoni & Oculo",
            "IfcRoof",
            (0.80, 0.76, 0.69),
            v_dm,
            f_dm,
        ),
    )
    return tuple(
        PalladioComponentMesh3D("pantheon_rome", n, t, it, bref, ifc, col, tuple(vv), tuple(ff))
        for n, t, it, ifc, col, vv, ff in raw
    )


_BUILDERS = {
    "la_rotonda": _build_la_rotonda,
    "basilica_serliana": _build_basilica_serliana,
    "cismone_bridge": _build_cismone_bridge,
    "pantheon_rome": _build_pantheon_rome,
}


def build_monument_components_3d(
    monument_slug: str = "la_rotonda",
) -> tuple[PalladioComponentMesh3D, ...]:
    """Build all individually watertight 3D components of a Palladian monument."""
    if monument_slug not in _BUILDERS:
        raise ValueError(f"Unknown monument {monument_slug!r}; expected {sorted(_BUILDERS)}")
    return _BUILDERS[monument_slug]()


def build_monument_mesh_3d(monument_slug: str = "la_rotonda") -> PalladioMonumentMesh3D:
    """Assemble all watertight components of one Palladian monument into one mesh."""
    comps = build_monument_components_3d(monument_slug)
    all_verts: list[Vec3] = []
    all_faces: list[Tri] = []
    groups: dict[str, tuple[int, int]] = {}
    for comp in comps:
        v_off = len(all_verts)
        f0 = len(all_faces)
        all_verts.extend(comp.vertices)
        for a, b, c in comp.faces:
            all_faces.append((a + v_off, b + v_off, c + v_off))
        groups[comp.name] = (f0, len(all_faces))
    return PalladioMonumentMesh3D(
        monument_slug=monument_slug,
        vertices=tuple(all_verts),
        faces=tuple(all_faces),
        part_groups=groups,
        components=comps,
    )


def export_monument_mtl(monument_slug: str = "la_rotonda") -> str:
    """Generate Wavefront ``.mtl`` material library for one Palladian monument."""
    comps = build_monument_components_3d(monument_slug)
    lines = [f"# Andrea Palladio (1570) — {monument_slug} Monument Materials"]
    for comp in comps:
        r, g, b = comp.color_rgb
        lines.extend(
            [
                f"newmtl {comp.name}",
                f"Ka {r * 0.25:.3f} {g * 0.25:.3f} {b * 0.25:.3f}",
                f"Kd {r:.3f} {g:.3f} {b:.3f}",
                "Ks 0.14 0.13 0.12",
                "Ns 32.0",
                "",
            ]
        )
    return "\n".join(lines)


def export_monument_obj(mesh: PalladioMonumentMesh3D) -> str:
    """Serialize a multi-component :class:`PalladioMonumentMesh3D` to Wavefront ``.obj``."""
    lines = [
        f"# Andrea Palladio (1570) 3D Monument ({mesh.monument_slug})",
        f"mtllib palladio_{mesh.monument_slug}.mtl",
    ]
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
    for gname, (start, end) in mesh.part_groups.items():
        lines.append(f"g {gname}")
        lines.append(f"usemtl {gname}")
        for a, b, c in mesh.faces[start:end]:
            lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def export_monument_webgl_scene(monument_slug: str = "la_rotonda") -> dict[str, Any]:
    """Export a zero-dependency WebGL2 JSON bundle for one Palladian monument."""
    spec = MONUMENT_CATALOG[monument_slug]
    comps = build_monument_components_3d(monument_slug)
    packed = [pack_component_webgl(c, explode_step=idx) for idx, c in enumerate(comps)]
    unit = 2.6 if monument_slug in {"la_rotonda", "pantheon_rome"} else 1.4
    return {
        "schema": "phiarchitect.palladio.webgl2.v1",
        "mode": "single_monument",
        "subject": monument_slug,
        "title": f"Palladio (1570) — {spec.title}",
        "subtitle": f"{spec.book_ref} · {spec.scale_label}",
        "explode_unit_m": unit,
        "components": packed,
    }


def export_all_monuments_webgl_scene() -> dict[str, Any]:
    """Export a combined 2×2 WebGL2 architectural campus of all 4 Palladian monuments."""
    placements = [
        ("la_rotonda", -28.0, -24.0),
        ("basilica_serliana", 24.0, -24.0),
        ("cismone_bridge", -26.0, 24.0),
        ("pantheon_rome", 26.0, 22.0),
    ]
    packed: list[dict[str, Any]] = []
    for slug, x_off, y_off in placements:
        comps = build_monument_components_3d(slug)
        for idx, c in enumerate(comps):
            packed.append(pack_component_webgl(c, x_offset=x_off, y_offset=y_off, explode_step=idx))
    return {
        "schema": "phiarchitect.palladio.webgl2.v1",
        "mode": "four_monuments_campus",
        "subject": "all_monuments",
        "title": "Andrea Palladio (Books II–IV) — Four Iconic Monuments (27 Components)",
        "subtitle": "La Rotonda · Basilica Palladiana Serliana · Cismone Truss Bridge · Pantheon",
        "explode_unit_m": 2.2,
        "components": packed,
    }


def export_monument_ingetrazo_spec(mesh: PalladioMonumentMesh3D) -> dict[str, Any]:
    """Export structured IngeTrazo BIM/IFC v1 descriptor for one Palladian monument."""
    unpaired, non_manifold = verify_watertight(mesh)  # type: ignore[arg-type]
    return {
        "schema": "ingetrazo.ifc_palladio_monument.v1",
        "source": "phiarchitect/palladio",
        "ifc_entity": "IfcBuilding",
        "monument": mesh.monument_slug,
        "watertight": unpaired == 0 and non_manifold == 0,
        "mesh_stats": {
            "components": len(mesh.components),
            "vertices": len(mesh.vertices),
            "faces": len(mesh.faces),
            "unpaired_edges": unpaired,
            "non_manifold_edges": non_manifold,
        },
        "ifc_elements": [
            {
                "part": c.name,
                "title": c.title,
                "ifc_class": c.ifc_class,
                "vertices": len(c.vertices),
                "faces": len(c.faces),
                "watertight": verify_watertight(c) == (0, 0),
            }
            for c in mesh.components
        ],
    }


def export_monument_freecad_spec(mesh: PalladioMonumentMesh3D) -> dict[str, Any]:
    """Export parametric FreeCAD ``phi-WORKS/maker`` spec for one Palladian monument."""
    return {
        "schema": "phi_works.maker.palladio_monument.v1",
        "units": "m",
        "monument": mesh.monument_slug,
        "components": list(mesh.part_groups.keys()),
        "part_face_ranges": {k: list(v) for k, v in mesh.part_groups.items()},
    }
