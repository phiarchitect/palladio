"""Software Z-buffered 3D architectural studio renderer for Andrea Palladio (1570).

Renders 12 museum-grade studio PNG plates (warm Venetian travertine/Vicenza stone lighting,
directional key/fill/rim illumination, and sharp crease-edge ink lines) directly from all
72 watertight 3D components (5 Classical Orders × 9 parts + 4 Monuments × 6–7 parts).
"""

from __future__ import annotations

import math
from fractions import Fraction
from pathlib import Path
from typing import Any

from .mesh_primitives import compute_crease_edges
from .monuments_3d import MONUMENT_CATALOG, build_monument_components_3d
from .orders_2d import PALLADIO_ORDERS
from .orders_3d import PalladioComponentMesh3D, build_palladio_order_components_3d

__all__ = [
    "render_all_3d_studio_plates",
    "render_capitals_compare_png",
    "render_five_orders_lineup_png",
    "render_monument_sheet_png",
    "render_monuments_gallery_png",
    "render_order_triptych_png",
]


def _require_render_deps() -> tuple[Any, Any, Any, Any]:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    return np, Image, ImageDraw, ImageFont


def _fmt_frac(val: Fraction) -> str:
    if val.denominator == 1:
        return str(val.numerator)
    w, r = divmod(val.numerator, val.denominator)
    return f"{w} {r}/{val.denominator}" if w else f"{r}/{val.denominator}"


def _load_font(size: int, bold: bool = False) -> object:
    from PIL import ImageFont

    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _render_panel(
    components: list[tuple[PalladioComponentMesh3D, float, float, float]],
    *,
    width: int,
    height: int,
    yaw_deg: float = -30.0,
    pitch_deg: float = 14.0,
    zoom_margin: float = 1.12,
    bg_rgb: tuple[int, int, int] = (18, 23, 33),
    crop_box: tuple[float, float, float, float, float, float] | None = None,
    return_proj_centers: bool = False,
) -> tuple[Any, list[tuple[str, float, float, float]]]:
    """Rasterize ``(component, x_off, y_off, z_off)`` tuples with vectorized Z-buffering."""
    np, Image, _, _ = _require_render_deps()

    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    cam_dir = np.array(
        [
            math.sin(yaw) * math.cos(pitch),
            -math.cos(yaw) * math.cos(pitch),
            math.sin(pitch),
        ],
        dtype=np.float64,
    )
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(world_up, cam_dir)
    right /= np.linalg.norm(right)
    up = np.cross(cam_dir, right)
    up /= np.linalg.norm(up)

    all_v0: list[Any] = []
    all_v1: list[Any] = []
    all_v2: list[Any] = []
    all_col: list[Any] = []
    edge_segs: list[Any] = []
    comp_world_centers: list[tuple[str, Any]] = []

    for comp, x_off, y_off, z_off in components:
        verts_np = np.asarray(comp.vertices, dtype=np.float64)
        verts_np[:, 0] += x_off
        verts_np[:, 1] += y_off
        verts_np[:, 2] += z_off
        faces_np = np.asarray(comp.faces, dtype=np.int32)
        all_v0.append(verts_np[faces_np[:, 0]])
        all_v1.append(verts_np[faces_np[:, 1]])
        all_v2.append(verts_np[faces_np[:, 2]])
        c_arr = np.broadcast_to(
            np.asarray(comp.color_rgb, dtype=np.float64), (len(faces_np), 3)
        ).copy()
        all_col.append(c_arr)
        comp_world_centers.append((comp.name, verts_np.mean(axis=0)))

        raw_edges = compute_crease_edges(verts_np.tolist(), comp.faces, angle_deg=36.0)
        if raw_edges:
            edge_segs.append(np.asarray(raw_edges, dtype=np.float64).reshape(-1, 2, 3))

    v0 = np.concatenate(all_v0, axis=0)
    v1 = np.concatenate(all_v1, axis=0)
    v2 = np.concatenate(all_v2, axis=0)
    col = np.concatenate(all_col, axis=0)

    all_pts = np.concatenate([v0, v1, v2], axis=0)
    if crop_box is not None:
        x0, x1, y0, y1, z0, z1 = crop_box
        in_box = (
            (all_pts[:, 0] >= x0)
            & (all_pts[:, 0] <= x1)
            & (all_pts[:, 1] >= y0)
            & (all_pts[:, 1] <= y1)
            & (all_pts[:, 2] >= z0)
            & (all_pts[:, 2] <= z1)
        )
        fit_pts = all_pts[in_box] if np.any(in_box) else all_pts
    else:
        fit_pts = all_pts

    fit_u = fit_pts @ right
    fit_v = fit_pts @ up
    u_min, u_max = float(fit_u.min()), float(fit_u.max())
    v_min, v_max = float(fit_v.min()), float(fit_v.max())
    u_mid = 0.5 * (u_min + u_max)
    v_mid = 0.5 * (v_min + v_max)
    span_u = max(u_max - u_min, 1e-4)
    span_v = max(v_max - v_min, 1e-4)
    scale = min(width / (span_u * zoom_margin), height / (span_v * zoom_margin))

    def proj(pts: object) -> tuple[Any, Any, Any]:
        px = (pts @ right - u_mid) * scale + 0.5 * width
        py = 0.5 * height - (pts @ up - v_mid) * scale
        pz = pts @ cam_dir
        return px, py, pz

    e1 = v1 - v0
    e2 = v2 - v0
    nrm = np.cross(e1, e2)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, np.maximum(nlen, 1e-12))

    facing = nrm @ cam_dir
    keep = facing > 0.0
    v0, v1, v2, col, nrm = v0[keep], v1[keep], v2[keep], col[keep], nrm[keep]

    key_dir = np.array([0.46, -0.70, 0.54], dtype=np.float64)
    key_dir /= np.linalg.norm(key_dir)
    fill_dir = np.array([-0.65, -0.35, 0.30], dtype=np.float64)
    fill_dir /= np.linalg.norm(fill_dir)
    rim_dir = np.array([-0.25, 0.85, 0.45], dtype=np.float64)
    rim_dir /= np.linalg.norm(rim_dir)

    d_key = np.clip(nrm @ key_dir, 0.0, 1.0)
    d_fill = np.clip(nrm @ fill_dir, 0.0, 1.0)
    d_rim = np.clip(nrm @ rim_dir, 0.0, 1.0)
    up_hemi = 0.5 * (nrm[:, 2] + 1.0)

    lit = np.zeros_like(col)
    lit[:, 0] = col[:, 0] * (0.24 + 0.72 * d_key + 0.16 * d_fill + 0.14 * d_rim + 0.08 * up_hemi)
    lit[:, 1] = col[:, 1] * (0.24 + 0.69 * d_key + 0.19 * d_fill + 0.14 * d_rim + 0.09 * up_hemi)
    lit[:, 2] = col[:, 2] * (0.26 + 0.62 * d_key + 0.24 * d_fill + 0.16 * d_rim + 0.11 * up_hemi)
    lit = np.clip(lit * 255.0, 0.0, 255.0).astype(np.uint8)

    x0, y0, z0 = proj(v0)
    x1, y1, z1 = proj(v1)
    x2, y2, z2 = proj(v2)

    img_buf = np.empty((height, width, 3), dtype=np.uint8)
    img_buf[:, :, 0] = bg_rgb[0]
    img_buf[:, :, 1] = bg_rgb[1]
    img_buf[:, :, 2] = bg_rgb[2]
    z_buf = np.full((height, width), -1e18, dtype=np.float64)

    for i in range(len(v0)):
        ax, ay, az = x0[i], y0[i], z0[i]
        bx, by, bz = x1[i], y1[i], z1[i]
        cx, cy, cz = x2[i], y2[i], z2[i]

        min_x = max(0, int(math.floor(min(ax, bx, cx))))
        max_x = min(width - 1, int(math.ceil(max(ax, bx, cx))))
        min_y = max(0, int(math.floor(min(ay, by, cy))))
        max_y = min(height - 1, int(math.ceil(max(ay, by, cy))))
        if min_x > max_x or min_y > max_y:
            continue

        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) < 1e-6:
            continue

        xs = np.arange(min_x, max_x + 1, dtype=np.float64) + 0.5
        ys = np.arange(min_y, max_y + 1, dtype=np.float64) + 0.5
        gx, gy = np.meshgrid(xs, ys)

        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / denom
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / denom
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        zp = w0 * az + w1 * bz + w2 * cz
        sub_z = z_buf[min_y : max_y + 1, min_x : max_x + 1]
        mask = inside & (zp > sub_z)
        if np.any(mask):
            sub_z[mask] = zp[mask]
            sub_img = img_buf[min_y : max_y + 1, min_x : max_x + 1]
            sub_img[mask] = lit[i]

    if edge_segs:
        segs = np.concatenate(edge_segs, axis=0)
        p0x, p0y, p0z = proj(segs[:, 0, :])
        p1x, p1y, p1z = proj(segs[:, 1, :])
        edge_bias = 0.04
        for i in range(len(segs)):
            dx = p1x[i] - p0x[i]
            dy = p1y[i] - p0y[i]
            steps = int(max(abs(dx), abs(dy)))
            if steps <= 0 or steps > max(width, height) * 2:
                continue
            ts = np.linspace(0.0, 1.0, steps + 1)
            ex = np.rint(p0x[i] + dx * ts).astype(np.int32)
            ey = np.rint(p0y[i] + dy * ts).astype(np.int32)
            ez = p0z[i] + (p1z[i] - p0z[i]) * ts + edge_bias
            ok = (ex >= 0) & (ex < width) & (ey >= 0) & (ey < height)
            ex, ey, ez = ex[ok], ey[ok], ez[ok]
            vis = ez >= z_buf[ey, ex]
            if np.any(vis):
                vx, vy = ex[vis], ey[vis]
                blended = img_buf[vy, vx].astype(np.float64) * 0.62 + 12.0
                img_buf[vy, vx] = blended.astype(np.uint8)

    pil_img = Image.fromarray(img_buf, mode="RGB")

    proj_centers: list[tuple[str, float, float, float]] = []
    if return_proj_centers:
        for cname, wpt in comp_world_centers:
            px, py, _ = proj(wpt.reshape(1, 3))
            proj_centers.append((cname, float(px[0]), float(py[0]), float(wpt[2])))

    return pil_img, proj_centers


def render_five_orders_lineup_png(out_path: Path, diameter_mm: Fraction = Fraction(600)) -> Path:
    """Render Palladio's Five Orders side-by-side at equal diameter ``D = 600 mm``."""
    _, Image, ImageDraw, _ = _require_render_deps()
    d = float(diameter_mm) / 1000.0
    spacing_x = 4.4 * d
    keys = ("tuscan", "doric", "ionic", "corinthian", "composite")
    items: list[tuple[PalladioComponentMesh3D, float, float, float]] = []
    for idx, slug in enumerate(keys):
        x_off = (idx - 2.0) * spacing_x
        for c in build_palladio_order_components_3d(slug, diameter_mm=diameter_mm):
            items.append((c, x_off, 0.0, 0.0))

    w, h = 1560, 860
    panel, centers = _render_panel(
        items,
        width=w,
        height=h - 125,
        yaw_deg=-16.0,
        pitch_deg=9.0,
        zoom_margin=1.10,
        bg_rgb=(14, 18, 26),
        return_proj_centers=True,
    )
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    canvas.paste(panel, (0, 62))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_lbl = _load_font(15, bold=True)
    f_meta = _load_font(12, bold=False)

    draw.text(
        (36, 16),
        "Andrea Palladio (1570) — Book I Five Classical Orders Modeled in Component 3D",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (36, 44),
        "45 watertight 3D components (9 per order) at equal diameter D = 600 mm (60') · "
        "Tuscan 9 3/4 D through Composite 15 1/3 D",
        fill=(155, 168, 188),
        font=f_sub,
    )

    ped_xs = [px for cname, px, _py, _wz in centers if cname == "pedestal_base"]
    for idx, slug in enumerate(keys):
        spec = PALLADIO_ORDERS[slug]
        cx = int(ped_xs[idx]) if idx < len(ped_xs) else int(140 + idx * 320)
        draw.text((cx, h - 46), spec.title, fill=(235, 188, 92), font=f_lbl, anchor="mm")
        draw.text(
            (cx, h - 24),
            f"Col {_fmt_frac(spec.column_d)} D · Total {_fmt_frac(spec.total_d)} D",
            fill=(176, 188, 206),
            font=f_meta,
            anchor="mm",
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_capitals_compare_png(out_path: Path, diameter_mm: Fraction = Fraction(600)) -> Path:
    """Render side-by-side 3D close-ups of Palladio's 5 sculpted Capitals & Entablatures."""
    _, Image, ImageDraw, _ = _require_render_deps()
    keys = ("tuscan", "doric", "ionic", "corinthian", "composite")
    pw, ph = 300, 400
    w, h = pw * 5 + 40, ph + 115
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(20, bold=True)
    f_sub = _load_font(12, bold=False)
    f_lbl = _load_font(15, bold=True)
    f_meta = _load_font(11, bold=False)

    draw.text(
        (24, 14),
        "Andrea Palladio (1570) — Book I Capitals & Entablatures 3D Comparison",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (24, 40),
        "Direct 3D mesh renders: Tuscan ovolo, Doric triglyphs/mutules, Ionic Book I Ch. 16 "
        "volutes, Corinthian 16 acanthus leaves, Composite diagonal scrolls",
        fill=(155, 168, 188),
        font=f_sub,
    )
    notes = {
        "tuscan": "Ovolo Echinus · Plain Entablature",
        "doric": "Triglyphs · Metopes · Mutules",
        "ionic": "Ch. 16 Volutes · Pulvinated Frieze",
        "corinthian": "16 Acanthus · Concave Abacus",
        "composite": "Acanthus + Bold Corner Volutes",
    }

    d = float(diameter_mm) / 1000.0
    for idx, slug in enumerate(keys):
        comps = build_palladio_order_components_3d(slug, diameter_mm=diameter_mm)
        spec = PALLADIO_ORDERS[slug]
        z_cap0 = comps[5].z_start_m
        z_top = comps[-1].z_end_m
        crop = (-2.0 * d, 2.0 * d, -2.0 * d, 2.0 * d, z_cap0 - 0.8 * d, z_top + 0.1 * d)
        panel, _ = _render_panel(
            [(c, 0.0, 0.0, 0.0) for c in comps[4:]],
            width=pw - 8,
            height=ph,
            yaw_deg=-32.0,
            pitch_deg=15.0,
            zoom_margin=1.14,
            bg_rgb=(18, 23, 33),
            crop_box=crop,
        )
        x0 = 20 + idx * pw
        canvas.paste(panel, (x0 + 4, 62))
        draw.rectangle([x0 + 4, 62, x0 + pw - 5, 62 + ph - 1], outline=(42, 52, 68), width=1)
        cx = x0 + pw // 2
        draw.text((cx, h - 34), spec.title, fill=(235, 188, 92), font=f_lbl, anchor="mm")
        draw.text((cx, h - 14), notes[slug], fill=(176, 188, 206), font=f_meta, anchor="mm")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_monuments_gallery_png(out_path: Path) -> Path:
    """Render a 2×2 architectural showcase plate of all 4 Palladian Monuments in 3D."""
    _, Image, ImageDraw, _ = _require_render_deps()
    specs_cam = [
        ("la_rotonda", -36.0, 22.0),
        ("basilica_serliana", -22.0, 12.0),
        ("cismone_bridge", -26.0, 16.0),
        ("pantheon_rome", -34.0, 22.0),
    ]
    pw, ph = 748, 430
    gap = 18
    margin = 24
    w = margin * 2 + pw * 2 + gap
    h = 84 + ph * 2 + gap + 24

    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_hdr = _load_font(15, bold=True)
    f_meta = _load_font(12, bold=False)

    draw.text(
        (margin, 16),
        "Andrea Palladio (Books II–IV) — Four Iconic Monuments Modeled in Component 3D",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (margin, 46),
        "27 individually watertight 3D architectural components · Villa Rotonda, Basilica "
        "Palladiana Serliana, Cismone Truss Bridge & The Pantheon (open oculus)",
        fill=(155, 168, 188),
        font=f_sub,
    )

    for idx, (slug, yaw, pitch) in enumerate(specs_cam):
        spec = MONUMENT_CATALOG[slug]
        comps = build_monument_components_3d(slug)
        col = idx % 2
        row = idx // 2
        x0 = margin + col * (pw + gap)
        y0 = 84 + row * (ph + gap)
        panel, _ = _render_panel(
            [(c, 0.0, 0.0, 0.0) for c in comps],
            width=pw - 2,
            height=ph - 58,
            yaw_deg=yaw,
            pitch_deg=pitch,
            zoom_margin=1.10,
            bg_rgb=(18, 23, 33),
        )
        draw.rectangle([x0, y0, x0 + pw - 1, y0 + ph - 1], fill=(18, 23, 33), outline=(42, 52, 68))
        canvas.paste(panel, (x0 + 1, y0 + 54))
        draw.text((x0 + 14, y0 + 10), spec.title, fill=(235, 188, 92), font=f_hdr)
        draw.text(
            (x0 + 14, y0 + 31),
            f"{spec.book_ref} · {spec.scale_label} · {len(comps)} watertight parts",
            fill=(166, 179, 198),
            font=f_meta,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_order_triptych_png(
    order_slug: str, out_path: Path, diameter_mm: Fraction = Fraction(600)
) -> Path:
    """Render a 4-panel 3D study plate for one Palladian Classical Order."""
    _, Image, ImageDraw, _ = _require_render_deps()
    spec = PALLADIO_ORDERS[order_slug]
    comps = build_palladio_order_components_3d(order_slug, diameter_mm=diameter_mm)
    d = float(diameter_mm) / 1000.0

    w, h = 1480, 920
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_hdr = _load_font(14, bold=True)
    f_lbl = _load_font(11, bold=True)
    f_meta = _load_font(11, bold=False)

    draw.text(
        (28, 16),
        f"Andrea Palladio (1570) — {spec.title} ({spec.italian_title}) · 3D Component Study",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (28, 44),
        f"{spec.book_ref} · Total {_fmt_frac(spec.total_d)} D "
        f"(Pedestal {_fmt_frac(spec.pedestal_d)} D · Column {_fmt_frac(spec.column_d)} D · "
        f"Entablature {_fmt_frac(spec.entablature_d)} D) · 9 Watertight 3D Components",
        fill=(155, 168, 188),
        font=f_sub,
    )

    p1_w, p1_h = 380, 810
    p1, _ = _render_panel(
        [(c, 0.0, 0.0, 0.0) for c in comps],
        width=p1_w,
        height=p1_h - 32,
        yaw_deg=-28.0,
        pitch_deg=12.0,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
    )
    draw.rectangle([24, 82, 24 + p1_w - 1, 82 + p1_h - 1], fill=(18, 23, 33), outline=(42, 52, 68))
    canvas.paste(p1, (24, 114))
    draw.text((38, 92), "1. Assembled Order (3/4 View)", fill=(235, 188, 92), font=f_hdr)

    p2_w, p2_h = 560, 810
    gap = 0.42 * d
    exploded = [(c, 0.0, 0.0, idx * gap) for idx, c in enumerate(comps)]
    p2, centers = _render_panel(
        exploded,
        width=p2_w - 175,
        height=p2_h - 32,
        yaw_deg=-30.0,
        pitch_deg=13.0,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
        return_proj_centers=True,
    )
    x_p2 = 424
    draw.rectangle(
        [x_p2, 82, x_p2 + p2_w - 1, 82 + p2_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p2, (x_p2 + 2, 114))
    draw.text((x_p2 + 14, 92), "2. Exploded 9-Component Breakdown", fill=(235, 188, 92), font=f_hdr)

    comp_by_name = {c.name: c for c in comps}
    sorted_centers = sorted(centers, key=lambda item: item[2])
    label_x = x_p2 + p2_w - 172
    prev_ly = 128.0
    for cname, px, py, _ in sorted_centers:
        comp = comp_by_name[cname]
        ly = max(prev_ly, 114.0 + py)
        ly = min(ly, 868.0)
        prev_ly = ly + 30.0
        sx = x_p2 + 2 + px
        sy = 114 + py
        draw.line([(sx + 28, sy), (label_x - 8, ly)], fill=(201, 146, 26), width=1)
        draw.ellipse([sx + 25, sy - 3, sx + 31, sy + 3], fill=(235, 188, 92))
        draw.text((label_x, ly - 9), comp.title, fill=(242, 236, 224), font=f_lbl)
        draw.text(
            (label_x, ly + 5),
            f"{comp.ifc_class} · {len(comp.faces):,} tris",
            fill=(155, 168, 188),
            font=f_meta,
        )

    p3_w, p3_h = 452, 395
    x_p3 = 1004
    z_cap0 = comps[5].z_start_m
    z_top = comps[-1].z_end_m
    p3_top, _ = _render_panel(
        [(c, 0.0, 0.0, 0.0) for c in comps[4:]],
        width=p3_w - 2,
        height=p3_h - 34,
        yaw_deg=-34.0,
        pitch_deg=16.0,
        zoom_margin=1.14,
        bg_rgb=(18, 23, 33),
        crop_box=(-2.0 * d, 2.0 * d, -2.0 * d, 2.0 * d, z_cap0 - 0.8 * d, z_top + 0.1 * d),
    )
    draw.rectangle(
        [x_p3, 82, x_p3 + p3_w - 1, 82 + p3_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p3_top, (x_p3 + 1, 114))
    draw.text((x_p3 + 14, 92), "3. Capital & Entablature Detail", fill=(235, 188, 92), font=f_hdr)

    z_b1 = comps[3].z_end_m
    p3_bot, _ = _render_panel(
        [(c, 0.0, 0.0, 0.0) for c in comps[:5]],
        width=p3_w - 2,
        height=p3_h - 34,
        yaw_deg=-32.0,
        pitch_deg=15.0,
        zoom_margin=1.14,
        bg_rgb=(18, 23, 33),
        crop_box=(-2.0 * d, 2.0 * d, -2.0 * d, 2.0 * d, 0.0, z_b1 + 1.0 * d),
    )
    y_p3b = 82 + p3_h + 20
    draw.rectangle(
        [x_p3, y_p3b, x_p3 + p3_w - 1, y_p3b + p3_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p3_bot, (x_p3 + 1, y_p3b + 32))
    draw.text(
        (x_p3 + 14, y_p3b + 10),
        "4. Pedestal, Column Base & Fluting Detail",
        fill=(235, 188, 92),
        font=f_hdr,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_monument_sheet_png(monument_slug: str, out_path: Path) -> Path:
    """Render a 4-panel 3D study plate for one iconic Palladian Monument."""
    _, Image, ImageDraw, _ = _require_render_deps()
    spec = MONUMENT_CATALOG[monument_slug]
    comps = build_monument_components_3d(monument_slug)

    w, h = 1560, 960
    canvas = Image.new("RGB", (w, h), (14, 18, 26))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_sub = _load_font(13, bold=False)
    f_hdr = _load_font(14, bold=True)
    f_lbl = _load_font(11, bold=True)
    f_meta = _load_font(11, bold=False)

    draw.text(
        (24, 16),
        f"Andrea Palladio (1570) — {spec.title} ({spec.book_ref})",
        fill=(242, 236, 224),
        font=f_title,
    )
    draw.text(
        (24, 46),
        f"{spec.italian_title} · {spec.scale_label} · "
        f"{len(comps)} Individually Watertight 3D Components",
        fill=(155, 168, 188),
        font=f_sub,
    )

    p1_w, p1_h = 748, 418
    p1_yaw = -36.0 if monument_slug in {"la_rotonda", "pantheon_rome"} else -24.0
    p1_pitch = 22.0 if monument_slug in {"la_rotonda", "pantheon_rome"} else 14.0
    p1, _ = _render_panel(
        [(c, 0.0, 0.0, 0.0) for c in comps],
        width=p1_w - 2,
        height=p1_h - 34,
        yaw_deg=p1_yaw,
        pitch_deg=p1_pitch,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
    )
    draw.rectangle([24, 80, 24 + p1_w - 1, 80 + p1_h - 1], fill=(18, 23, 33), outline=(42, 52, 68))
    canvas.paste(p1, (25, 113))
    draw.text(
        (38, 90), "1. Assembled Monument (3/4 Architectural View)", fill=(235, 188, 92), font=f_hdr
    )

    # Panel 2 (Bottom-Left): Orthographic Front or Aerial view for Rotonda/Pantheon
    y_bot = 80 + p1_h + 18
    p2_h = 420
    p2_lbl = "2. Orthographic Front Elevation"
    p2_yaw, p2_pitch = 0.0, 0.5
    if monument_slug == "pantheon_rome":
        p2_lbl = "2. Aerial View Showing 7-Stepped Dome & Open Oculus"
        p2_yaw, p2_pitch = -28.0, 52.0
    elif monument_slug == "la_rotonda":
        p2_lbl = "2. Aerial Symmetry View (4 Identical Porticos & Central Dome)"
        p2_yaw, p2_pitch = -42.0, 48.0
    p2, _ = _render_panel(
        [(c, 0.0, 0.0, 0.0) for c in comps],
        width=p1_w - 2,
        height=p2_h - 34,
        yaw_deg=p2_yaw,
        pitch_deg=p2_pitch,
        zoom_margin=1.10,
        bg_rgb=(18, 23, 33),
    )
    draw.rectangle(
        [24, y_bot, 24 + p1_w - 1, y_bot + p2_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p2, (25, y_bot + 33))
    draw.text((38, y_bot + 10), p2_lbl, fill=(235, 188, 92), font=f_hdr)

    # Panel 3 (Top-Right): Exploded Component Assembly with Callouts
    x_rt = 24 + p1_w + 16
    p3_w = w - x_rt - 24
    gap_z = 2.6 if monument_slug in {"la_rotonda", "pantheon_rome"} else 1.4
    exploded = [(c, 0.0, 0.0, idx * gap_z) for idx, c in enumerate(comps)]
    p3, centers = _render_panel(
        exploded,
        width=p3_w - 230,
        height=p1_h - 34,
        yaw_deg=-30.0,
        pitch_deg=18.0,
        zoom_margin=1.12,
        bg_rgb=(18, 23, 33),
        return_proj_centers=True,
    )
    draw.rectangle(
        [x_rt, 80, x_rt + p3_w - 1, 80 + p1_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p3, (x_rt + 2, 113))
    draw.text(
        (x_rt + 14, 90),
        f"3. Exploded {len(comps)}-Component Structural Breakdown",
        fill=(235, 188, 92),
        font=f_hdr,
    )

    comp_by_name = {c.name: c for c in comps}
    sorted_centers = sorted(centers, key=lambda item: item[2])
    label_x = x_rt + p3_w - 220
    n_lbl = max(len(sorted_centers), 1)
    y_span_top, y_span_bot = 132.0, 80.0 + p1_h - 28.0
    slot_step = (y_span_bot - y_span_top) / max(n_lbl - 1, 1)
    for l_idx, (cname, px, py, _) in enumerate(sorted_centers):
        comp = comp_by_name[cname]
        ly = y_span_top + l_idx * slot_step
        sx = x_rt + 2 + px
        sy = 113 + py
        draw.line([(sx + 48, sy), (label_x - 8, ly)], fill=(201, 146, 26), width=1)
        draw.ellipse([sx + 45, sy - 3, sx + 51, sy + 3], fill=(235, 188, 92))
        draw.text((label_x, ly - 9), comp.title, fill=(242, 236, 224), font=f_lbl)
        draw.text(
            (label_x, ly + 5),
            f"{comp.ifc_class} · {len(comp.faces):,} tris",
            fill=(155, 168, 188),
            font=f_meta,
        )

    # Panel 4 (Bottom-Right): Orthographic Facade / Structural Side View
    p4_lbl = "4. True Orthographic Front Facade"
    p4_yaw, p4_pitch = 0.0, 0.5
    if monument_slug == "cismone_bridge":
        p4_lbl = "4. Truss Span Detail (No Roof Canopy)"
        p4_comps = [(c, 0.0, 0.0, 0.0) for c in comps if c.name != "covered_roof"]
        p4_yaw, p4_pitch = -18.0, 12.0
    elif monument_slug == "basilica_serliana":
        p4_lbl = "4. Close-Up: Arch Ring, Keystone & Pierced Spandrel Oculi"
        p4_comps = [(c, 0.0, 0.0, 0.0) for c in comps]
        p4_yaw, p4_pitch = -16.0, 8.0
    else:
        p4_comps = [(c, 0.0, 0.0, 0.0) for c in comps]

    p4, _ = _render_panel(
        p4_comps,
        width=p3_w - 2,
        height=p2_h - 34,
        yaw_deg=p4_yaw,
        pitch_deg=p4_pitch,
        zoom_margin=1.08,
        bg_rgb=(18, 23, 33),
    )
    draw.rectangle(
        [x_rt, y_bot, x_rt + p3_w - 1, y_bot + p2_h - 1], fill=(18, 23, 33), outline=(42, 52, 68)
    )
    canvas.paste(p4, (x_rt + 1, y_bot + 33))
    draw.text((x_rt + 14, y_bot + 10), p4_lbl, fill=(235, 188, 92), font=f_hdr)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)
    return out_path


def render_all_3d_studio_plates(img_dir: Path, diameter_mm: Fraction = Fraction(600)) -> list[Path]:
    """Render all 12 studio 3D PNG plates covering Palladio's 5 Orders and 4 Monuments."""
    outputs: list[Path] = []
    outputs.append(
        render_five_orders_lineup_png(
            img_dir / "palladio_five_orders_3d.png", diameter_mm=diameter_mm
        )
    )
    outputs.append(
        render_capitals_compare_png(
            img_dir / "palladio_capitals_3d_compare.png", diameter_mm=diameter_mm
        )
    )
    outputs.append(render_monuments_gallery_png(img_dir / "palladio_monuments_3d.png"))
    for slug in PALLADIO_ORDERS:
        outputs.append(
            render_order_triptych_png(
                slug, img_dir / f"palladio_3d_{slug}.png", diameter_mm=diameter_mm
            )
        )
    for slug in MONUMENT_CATALOG:
        outputs.append(render_monument_sheet_png(slug, img_dir / f"palladio_3d_{slug}.png"))
    return outputs
