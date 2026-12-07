"""Watertight 9-component 3D solid models for Andrea Palladio's Five Classical Orders (Book I).

Models all **5 Palladian Orders** (*Tuscan, Doric, Ionic, Corinthian, Composite* — Book I,
Ch. 14–18, using Palladio's full-diameter ``D = 60'`` module), each decomposed into **9
individually watertight 2-manifold architectural components** (**45 closed solids total**):

1. ``pedestal_base`` — Molded pedestal base plinth & torus/cyma
2. ``pedestal_dado`` — Pedestal die (plain cube for Tuscan; recessed panels for Doric–Composite)
3. ``pedestal_cornice`` — Molded pedestal cap cornice
4. ``column_base`` — Molded Attic/Tuscan/Corinthian column base
5. ``column_shaft`` — Tapered entasis shaft (smooth Tuscan, 20 sharp Doric, 24 Ionic/Corinthian)
6. ``column_capital`` — Sculpted order capital (Tuscan ovolo, Doric annulets, Palladio Book I
   Ch. 16 Ionic volute, Corinthian 16 acanthus leaves & concave abacus, Composite diagonal volutes)
7. ``architrave`` — Order-authentic epistyle (3-fascia Ionic/Corinthian, Doric taenia/guttae)
8. ``frieze`` — Order frieze (Doric triglyphs & metope phiale medallions, pulvinated Ionic)
9. ``cornice`` — Projecting cornice (Doric mutules, Ionic dentils, Corinthian/Composite modillions)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from .mesh_primitives import (
    Tri,
    Vec3,
    append_acanthus_leaf,
    append_box,
    append_concave_abacus,
    append_cylinder_axis_y,
    append_fluted_shaft,
    append_molded_box,
    append_revolved_solid,
    append_volute_scroll,
    compute_crease_edges,
)
from .mesh_primitives import verify_watertight as _verify_raw_watertight
from .orders_2d import PALLADIO_ORDERS

__all__ = [
    "ORDER_COMPONENT_ORDER",
    "PalladioComponentMesh3D",
    "PalladioOrderMesh3D",
    "build_palladio_order_components_3d",
    "build_palladio_order_mesh_3d",
    "export_all_orders_webgl_scene",
    "export_component_obj",
    "export_order_freecad_spec",
    "export_order_ingetrazo_spec",
    "export_order_mtl",
    "export_order_obj",
    "export_order_webgl_scene",
    "verify_watertight",
]

ORDER_COMPONENT_ORDER: tuple[str, ...] = (
    "pedestal_base",
    "pedestal_dado",
    "pedestal_cornice",
    "column_base",
    "column_shaft",
    "column_capital",
    "architrave",
    "frieze",
    "cornice",
)

_COMP_META: dict[str, tuple[str, str, str, tuple[float, float, float]]] = {
    "pedestal_base": ("Pedestal Base", "Basamento", "IfcFooting", (0.76, 0.72, 0.65)),
    "pedestal_dado": ("Pedestal Dado", "Dado del Piedistallo", "IfcFooting", (0.81, 0.77, 0.70)),
    "pedestal_cornice": ("Pedestal Cornice", "Cimasa", "IfcFooting", (0.85, 0.81, 0.73)),
    "column_base": ("Column Base", "Base della Colonna", "IfcColumn", (0.87, 0.83, 0.76)),
    "column_shaft": ("Column Shaft", "Fusto della Colonna", "IfcColumn", (0.91, 0.87, 0.80)),
    "column_capital": ("Sculpted Capital", "Capitello", "IfcColumn", (0.89, 0.81, 0.66)),
    "architrave": ("Architrave", "Architrave", "IfcBeam", (0.85, 0.81, 0.73)),
    "frieze": ("Frieze", "Fregio", "IfcBeam", (0.80, 0.75, 0.67)),
    "cornice": ("Cornice", "Cornice", "IfcBeam", (0.88, 0.84, 0.76)),
}


@dataclass(frozen=True, slots=True)
class PalladioComponentMesh3D:
    """Single watertight 2-manifold 3D component inside a Palladian order or monument."""

    subject_slug: str
    name: str
    title: str
    italian_name: str
    book_ref: str
    ifc_class: str
    color_rgb: tuple[float, float, float]
    vertices: tuple[Vec3, ...]
    faces: tuple[Tri, ...]
    z_start_m: float = 0.0
    z_end_m: float = 0.0


@dataclass(frozen=True, slots=True)
class PalladioOrderMesh3D:
    """Watertight 9-component 3D mesh of one Palladian Classical Order (meters)."""

    order_slug: str
    diameter_mm: Fraction
    vertices: tuple[Vec3, ...]
    faces: tuple[Tri, ...]
    part_groups: dict[str, tuple[int, int]]
    components: tuple[PalladioComponentMesh3D, ...]


def verify_watertight(
    mesh: PalladioOrderMesh3D | PalladioComponentMesh3D,
) -> tuple[int, int]:
    """Verify strict 2-manifold watertightness (``(0, 0)`` = zero open or non-manifold edges)."""
    return _verify_raw_watertight(mesh.vertices, mesh.faces)


def build_palladio_order_components_3d(
    order_slug: str = "ionic",
    *,
    diameter_mm: Fraction = Fraction(600),
) -> tuple[PalladioComponentMesh3D, ...]:
    """Build all 9 individually watertight 3D components of one Palladian Order (Book I).

    Args:
        order_slug: Key in :data:`PALLADIO_ORDERS`.
        diameter_mm: Lower column diameter ``D = 60'`` in millimeters (default ``600 mm``).

    Returns:
        Ordered tuple of 9 closed 2-manifold :class:`PalladioComponentMesh3D` solids.
    """
    if order_slug not in PALLADIO_ORDERS:
        raise ValueError(f"Unknown Palladio order {order_slug!r}")
    spec = PALLADIO_ORDERS[order_slug]
    d = float(diameter_mm) / 1000.0
    r_bot = 0.5 * d
    r_top = r_bot * float(spec.upper_diameter_ratio)

    ped_h = float(spec.pedestal_d) * d
    base_h = float(spec.column_base_d) * d
    shaft_h = float(spec.column_shaft_d) * d
    cap_h = float(spec.column_capital_d) * d
    arch_h = float(spec.architrave_d) * d
    frieze_h = float(spec.frieze_d) * d
    corn_h = float(spec.cornice_d) * d

    # Vertical split of pedestal into base (24%), dado (58%), cornice (18%)
    pb_h = 0.24 * ped_h
    pd_h = 0.58 * ped_h
    pc_h = ped_h - pb_h - pd_h
    dado_hw = 0.72 * d

    z_pb0, z_pb1 = 0.0, pb_h
    z_pd0, z_pd1 = z_pb1, z_pb1 + pd_h
    z_pc0, z_pc1 = z_pd1, ped_h
    z_cb0, z_cb1 = ped_h, ped_h + base_h
    z_sh0, z_sh1 = z_cb1, z_cb1 + shaft_h
    z_ca0, z_ca1 = z_sh1, z_sh1 + cap_h
    z_ar0, z_ar1 = z_ca1, z_ca1 + arch_h
    z_fr0, z_fr1 = z_ar1, z_ar1 + frieze_h
    z_co0, z_co1 = z_fr1, z_fr1 + corn_h

    built: list[tuple[str, list[Vec3], list[Tri], float, float]] = []

    # 1. Pedestal Base
    v, f = [], []
    if order_slug == "tuscan":
        append_box(v, f, -0.78 * d, 0.78 * d, -0.78 * d, 0.78 * d, z_pb0, z_pb1)
    else:
        append_molded_box(
            v,
            f,
            [
                (0.92 * d, 0.92 * d, z_pb0),
                (0.92 * d, 0.92 * d, z_pb0 + 0.45 * pb_h),
                (0.84 * d, 0.84 * d, z_pb0 + 0.72 * pb_h),
                (dado_hw, dado_hw, z_pb1),
            ],
        )
    built.append(("pedestal_base", v, f, z_pb0, z_pb1))

    # 2. Pedestal Dado
    v, f = [], []
    append_box(v, f, -dado_hw, dado_hw, -dado_hw, dado_hw, z_pd0, z_pd1)
    if order_slug != "tuscan":
        # Subtle classical recessed tablet frame on all 4 faces
        fr_t = 0.04 * d
        fr_w = dado_hw * 0.76
        for sign in (-1.0, 1.0):
            y0, y1 = (-dado_hw - fr_t, -dado_hw) if sign < 0 else (dado_hw, dado_hw + fr_t)
            append_box(v, f, -fr_w, fr_w, y0, y1, z_pd0 + 0.14 * pd_h, z_pd1 - 0.14 * pd_h)
            x0, x1 = (-dado_hw - fr_t, -dado_hw) if sign < 0 else (dado_hw, dado_hw + fr_t)
            append_box(v, f, x0, x1, -fr_w, fr_w, z_pd0 + 0.14 * pd_h, z_pd1 - 0.14 * pd_h)
    built.append(("pedestal_dado", v, f, z_pd0, z_pd1))

    # 3. Pedestal Cornice
    v, f = [], []
    if order_slug == "tuscan":
        append_box(v, f, -0.78 * d, 0.78 * d, -0.78 * d, 0.78 * d, z_pc0, z_pc1)
    else:
        append_molded_box(
            v,
            f,
            [
                (dado_hw, dado_hw, z_pc0),
                (0.84 * d, 0.84 * d, z_pc0 + 0.35 * pc_h),
                (0.92 * d, 0.92 * d, z_pc0 + 0.75 * pc_h),
                (0.86 * d, 0.86 * d, z_pc1),
            ],
        )
    built.append(("pedestal_cornice", v, f, z_pc0, z_pc1))

    # 4. Column Base
    v, f = [], []
    pl_hw = 0.68 * d
    append_box(v, f, -pl_hw, pl_hw, -pl_hw, pl_hw, z_cb0, z_cb0 + 0.34 * base_h)
    if order_slug == "tuscan":
        bprof = [
            (0.64 * d, z_cb0 + 0.34 * base_h),
            (0.67 * d, z_cb0 + 0.62 * base_h),
            (0.58 * d, z_cb0 + 0.86 * base_h),
            (0.52 * d, z_cb1),
        ]
    else:
        bprof = [
            (0.65 * d, z_cb0 + 0.34 * base_h),
            (0.68 * d, z_cb0 + 0.50 * base_h),
            (0.56 * d, z_cb0 + 0.68 * base_h),
            (0.62 * d, z_cb0 + 0.84 * base_h),
            (0.52 * d, z_cb1),
        ]
    append_revolved_solid(v, f, bprof, segments=22)
    built.append(("column_base", v, f, z_cb0, z_cb1))

    # 5. Column Shaft (entasis + order fluting)
    v, f = [], []
    stations: list[tuple[float, float]] = [(r_bot * 1.06, z_sh0)]
    for t in (0.04, 1.0 / 3.0, 0.54, 0.76, 0.94):
        z = z_sh0 + t * shaft_h
        if t <= 1.0 / 3.0:
            r = r_bot
        else:
            u = (t - 1.0 / 3.0) / (2.0 / 3.0)
            r = r_bot - (r_bot - r_top) * (u * u)
        stations.append((r, z))
    stations.extend(
        [
            (r_top, z_sh1 - 0.03 * shaft_h),
            (r_top * 1.09, z_sh1 - 0.014 * shaft_h),
            (r_top, z_sh1),
        ]
    )
    append_fluted_shaft(
        v,
        f,
        stations,
        flute_count=spec.flutes,
        sharp_arris=(order_slug == "doric"),
        flute_depth_ratio=0.068,
        steps_per_flute=3,
    )
    built.append(("column_shaft", v, f, z_sh0, z_sh1))

    # 6. Sculpted Capital (all 5 orders!)
    v, f = [], []
    if order_slug == "tuscan":
        append_revolved_solid(
            v,
            f,
            [
                (r_top, z_ca0),
                (r_top, z_ca0 + 0.34 * cap_h),
                (r_top * 1.14, z_ca0 + 0.40 * cap_h),
                (r_top * 1.38, z_ca0 + 0.68 * cap_h),
            ],
            segments=22,
        )
        append_box(v, f, -0.60 * d, 0.60 * d, -0.60 * d, 0.60 * d, z_ca0 + 0.68 * cap_h, z_ca1)
    elif order_slug == "doric":
        append_revolved_solid(
            v,
            f,
            [
                (r_top, z_ca0),
                (r_top, z_ca0 + 0.30 * cap_h),
                (r_top * 1.12, z_ca0 + 0.36 * cap_h),
                (r_top * 1.20, z_ca0 + 0.44 * cap_h),
                (r_top * 1.40, z_ca0 + 0.66 * cap_h),
            ],
            segments=22,
        )
        append_molded_box(
            v,
            f,
            [
                (0.64 * d, 0.64 * d, z_ca0 + 0.66 * cap_h),
                (0.64 * d, 0.64 * d, z_ca0 + 0.88 * cap_h),
                (0.69 * d, 0.69 * d, z_ca1),
            ],
        )
    elif order_slug == "ionic":
        append_revolved_solid(
            v,
            f,
            [
                (r_top, z_ca0),
                (r_top * 1.18, z_ca0 + 0.28 * cap_h),
                (r_top * 1.34, z_ca0 + 0.64 * cap_h),
                (r_top * 1.24, z_ca0 + 0.78 * cap_h),
            ],
            segments=20,
        )
        append_box(
            v,
            f,
            -0.58 * d,
            0.58 * d,
            -0.46 * d,
            0.46 * d,
            z_ca0 + 0.38 * cap_h,
            z_ca0 + 0.78 * cap_h,
        )
        vol_r = 0.27 * d
        eye_z = z_ca0 + 0.08 * cap_h
        for sx in (-1.0, 1.0):
            ex = sx * 0.54 * d
            append_cylinder_axis_y(
                v, f, ex, eye_z, 0.75 * vol_r, 0.75 * vol_r, -0.46 * d, 0.46 * d, segments=12
            )
            append_volute_scroll(
                v,
                f,
                eye_x=ex,
                eye_z=eye_z,
                y_front=-0.56 * d,
                y_back=-0.45 * d,
                outer_radius=vol_r,
                side_sign=sx,
            )
            append_volute_scroll(
                v,
                f,
                eye_x=ex,
                eye_z=eye_z,
                y_front=0.45 * d,
                y_back=0.56 * d,
                outer_radius=vol_r,
                side_sign=sx,
            )
        append_molded_box(
            v,
            f,
            [
                (0.58 * d, 0.58 * d, z_ca0 + 0.76 * cap_h),
                (0.64 * d, 0.64 * d, z_ca1),
            ],
        )
    else:
        # Corinthian & Composite: bell + 16 acanthus leaves + volutes + concave abacus
        append_revolved_solid(
            v,
            f,
            [
                (r_top, z_ca0),
                (r_top * 1.05, z_ca0 + 0.38 * cap_h),
                (r_top * 1.18, z_ca0 + 0.74 * cap_h),
                (r_top * 1.32, z_ca0 + 0.86 * cap_h),
            ],
            segments=20,
        )
        for k in range(8):
            ang = (2.0 * math.pi * k) / 8.0
            append_acanthus_leaf(
                v,
                f,
                angle_rad=ang,
                base_radius=r_top * 1.02,
                z_bottom=z_ca0 + 0.02 * cap_h,
                leaf_height=0.42 * cap_h,
                leaf_width=0.22 * d,
                thickness=0.06 * d,
                flare_out=0.14 * d,
            )
            append_acanthus_leaf(
                v,
                f,
                angle_rad=ang + math.pi / 8.0,
                base_radius=r_top * 1.06,
                z_bottom=z_ca0 + 0.22 * cap_h,
                leaf_height=0.54 * cap_h,
                leaf_width=0.20 * d,
                thickness=0.06 * d,
                flare_out=0.18 * d,
            )
        # Corner diagonal volutes (larger bold scrolls for Composite)
        vol_r = (0.24 if order_slug == "composite" else 0.16) * d
        vol_z = z_ca0 + (0.72 if order_slug == "composite" else 0.76) * cap_h
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                append_box(
                    v,
                    f,
                    sx * 0.44 * d - 0.55 * vol_r,
                    sx * 0.44 * d + 0.55 * vol_r,
                    sy * 0.44 * d - 0.55 * vol_r,
                    sy * 0.44 * d + 0.55 * vol_r,
                    vol_z - 0.85 * vol_r,
                    vol_z + 0.65 * vol_r,
                )
        append_concave_abacus(
            v,
            f,
            half_width=0.72 * d,
            concavity=0.11 * d,
            z0=z_ca0 + 0.84 * cap_h,
            z1=z_ca1,
        )
    built.append(("column_capital", v, f, z_ca0, z_ca1))

    # 7. Architrave
    v, f = [], []
    ehx = 1.05 * d
    ehy = 0.62 * d
    if order_slug == "tuscan":
        append_box(v, f, -ehx, ehx, -ehy, ehy, z_ar0, z_ar0 + 0.82 * arch_h)
        append_box(
            v,
            f,
            -ehx - 0.05 * d,
            ehx + 0.05 * d,
            -ehy - 0.05 * d,
            ehy + 0.05 * d,
            z_ar0 + 0.82 * arch_h,
            z_ar1,
        )
    elif order_slug == "doric":
        append_molded_box(
            v,
            f,
            [
                (ehx, ehy, z_ar0),
                (ehx, ehy, z_ar0 + 0.82 * arch_h),
                (ehx + 0.07 * d, ehy + 0.07 * d, z_ar1),
            ],
        )
        # Regulae + 6 guttae beneath the 3 front triglyphs
        for tx in (-0.80 * d, 0.0, 0.80 * d):
            append_box(
                v,
                f,
                tx - 0.24 * d,
                tx + 0.24 * d,
                -ehy - 0.07 * d,
                -ehy,
                z_ar0 + 0.72 * arch_h,
                z_ar0 + 0.82 * arch_h,
            )
            for gi in range(6):
                gx = tx - 0.20 * d + gi * (0.40 * d / 5.0)
                append_box(
                    v,
                    f,
                    gx - 0.015 * d,
                    gx + 0.015 * d,
                    -ehy - 0.06 * d,
                    -ehy,
                    z_ar0 + 0.60 * arch_h,
                    z_ar0 + 0.72 * arch_h,
                )
    else:
        append_molded_box(
            v,
            f,
            [
                (ehx - 0.04 * d, ehy - 0.04 * d, z_ar0),
                (ehx - 0.04 * d, ehy - 0.04 * d, z_ar0 + 0.26 * arch_h),
                (ehx, ehy, z_ar0 + 0.29 * arch_h),
                (ehx, ehy, z_ar0 + 0.56 * arch_h),
                (ehx + 0.04 * d, ehy + 0.04 * d, z_ar0 + 0.59 * arch_h),
                (ehx + 0.04 * d, ehy + 0.04 * d, z_ar0 + 0.84 * arch_h),
                (ehx + 0.10 * d, ehy + 0.10 * d, z_ar1),
            ],
        )
    built.append(("architrave", v, f, z_ar0, z_ar1))

    # 8. Frieze
    v, f = [], []
    if order_slug == "doric":
        append_box(v, f, -ehx, ehx, -ehy, ehy, z_fr0, z_fr1)
        proj = 0.07 * d
        for tx in (-0.80 * d, 0.0, 0.80 * d):
            append_box(
                v,
                f,
                tx - 0.24 * d,
                tx + 0.24 * d,
                -ehy - proj,
                -ehy,
                z_fr0 + 0.86 * frieze_h,
                z_fr1,
            )
            for off in (-0.15 * d, 0.0, 0.15 * d):
                append_box(
                    v,
                    f,
                    tx + off - 0.045 * d,
                    tx + off + 0.045 * d,
                    -ehy - proj,
                    -ehy,
                    z_fr0,
                    z_fr0 + 0.86 * frieze_h,
                )
        for mx in (-0.40 * d, 0.40 * d):
            append_cylinder_axis_y(
                v,
                f,
                mx,
                z_fr0 + 0.48 * frieze_h,
                0.14 * d,
                0.11 * d,
                -ehy - 0.05 * d,
                -ehy,
                segments=12,
            )
    elif order_slug in {"ionic", "composite"}:
        append_molded_box(
            v,
            f,
            [
                (ehx, ehy, z_fr0),
                (ehx + 0.06 * d, ehy + 0.06 * d, z_fr0 + 0.50 * frieze_h),
                (ehx, ehy, z_fr1),
            ],
        )
    else:
        append_box(v, f, -ehx, ehx, -ehy, ehy, z_fr0, z_fr1)
    built.append(("frieze", v, f, z_fr0, z_fr1))

    # 9. Cornice
    v, f = [], []
    over = 0.46 * d
    append_molded_box(
        v,
        f,
        [
            (ehx, ehy, z_co0),
            (ehx + 0.14 * d, ehy + 0.14 * d, z_co0 + 0.28 * corn_h),
            (ehx + over, ehy + over, z_co0 + 0.44 * corn_h),
            (ehx + over, ehy + over, z_co0 + 0.74 * corn_h),
            (ehx + over + 0.14 * d, ehy + over + 0.14 * d, z_co1),
        ],
    )
    if order_slug == "doric":
        for mx in (-0.80 * d, 0.0, 0.80 * d):
            append_box(
                v,
                f,
                mx - 0.22 * d,
                mx + 0.22 * d,
                -ehy - 0.38 * d,
                -ehy - 0.06 * d,
                z_co0 + 0.26 * corn_h,
                z_co0 + 0.42 * corn_h,
            )
    elif order_slug in {"ionic", "corinthian", "composite"}:
        n_mod = 9 if order_slug == "ionic" else 7
        for i in range(n_mod):
            mx = -ehx + (2.0 * ehx) * i / (n_mod - 1)
            mw = 0.055 * d if order_slug == "ionic" else 0.08 * d
            mp = 0.24 * d if order_slug == "ionic" else 0.36 * d
            append_box(
                v,
                f,
                mx - mw,
                mx + mw,
                -ehy - mp,
                -ehy - 0.06 * d,
                z_co0 + 0.18 * corn_h,
                z_co0 + 0.40 * corn_h,
            )
    built.append(("cornice", v, f, z_co0, z_co1))

    comps: list[PalladioComponentMesh3D] = []
    for name, verts, faces, zs, ze in built:
        title, ital, ifc_cls, rgb = _COMP_META[name]
        comps.append(
            PalladioComponentMesh3D(
                subject_slug=order_slug,
                name=name,
                title=title,
                italian_name=ital,
                book_ref=spec.book_ref,
                ifc_class=ifc_cls,
                color_rgb=rgb,
                vertices=tuple(verts),
                faces=tuple(faces),
                z_start_m=zs,
                z_end_m=ze,
            )
        )
    return tuple(comps)


def build_palladio_order_mesh_3d(
    order_slug: str = "ionic",
    *,
    diameter_mm: Fraction = Fraction(600),
) -> PalladioOrderMesh3D:
    """Assemble all 9 watertight components of one Palladian Order into one mesh."""
    comps = build_palladio_order_components_3d(order_slug, diameter_mm=diameter_mm)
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
    return PalladioOrderMesh3D(
        order_slug=order_slug,
        diameter_mm=diameter_mm,
        vertices=tuple(all_verts),
        faces=tuple(all_faces),
        part_groups=groups,
        components=comps,
    )


def export_order_mtl(order_slug: str = "ionic") -> str:
    """Generate Wavefront ``.mtl`` material library for all 9 Palladian order components."""
    lines = [f"# Andrea Palladio (1570) — {order_slug} Order Materials"]
    for name in ORDER_COMPONENT_ORDER:
        r, g, b = _COMP_META[name][3]
        lines.extend(
            [
                f"newmtl {name}",
                f"Ka {r * 0.25:.3f} {g * 0.25:.3f} {b * 0.25:.3f}",
                f"Kd {r:.3f} {g:.3f} {b:.3f}",
                "Ks 0.14 0.13 0.12",
                "Ns 32.0",
                "",
            ]
        )
    return "\n".join(lines)


def export_component_obj(comp: PalladioComponentMesh3D) -> str:
    """Serialize one :class:`PalladioComponentMesh3D` to standalone Wavefront ``.obj``."""
    lines = [
        f"# Andrea Palladio (1570) — {comp.subject_slug} · {comp.title} ({comp.italian_name})",
        f"# Reference: {comp.book_ref} | Verts: {len(comp.vertices)} | Tris: {len(comp.faces)}",
        f"mtllib palladio_{comp.subject_slug}.mtl",
        f"g {comp.subject_slug}_{comp.name}",
        f"usemtl {comp.name}",
    ]
    for x, y, z in comp.vertices:
        lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
    for a, b, c in comp.faces:
        lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def export_order_obj(mesh: PalladioOrderMesh3D) -> str:
    """Serialize a complete 9-component :class:`PalladioOrderMesh3D` to Wavefront ``.obj``."""
    d_str = f"{float(mesh.diameter_mm):.1f}"
    lines = [
        f"# Andrea Palladio (1570) 3D Order ({mesh.order_slug}, D = {d_str} mm)",
        f"mtllib palladio_{mesh.order_slug}.mtl",
    ]
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
    for gname, (start, end) in mesh.part_groups.items():
        lines.append(f"g {gname}")
        lines.append(f"usemtl {gname}")
        for a, b, c in mesh.faces[start:end]:
            lines.append(f"f {a + 1} {b + 1} {c + 1}")
    return "\n".join(lines) + "\n"


def pack_component_webgl(
    comp: PalladioComponentMesh3D,
    *,
    x_offset: float = 0.0,
    y_offset: float = 0.0,
    explode_step: int = 0,
) -> dict[str, Any]:
    """Pack one :class:`PalladioComponentMesh3D` into flat WebGL2 buffers + crease edges."""
    verts = [(v[0] + x_offset, v[1] + y_offset, v[2]) for v in comp.vertices]
    positions: list[float] = []
    normals: list[float] = []
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]

    for a, b, c in comp.faces:
        va, vb, vc = verts[a], verts[b], verts[c]
        ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
        vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = round(nx / mag, 4), round(ny / mag, 4), round(nz / mag, 4)
        for v in (va, vb, vc):
            positions.extend((round(v[0], 4), round(v[1], 4), round(v[2], 4)))
            normals.extend((nx, ny, nz))

    edges = compute_crease_edges(verts, comp.faces, angle_deg=34.0)
    return {
        "id": f"{comp.subject_slug}_{comp.name}",
        "group": comp.subject_slug,
        "name": comp.name,
        "title": comp.title,
        "italian_name": comp.italian_name,
        "book_ref": comp.book_ref,
        "ifc_class": comp.ifc_class,
        "explode_step": explode_step,
        "color": [round(c, 3) for c in comp.color_rgb],
        "bounds": {
            "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        },
        "triangle_count": len(comp.faces),
        "positions": positions,
        "normals": normals,
        "edges": edges,
    }


def export_order_webgl_scene(
    order_slug: str = "ionic",
    *,
    diameter_mm: Fraction = Fraction(600),
) -> dict[str, Any]:
    """Export WebGL2 JSON scene for one 9-component Palladian Order."""
    spec = PALLADIO_ORDERS[order_slug]
    comps = build_palladio_order_components_3d(order_slug, diameter_mm=diameter_mm)
    packed = [pack_component_webgl(c, explode_step=idx) for idx, c in enumerate(comps)]
    return {
        "schema": "phiarchitect.palladio.webgl2.v1",
        "mode": "single_order",
        "subject": order_slug,
        "title": f"Palladio (1570) — {spec.title} ({spec.italian_title})",
        "subtitle": f"{spec.book_ref} · Total {spec.total_d} D (D = 60')",
        "explode_unit_m": round(0.45 * float(diameter_mm) / 1000.0, 4),
        "components": packed,
    }


def export_all_orders_webgl_scene(*, diameter_mm: Fraction = Fraction(600)) -> dict[str, Any]:
    """Export combined WebGL2 JSON lineup of all 5 Palladian Orders (45 components)."""
    d = float(diameter_mm) / 1000.0
    spacing_x = 4.4 * d
    packed: list[dict[str, Any]] = []
    for o_idx, slug in enumerate(PALLADIO_ORDERS):
        x_off = (o_idx - 2.0) * spacing_x
        comps = build_palladio_order_components_3d(slug, diameter_mm=diameter_mm)
        for c_idx, c in enumerate(comps):
            packed.append(pack_component_webgl(c, x_offset=x_off, explode_step=c_idx))
    return {
        "schema": "phiarchitect.palladio.webgl2.v1",
        "mode": "five_orders_lineup",
        "subject": "all_orders",
        "title": "Andrea Palladio (1570) — All Five Classical Orders (45 Components)",
        "subtitle": "Tuscan · Doric · Ionic · Corinthian · Composite (D = 600 mm = 60')",
        "explode_unit_m": round(0.45 * d, 4),
        "components": packed,
    }


def export_order_ingetrazo_spec(mesh: PalladioOrderMesh3D) -> dict[str, Any]:
    """Export structured IngeTrazo BIM/IFC v2 descriptor for one Palladian Order."""
    unpaired, non_manifold = verify_watertight(mesh)
    return {
        "schema": "ingetrazo.ifc_palladio_order.v1",
        "source": "phiarchitect/palladio",
        "ifc_entity": "IfcBuildingElementAssembly",
        "order": mesh.order_slug,
        "diameter_mm": float(mesh.diameter_mm),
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


def export_order_freecad_spec(mesh: PalladioOrderMesh3D) -> dict[str, Any]:
    """Export parametric FreeCAD ``phi-WORKS/maker`` specification for one Palladian Order."""
    return {
        "schema": "phi_works.maker.palladio_order.v1",
        "units": "mm",
        "order": mesh.order_slug,
        "diameter_mm": float(mesh.diameter_mm),
        "components": list(mesh.part_groups.keys()),
        "part_face_ranges": {k: list(v) for k, v in mesh.part_groups.items()},
    }
