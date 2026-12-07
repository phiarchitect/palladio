"""Command-line interface for ``phiarchitect.palladio``."""

from __future__ import annotations

import argparse
import json
from fractions import Fraction
from pathlib import Path
from typing import Sequence

from .models import (
    MONUMENT_CATALOG,
    PALLADIO_ORDERS,
    arithmetic_mean,
    build_monument_mesh_3d,
    build_palladio_order_mesh_3d,
    export_monument_freecad_spec,
    export_monument_ingetrazo_spec,
    export_monument_obj,
    export_monument_webgl_scene,
    export_order_freecad_spec,
    export_order_ingetrazo_spec,
    export_order_obj,
    export_order_webgl_scene,
    geometric_mean,
    harmonic_mean,
    render_five_orders_svg,
    render_harmonic_rooms_svg,
    verify_watertight,
)

__all__ = ["build_parser", "main", "run"]


def build_parser() -> argparse.ArgumentParser:
    """Construct the ``palladio`` CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="palladio",
        description="Andrea Palladio — I Quattro Libri (1570) 2D/3D Proportion & Monument CLI.",
    )
    sub = parser.add_subparsers(dest="command")

    p_ord = sub.add_parser("order", help="Build or inspect a Book I Palladian Order")
    p_ord.add_argument("--name", choices=sorted(PALLADIO_ORDERS), default="ionic")
    p_ord.add_argument("--diameter-mm", type=int, default=600)
    p_ord.add_argument(
        "--format", choices=("json", "ifc", "freecad", "obj", "webgl"), default="json"
    )

    p_mon = sub.add_parser("monument", help="Build a watertight 3D Palladian Monument")
    p_mon.add_argument("--name", choices=sorted(MONUMENT_CATALOG), default="la_rotonda")
    p_mon.add_argument("--format", choices=("ifc", "freecad", "obj", "webgl"), default="ifc")

    p_rm = sub.add_parser("means", help="Compute Book I Ch. 23 Arithmetic/Geometric/Harmonic means")
    p_rm.add_argument("width", type=int)
    p_rm.add_argument("length", type=int)

    p_svg = sub.add_parser("render-svg", help="Write Book I .euclid-graphic SVG diagrams")
    p_svg.add_argument("--out-dir", default="docsrc/_static/images")

    return parser


def run(argv: Sequence[str] | None = None) -> int:
    """Execute the ``palladio`` CLI and return a POSIX exit status code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "order":
        if args.format == "json":
            print(json.dumps(PALLADIO_ORDERS[args.name].to_dict(), indent=2))
            return 0
        mesh = build_palladio_order_mesh_3d(args.name, diameter_mm=Fraction(args.diameter_mm))
        if verify_watertight(mesh) != (0, 0):
            raise RuntimeError("Order mesh failed watertight check")
        if args.format == "obj":
            print(export_order_obj(mesh), end="")
        elif args.format == "webgl":
            print(
                json.dumps(
                    export_order_webgl_scene(args.name, diameter_mm=Fraction(args.diameter_mm))
                )
            )
        elif args.format == "freecad":
            print(json.dumps(export_order_freecad_spec(mesh), indent=2))
        else:
            print(json.dumps(export_order_ingetrazo_spec(mesh), indent=2))
        return 0

    if args.command == "monument":
        mesh = build_monument_mesh_3d(args.name)
        if verify_watertight(mesh) != (0, 0):  # type: ignore[arg-type]
            raise RuntimeError("Monument mesh failed watertight check")
        if args.format == "obj":
            print(export_monument_obj(mesh), end="")
        elif args.format == "webgl":
            print(json.dumps(export_monument_webgl_scene(args.name)))
        elif args.format == "freecad":
            print(json.dumps(export_monument_freecad_spec(mesh), indent=2))
        else:
            print(json.dumps(export_monument_ingetrazo_spec(mesh), indent=2))
        return 0

    if args.command == "means":
        a, b = Fraction(args.width), Fraction(args.length)
        print(
            json.dumps(
                {
                    "width": args.width,
                    "length": args.length,
                    "arithmetic": str(arithmetic_mean(a, b)),
                    "geometric": round(geometric_mean(a, b), 6),
                    "harmonic": str(harmonic_mean(a, b)),
                },
                indent=2,
            )
        )
        return 0

    if args.command == "render-svg":
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "palladio_five_orders_2d.svg").write_text(render_five_orders_svg(), encoding="utf-8")
        (out / "palladio_harmonic_rooms_2d.svg").write_text(
            render_harmonic_rooms_svg(), encoding="utf-8"
        )
        return 0

    parser.print_help()
    return 0


def main() -> None:
    """Console script entry point."""
    raise SystemExit(run())
