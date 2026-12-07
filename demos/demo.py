"""Build all Palladio 2D SVGs, 72 watertight 3D components, WebGL2 JSONs, and 12 studio PNGs."""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from phiarchitect.palladio import (  # noqa: E402
    MONUMENT_CATALOG,
    PALLADIO_ORDERS,
    arithmetic_mean,
    build_monument_mesh_3d,
    build_palladio_order_mesh_3d,
    export_all_monuments_webgl_scene,
    export_all_orders_webgl_scene,
    export_component_obj,
    export_monument_freecad_spec,
    export_monument_ingetrazo_spec,
    export_monument_mtl,
    export_monument_obj,
    export_monument_webgl_scene,
    export_order_freecad_spec,
    export_order_ingetrazo_spec,
    export_order_mtl,
    export_order_obj,
    export_order_webgl_scene,
    geometric_mean,
    harmonic_mean,
    render_all_3d_studio_plates,
    render_five_orders_svg,
    render_harmonic_rooms_svg,
    verify_watertight,
)


def main() -> None:
    """Verify Palladio ratios and write all 72 component OBJs, WebGL2 scenes, and 12 PNGs."""
    repo_root = Path(__file__).resolve().parents[1]
    img_dir = repo_root / "docsrc" / "_static" / "images"
    models_dir = repo_root / "docsrc" / "_static" / "models"
    assets_dir = repo_root / "docsrc" / "studies" / "assets"
    img_dir.mkdir(parents=True, exist_ok=True)
    models_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    print("=== Palladio Book I Ch. 23 — Harmonic Ceiling Means Verification ===")
    assert arithmetic_mean(Fraction(6), Fraction(12)) == Fraction(9)
    assert harmonic_mean(Fraction(6), Fraction(12)) == Fraction(8)
    assert abs(geometric_mean(4, 9) - 6.0) < 1e-12
    print("  6 x 12 room -> Arithmetic 9, Harmonic 8; 4 x 9 room -> Geometric 6")

    d_mm = Fraction(600)
    total_comps = 0
    total_tris = 0

    print("\n=== Watertight 3D Five Orders (45 Components) ===")
    for slug in PALLADIO_ORDERS:
        mesh = build_palladio_order_mesh_3d(slug, diameter_mm=d_mm)
        assert verify_watertight(mesh) == (0, 0)
        for comp in mesh.components:
            assert verify_watertight(comp) == (0, 0)
        total_comps += len(mesh.components)
        total_tris += len(mesh.faces)

        (models_dir / f"palladio_{slug}.obj").write_text(export_order_obj(mesh), encoding="utf-8")
        (models_dir / f"palladio_{slug}.mtl").write_text(export_order_mtl(slug), encoding="utf-8")
        cdir = models_dir / slug
        cdir.mkdir(parents=True, exist_ok=True)
        for comp in mesh.components:
            (cdir / f"{comp.name}.obj").write_text(export_component_obj(comp), encoding="utf-8")

        webgl = export_order_webgl_scene(slug, diameter_mm=d_mm)
        (models_dir / f"palladio_{slug}_webgl.json").write_text(
            json.dumps(webgl, separators=(",", ":")), encoding="utf-8"
        )
        (assets_dir / f"palladio_{slug}_ingetrazo.json").write_text(
            json.dumps(export_order_ingetrazo_spec(mesh), indent=2), encoding="utf-8"
        )
        (assets_dir / f"palladio_{slug}_freecad.json").write_text(
            json.dumps(export_order_freecad_spec(mesh), indent=2), encoding="utf-8"
        )
        print(
            f"  {slug:12s}: {len(mesh.components)} parts, "
            f"{len(mesh.faces):6d} tris, watertight=True"
        )

    (models_dir / "palladio_five_orders_webgl.json").write_text(
        json.dumps(export_all_orders_webgl_scene(diameter_mm=d_mm), separators=(",", ":")),
        encoding="utf-8",
    )

    print("\n=== Watertight 3D Palladian Monuments (27 Components) ===")
    for slug in MONUMENT_CATALOG:
        mesh = build_monument_mesh_3d(slug)
        assert verify_watertight(mesh) == (0, 0)  # type: ignore[arg-type]
        for comp in mesh.components:
            assert verify_watertight(comp) == (0, 0)
        total_comps += len(mesh.components)
        total_tris += len(mesh.faces)

        (models_dir / f"palladio_{slug}.obj").write_text(
            export_monument_obj(mesh), encoding="utf-8"
        )
        (models_dir / f"palladio_{slug}.mtl").write_text(
            export_monument_mtl(slug), encoding="utf-8"
        )
        cdir = models_dir / slug
        cdir.mkdir(parents=True, exist_ok=True)
        for comp in mesh.components:
            (cdir / f"{comp.name}.obj").write_text(export_component_obj(comp), encoding="utf-8")

        webgl = export_monument_webgl_scene(slug)
        (models_dir / f"palladio_{slug}_webgl.json").write_text(
            json.dumps(webgl, separators=(",", ":")), encoding="utf-8"
        )
        (assets_dir / f"palladio_{slug}_ingetrazo.json").write_text(
            json.dumps(export_monument_ingetrazo_spec(mesh), indent=2), encoding="utf-8"
        )
        (assets_dir / f"palladio_{slug}_freecad.json").write_text(
            json.dumps(export_monument_freecad_spec(mesh), indent=2), encoding="utf-8"
        )
        print(
            f"  {slug:18s}: {len(mesh.components)} parts, "
            f"{len(mesh.faces):6d} tris, watertight=True"
        )

    campus = export_all_monuments_webgl_scene()
    campus_path = models_dir / "palladio_monuments_webgl.json"
    campus_path.write_text(json.dumps(campus, separators=(",", ":")), encoding="utf-8")
    print(
        f"  TOTAL: {total_comps} watertight components, {total_tris:,} tris · "
        f"monuments JSON = {campus_path.stat().st_size / 1024 / 1024:.2f} MB"
    )

    # 2D .euclid-graphic SVGs
    (img_dir / "palladio_five_orders_2d.svg").write_text(render_five_orders_svg(), encoding="utf-8")
    (img_dir / "palladio_harmonic_rooms_2d.svg").write_text(
        render_harmonic_rooms_svg(), encoding="utf-8"
    )

    # 12 Studio 3D PNG renders
    plates = render_all_3d_studio_plates(img_dir, diameter_mm=d_mm)
    print(f"\nRendered {len(plates)} studio 3D PNG plates into {img_dir}")
    for p in plates:
        print(f"  {p.name} ({p.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
