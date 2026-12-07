"""Watertight 2-manifold 3D primitives for Andrea Palladio Orders & Monuments (Z-up meters)."""

from __future__ import annotations

import math

__all__ = [
    "Tri",
    "Vec3",
    "append_acanthus_leaf",
    "append_arch_ring_y",
    "append_box",
    "append_concave_abacus",
    "append_cylinder_axis_y",
    "append_extruded_polygon_y",
    "append_fluted_shaft",
    "append_molded_box",
    "append_revolved_solid",
    "append_ring_wall",
    "append_triangular_prism",
    "append_volute_scroll",
    "compute_crease_edges",
    "verify_watertight",
]

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


def verify_watertight(
    vertices: tuple[Vec3, ...] | list[Vec3],
    faces: tuple[Tri, ...] | list[Tri],
) -> tuple[int, int]:
    """Verify exact closed 2-manifold watertightness via directed half-edge pairing."""
    n_verts = len(vertices)
    counts: dict[tuple[int, int], int] = {}
    for a, b, c in faces:
        if not (0 <= a < n_verts and 0 <= b < n_verts and 0 <= c < n_verts):
            return (len(faces), len(faces))
        for u, v in ((a, b), (b, c), (c, a)):
            counts[(u, v)] = counts.get((u, v), 0) + 1
    non_manifold = sum(1 for n in counts.values() if n > 1)
    unpaired = sum(1 for (u, v), n in counts.items() if counts.get((v, u), 0) != n)
    return (unpaired, non_manifold)


def append_box(
    verts: list[Vec3],
    faces: list[Tri],
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> None:
    """Append a watertight outward-oriented axis-aligned rectangular prism."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    base = len(verts)
    verts.extend(
        [
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1),
        ]
    )
    local_tris = (
        (0, 2, 1),
        (0, 3, 2),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (1, 2, 6),
        (1, 6, 5),
        (2, 3, 7),
        (2, 7, 6),
        (3, 0, 4),
        (3, 4, 7),
    )
    for a, b, c in local_tris:
        faces.append((base + a, base + b, base + c))


def append_triangular_prism(
    verts: list[Vec3],
    faces: list[Tri],
    x_left: float,
    x_right: float,
    y_front: float,
    y_back: float,
    z_base: float,
    z_apex: float,
) -> None:
    """Append a watertight triangular pediment prism extruded along +Y."""
    if x_right < x_left:
        x_left, x_right = x_right, x_left
    if y_back < y_front:
        y_front, y_back = y_back, y_front
    base = len(verts)
    x_mid = 0.5 * (x_left + x_right)
    verts.extend(
        [
            (x_left, y_front, z_base),
            (x_right, y_front, z_base),
            (x_mid, y_front, z_apex),
            (x_left, y_back, z_base),
            (x_right, y_back, z_base),
            (x_mid, y_back, z_apex),
        ]
    )
    local_tris = (
        (0, 1, 2),
        (3, 5, 4),
        (0, 3, 4),
        (0, 4, 1),
        (1, 4, 5),
        (1, 5, 2),
        (2, 5, 3),
        (2, 3, 0),
    )
    for a, b, c in local_tris:
        faces.append((base + a, base + b, base + c))


def _append_stacked_rings(
    verts: list[Vec3],
    faces: list[Tri],
    rings: list[list[Vec3]],
    bot_center: Vec3,
    top_center: Vec3,
) -> None:
    n = len(rings[0])
    bot_pole = len(verts)
    verts.append(bot_center)
    ring_starts: list[int] = []
    for ring in rings:
        ring_starts.append(len(verts))
        verts.extend(ring)
    top_pole = len(verts)
    verts.append(top_center)

    r0 = ring_starts[0]
    for k in range(n):
        kn = (k + 1) % n
        faces.append((bot_pole, r0 + kn, r0 + k))

    for idx in range(len(ring_starts) - 1):
        ra = ring_starts[idx]
        rb = ring_starts[idx + 1]
        for k in range(n):
            kn = (k + 1) % n
            faces.append((ra + k, ra + kn, rb + kn))
            faces.append((ra + k, rb + kn, rb + k))

    rt = ring_starts[-1]
    for k in range(n):
        kn = (k + 1) % n
        faces.append((top_pole, rt + k, rt + kn))


def append_molded_box(
    verts: list[Vec3],
    faces: list[Tri],
    profile_xy_z: list[tuple[float, float, float]],
    *,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight 4-sided mitered rectangular molding from ``(half_x, half_y, z)``."""
    rings: list[list[Vec3]] = []
    for hx, hy, z in profile_xy_z:
        rings.append(
            [
                (cx - hx, cy - hy, z),
                (cx + hx, cy - hy, z),
                (cx + hx, cy + hy, z),
                (cx - hx, cy + hy, z),
            ]
        )
    _append_stacked_rings(
        verts,
        faces,
        rings,
        (cx, cy, profile_xy_z[0][2]),
        (cx, cy, profile_xy_z[-1][2]),
    )


def append_revolved_solid(
    verts: list[Vec3],
    faces: list[Tri],
    profile_rz: list[tuple[float, float]],
    *,
    segments: int = 24,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight solid of revolution centered at ``(cx, cy)``."""
    rings: list[list[Vec3]] = []
    for r, z in profile_rz:
        ring: list[Vec3] = []
        for k in range(segments):
            th = (2.0 * math.pi * k) / segments
            ring.append((cx + r * math.cos(th), cy + r * math.sin(th), z))
        rings.append(ring)
    _append_stacked_rings(
        verts, faces, rings, (cx, cy, profile_rz[0][1]), (cx, cy, profile_rz[-1][1])
    )


def append_ring_wall(
    verts: list[Vec3],
    faces: list[Tri],
    profile_rin_rout_z: list[tuple[float, float, float]],
    *,
    segments: int = 36,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight hollow annular drum or oculus dome shell centered at ``(cx, cy)``.

    Each station in ``profile_rin_rout_z`` gives ``(r_inner, r_outer, z)`` with
    ``0 < r_inner < r_outer``. Connects outer wall, inner wall, bottom annulus, and top annulus
    into a strictly closed genus-1 2-manifold torus shell.
    """
    n_st = len(profile_rin_rout_z)
    out_starts: list[int] = []
    in_starts: list[int] = []
    for r_in, r_out, z in profile_rin_rout_z:
        out_starts.append(len(verts))
        for k in range(segments):
            th = (2.0 * math.pi * k) / segments
            verts.append((cx + r_out * math.cos(th), cy + r_out * math.sin(th), z))
        in_starts.append(len(verts))
        for k in range(segments):
            th = (2.0 * math.pi * k) / segments
            verts.append((cx + r_in * math.cos(th), cy + r_in * math.sin(th), z))

    # Outer cylindrical/domical surface (outward normal)
    for i in range(n_st - 1):
        oa, ob = out_starts[i], out_starts[i + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            faces.append((oa + k, oa + kn, ob + kn))
            faces.append((oa + k, ob + kn, ob + k))

    # Inner cylindrical/domical surface (inward-facing normal toward cavity)
    for i in range(n_st - 1):
        ia, ib = in_starts[i], in_starts[i + 1]
        for k in range(segments):
            kn = (k + 1) % segments
            faces.append((ia + k, ib + kn, ia + kn))
            faces.append((ia + k, ib + k, ib + kn))

    # Bottom annular cap (-Z normal)
    o0, i0 = out_starts[0], in_starts[0]
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((o0 + k, i0 + kn, o0 + kn))
        faces.append((o0 + k, i0 + k, i0 + kn))

    # Top annular cap (+Z normal)
    ot, it = out_starts[-1], in_starts[-1]
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((ot + k, ot + kn, it + kn))
        faces.append((ot + k, it + kn, it + k))


def append_fluted_shaft(
    verts: list[Vec3],
    faces: list[Tri],
    stations_rz: list[tuple[float, float]],
    *,
    cx: float = 0.0,
    cy: float = 0.0,
    flute_count: int = 24,
    sharp_arris: bool = False,
    flute_depth_ratio: float = 0.066,
    steps_per_flute: int = 2,
) -> None:
    """Append a watertight tapered fluted (or smooth) classical column shaft at ``(cx, cy)``."""
    if flute_count <= 0:
        append_revolved_solid(verts, faces, stations_rz, segments=22, cx=cx, cy=cy)
        return

    z_min = stations_rz[0][1]
    z_max = stations_rz[-1][1]
    span = max(z_max - z_min, 1e-6)
    zf0 = z_min + 0.03 * span
    zf1 = z_max - 0.04 * span
    ramp = 0.02 * span

    n_seg = flute_count * steps_per_flute
    rings: list[list[Vec3]] = []
    for radius, z_val in stations_rz:
        if z_val <= zf0 or z_val >= zf1:
            env = 0.0
        else:
            e_lo = min(1.0, (z_val - zf0) / max(ramp, 1e-6))
            e_hi = min(1.0, (zf1 - z_val) / max(ramp, 1e-6))
            env = math.sin(0.5 * math.pi * min(e_lo, e_hi))
        ring: list[Vec3] = []
        for k in range(n_seg):
            th = (2.0 * math.pi * k) / n_seg
            u = (k % steps_per_flute) / steps_per_flute
            if sharp_arris:
                groove = math.sin(math.pi * u)
            else:
                groove = 0.0 if u < 0.25 else math.sin(math.pi * (u - 0.25) / 0.75)
            r_loc = radius * (1.0 - env * flute_depth_ratio * groove)
            ring.append((cx + r_loc * math.cos(th), cy + r_loc * math.sin(th), z_val))
        rings.append(ring)

    _append_stacked_rings(verts, faces, rings, (cx, cy, z_min), (cx, cy, z_max))


def append_extruded_polygon_y(
    verts: list[Vec3],
    faces: list[Tri],
    poly_xz: list[tuple[float, float]],
    y0: float,
    y1: float,
) -> None:
    """Append a watertight prism extruding a CCW ``(x, z)`` polygon along ``+Y``."""
    if y1 < y0:
        y0, y1 = y1, y0
    n = len(poly_xz)
    cx = sum(x for x, _ in poly_xz) / n
    cz = sum(z for _, z in poly_xz) / n
    front_pole = len(verts)
    verts.append((cx, y0, cz))
    rf = len(verts)
    for x, z in poly_xz:
        verts.append((x, y0, z))
    rb = len(verts)
    for x, z in poly_xz:
        verts.append((x, y1, z))
    back_pole = len(verts)
    verts.append((cx, y1, cz))

    for k in range(n):
        kn = (k + 1) % n
        faces.append((front_pole, rf + k, rf + kn))
    for k in range(n):
        kn = (k + 1) % n
        faces.append((rf + k, rb + k, rb + kn))
        faces.append((rf + k, rb + kn, rf + kn))
    for k in range(n):
        kn = (k + 1) % n
        faces.append((back_pole, rb + kn, rb + k))


def append_cylinder_axis_y(
    verts: list[Vec3],
    faces: list[Tri],
    cx: float,
    cz: float,
    r0: float,
    r1: float,
    y0: float,
    y1: float,
    *,
    segments: int = 12,
) -> None:
    """Append a watertight horizontal cylinder along ``+Y``."""
    if y1 < y0:
        y0, y1 = y1, y0
        r0, r1 = r1, r0
    fp = len(verts)
    verts.append((cx, y0, cz))
    rf = len(verts)
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        verts.append((cx + r0 * math.cos(th), y0, cz + r0 * math.sin(th)))
    rb = len(verts)
    for k in range(segments):
        th = (2.0 * math.pi * k) / segments
        verts.append((cx + r1 * math.cos(th), y1, cz + r1 * math.sin(th)))
    bp = len(verts)
    verts.append((cx, y1, cz))

    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((fp, rf + k, rf + kn))
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((rf + k, rb + k, rb + kn))
        faces.append((rf + k, rb + kn, rf + kn))
    for k in range(segments):
        kn = (k + 1) % segments
        faces.append((bp, rb + kn, rb + k))


def append_volute_scroll(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    eye_x: float,
    eye_z: float,
    y_front: float,
    y_back: float,
    outer_radius: float,
    side_sign: float = 1.0,
) -> None:
    """Append a watertight 3D Ionic volute disc + inner relief ring + eye boss."""
    poly = [
        (
            eye_x
            + outer_radius
            * (0.86 + 0.14 * math.cos(2.0 * math.pi * k / 16 - 0.35 * side_sign))
            * math.cos(2.0 * math.pi * k / 16),
            eye_z
            + outer_radius
            * (0.86 + 0.14 * math.cos(2.0 * math.pi * k / 16 - 0.35 * side_sign))
            * math.sin(2.0 * math.pi * k / 16),
        )
        for k in range(16)
    ]
    append_extruded_polygon_y(verts, faces, poly, y_front, y_back)
    rel = 0.08 * outer_radius
    for fy0, fy1 in ((y_front - rel, y_front), (y_back, y_back + rel)):
        append_cylinder_axis_y(
            verts,
            faces,
            eye_x,
            eye_z,
            0.48 * outer_radius,
            0.48 * outer_radius,
            fy0,
            fy1,
            segments=10,
        )


def append_acanthus_leaf(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    angle_rad: float,
    base_radius: float,
    z_bottom: float,
    leaf_height: float,
    leaf_width: float,
    thickness: float,
    flare_out: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a sculpted outward-curving watertight 3D Corinthian/Composite acanthus leaf."""
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    tx, ty = -sa, ca
    rings: list[list[Vec3]] = []
    stations = [
        (0.00, 0.00, 0.88, 1.00),
        (0.32, 0.18, 1.00, 0.95),
        (0.68, 0.56, 0.84, 0.85),
        (0.88, 0.96, 0.56, 0.72),
        (1.00, 1.06, 0.24, 0.52),
    ]
    for frac_z, frac_out, w_scale, t_scale in stations:
        z = z_bottom + frac_z * leaf_height
        r_mid = base_radius + frac_out * flare_out
        hw = 0.5 * leaf_width * w_scale
        ht = 0.5 * thickness * t_scale
        r_in = r_mid - ht
        r_out = r_mid + ht
        rings.append(
            [
                (cx + r_in * ca - hw * tx, cy + r_in * sa - hw * ty, z),
                (cx + r_out * ca - hw * tx, cy + r_out * sa - hw * ty, z),
                (cx + r_out * ca + hw * tx, cy + r_out * sa + hw * ty, z),
                (cx + r_in * ca + hw * tx, cy + r_in * sa + hw * ty, z),
            ]
        )
    _append_stacked_rings(
        verts,
        faces,
        rings,
        (cx + base_radius * ca, cy + base_radius * sa, z_bottom),
        (
            cx + (base_radius + 1.06 * flare_out) * ca,
            cy + (base_radius + 1.06 * flare_out) * sa,
            z_bottom + leaf_height,
        ),
    )


def append_concave_abacus(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    half_width: float,
    concavity: float,
    z0: float,
    z1: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> None:
    """Append a watertight Corinthian/Composite abacus with concave swept sides."""
    pts2d: list[tuple[float, float]] = []
    n_side = 6
    corners = [
        (-half_width, -half_width),
        (half_width, -half_width),
        (half_width, half_width),
        (-half_width, half_width),
    ]
    normals = [(0.0, 1.0), (-1.0, 0.0), (0.0, -1.0), (1.0, 0.0)]
    for s_idx in range(4):
        p0 = corners[s_idx]
        p1 = corners[(s_idx + 1) % 4]
        nx, ny = normals[s_idx]
        for k in range(n_side):
            t = k / n_side
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            bulge = math.sin(math.pi * t) * concavity
            pts2d.append((cx + x + nx * bulge, cy + y + ny * bulge))

    z_mid = z0 + 0.55 * (z1 - z0)
    rings = [
        [(x, y, z0) for x, y in pts2d],
        [(cx + (x - cx) * 1.03, cy + (y - cy) * 1.03, z_mid) for x, y in pts2d],
        [(cx + (x - cx) * 1.06, cy + (y - cy) * 1.06, z1) for x, y in pts2d],
    ]
    _append_stacked_rings(verts, faces, rings, (cx, cy, z0), (cx, cy, z1))


def append_arch_ring_y(
    verts: list[Vec3],
    faces: list[Tri],
    *,
    cx: float,
    cz: float,
    r_inner: float,
    r_outer: float,
    y0: float,
    y1: float,
    segments: int = 16,
) -> None:
    """Append a watertight semicircular Renaissance arch voussoir ring along ``+Y``."""
    for i in range(segments):
        a0 = (math.pi * i) / segments
        a1 = (math.pi * (i + 1)) / segments
        poly = [
            (cx + r_inner * math.cos(a0), cz + r_inner * math.sin(a0)),
            (cx + r_outer * math.cos(a0), cz + r_outer * math.sin(a0)),
            (cx + r_outer * math.cos(a1), cz + r_outer * math.sin(a1)),
            (cx + r_inner * math.cos(a1), cz + r_inner * math.sin(a1)),
        ]
        append_extruded_polygon_y(verts, faces, poly, y0, y1)


def compute_crease_edges(
    vertices: tuple[Vec3, ...] | list[Vec3],
    faces: tuple[Tri, ...] | list[Tri],
    *,
    angle_deg: float = 34.0,
) -> list[float]:
    """Extract sharp architectural crease-edge line segments for WebGL2 & studio renders."""
    cos_thresh = math.cos(math.radians(angle_deg))
    edge_normals: dict[tuple[int, int], list[Vec3]] = {}
    for a, b, c in faces:
        va, vb, vc = vertices[a], vertices[b], vertices[c]
        ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
        vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag < 1e-12:
            continue
        nrm = (nx / mag, ny / mag, nz / mag)
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_normals.setdefault(key, []).append(nrm)

    out: list[float] = []
    for (u, v), nrms in edge_normals.items():
        sharp = len(nrms) != 2
        if not sharp:
            n0, n1 = nrms[0], nrms[1]
            sharp = (n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2]) < cos_thresh
        if sharp:
            vu, vv = vertices[u], vertices[v]
            out.extend(
                [
                    round(vu[0], 4),
                    round(vu[1], 4),
                    round(vu[2], 4),
                    round(vv[0], 4),
                    round(vv[1], 4),
                    round(vv[2], 4),
                ]
            )
    return out
