"""Unit, 72-component 3D watertightness, and Book Codex tests for ``phiarchitect.palladio``."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

import pytest
from phiarchitect.palladio import (
    HARMONIC_ROOM_SHAPES,
    MONUMENT_CATALOG,
    ORDER_COMPONENT_ORDER,
    PALLADIO_ORDERS,
    arithmetic_mean,
    assemble_edition,
    build_monument_components_3d,
    build_monument_mesh_3d,
    build_palladio_order_components_3d,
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
    render_five_orders_svg,
    render_harmonic_rooms_svg,
    verify_watertight,
)
from phiarchitect.palladio.app import run

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_palladio_orders_and_harmonic_means() -> None:
    """Verify Palladio Book I 60-minute order ratios, 7 room shapes, and 3 harmonic means."""
    assert len(PALLADIO_ORDERS) == 5
    assert PALLADIO_ORDERS["tuscan"].column_d == Fraction(7, 1)
    assert PALLADIO_ORDERS["doric"].column_d == Fraction(8, 1)
    assert PALLADIO_ORDERS["ionic"].column_d == Fraction(9, 1)
    assert PALLADIO_ORDERS["corinthian"].column_d == Fraction(19, 2)
    assert PALLADIO_ORDERS["composite"].column_d == Fraction(10, 1)

    assert len(HARMONIC_ROOM_SHAPES) == 7
    assert arithmetic_mean(Fraction(6), Fraction(12)) == Fraction(9, 1)
    assert harmonic_mean(Fraction(6), Fraction(12)) == Fraction(8, 1)
    assert geometric_mean(4, 9) == pytest.approx(6.0)


def test_watertight_45_order_components_and_exports() -> None:
    """Verify all 5 Palladian Orders (45 components) build strictly watertight 3D solids."""
    total_comps = 0
    for slug in PALLADIO_ORDERS:
        comps = build_palladio_order_components_3d(slug, diameter_mm=Fraction(600))
        assert tuple(c.name for c in comps) == ORDER_COMPONENT_ORDER
        for comp in comps:
            assert verify_watertight(comp) == (0, 0), f"{slug}.{comp.name} not watertight"
            assert f"g {slug}_{comp.name}" in export_component_obj(comp)
        total_comps += len(comps)

        mesh = build_palladio_order_mesh_3d(slug, diameter_mm=Fraction(600))
        assert verify_watertight(mesh) == (0, 0)
        assert set(mesh.part_groups) == set(ORDER_COMPONENT_ORDER)
        ifc = export_order_ingetrazo_spec(mesh)
        assert ifc["watertight"] is True
        assert len(ifc["ifc_elements"]) == 9
        maker = export_order_freecad_spec(mesh)
        assert maker["components"] == list(ORDER_COMPONENT_ORDER)
        assert "g column_capital" in export_order_obj(mesh)
        assert "newmtl cornice" in export_order_mtl(slug)

    assert total_comps == 45
    assert len(export_order_webgl_scene("ionic")["components"]) == 9
    all_orders = export_all_orders_webgl_scene()
    assert all_orders["mode"] == "five_orders_lineup"
    assert len(all_orders["components"]) == 45


def test_watertight_27_monument_components_and_exports() -> None:
    """Verify all 4 Palladian Monuments (27 components) build strictly watertight 3D solids."""
    assert len(MONUMENT_CATALOG) == 4
    total_comps = 0
    for slug in MONUMENT_CATALOG:
        comps = build_monument_components_3d(slug)
        for comp in comps:
            assert verify_watertight(comp) == (0, 0), f"{slug}.{comp.name} not watertight"
            assert f"g {slug}_{comp.name}" in export_component_obj(comp)
        total_comps += len(comps)

        mesh = build_monument_mesh_3d(slug)
        assert verify_watertight(mesh) == (0, 0)  # type: ignore[arg-type]
        ifc = export_monument_ingetrazo_spec(mesh)
        assert ifc["watertight"] is True
        assert ifc["ifc_entity"] == "IfcBuilding"
        maker = export_monument_freecad_spec(mesh)
        assert len(maker["components"]) == len(comps)
        assert "g " in export_monument_obj(mesh)
        assert "newmtl " in export_monument_mtl(slug)

    assert total_comps == 27
    assert len(export_monument_webgl_scene("la_rotonda")["components"]) == 7
    campus = export_all_monuments_webgl_scene()
    assert campus["mode"] == "four_monuments_campus"
    assert len(campus["components"]) == 27


def test_svgs_and_cli() -> None:
    """Verify static .euclid-graphic SVGs (zero scripts) and CLI subcommands."""
    for svg in (render_five_orders_svg(), render_harmonic_rooms_svg()):
        assert "<script" not in svg.lower()
        assert ET.fromstring(svg).tag.endswith("svg")
    assert run(["order", "--name", "ionic", "--format", "json"]) == 0
    assert run(["order", "--name", "corinthian", "--format", "ifc"]) == 0
    assert run(["monument", "--name", "la_rotonda", "--format", "ifc"]) == 0
    assert run(["monument", "--name", "pantheon_rome", "--format", "webgl"]) == 0
    assert run(["means", "6", "12"]) == 0


def test_codex_assembler_idempotent() -> None:
    """Verify Palladio 1570 Book Codex passes audit_edition_structure with zero drift."""
    res = assemble_edition(REPO_ROOT, write=False)
    assert res["ok"] is True, f"Audit failed: {res['audit']}"
    assert res["changed_count"] == 0, f"Drift detected: {res['changed_files']}"
