"""Build native IngeTrazo 0.6.0 ``.igz`` 3D projects for Andrea Palladio (72 components).

Run with IngeTrazo's Python environment::

    /home/phi/PROJECTS/phi-WORKS/ingetrazo/.venv/bin/python \
        ingetrazo_3d/build_palladio_ingetrazo.py
"""

from __future__ import annotations

import os
import shutil
import sys
from fractions import Fraction
from pathlib import Path

INGETRAZO_ROOT = Path("/home/phi/PROJECTS/phi-WORKS/ingetrazo")
REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (INGETRAZO_ROOT, REPO_ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from phiarchitect.palladio.models import (  # noqa: E402
    PALLADIO_ORDERS,
    build_monument_components_3d,
    build_palladio_order_components_3d,
)


def _add_component_to_scene(
    scene: object,
    comp: object,
    *,
    x_offset: float,
    y_offset: float,
    layer_name: str,
) -> None:
    from core.group import Group
    from core.mesh import Mesh
    from PySide6.QtGui import QVector3D

    m = Mesh()
    for a, b, c in comp.faces:
        va = comp.vertices[a]
        vb = comp.vertices[b]
        vc = comp.vertices[c]
        pts = [
            QVector3D(va[0] + x_offset, va[1] + y_offset, va[2]),
            QVector3D(vb[0] + x_offset, vb[1] + y_offset, vb[2]),
            QVector3D(vc[0] + x_offset, vc[1] + y_offset, vc[2]),
        ]
        f = m.add_face(pts)
        if f is not None:
            r, g, b_col = comp.color_rgb
            f.attrs["color"] = (r, g, b_col, 1.0)
    grp = Group(m, name=f"{comp.subject_slug} · {comp.title}")
    grp.layer = layer_name
    grp.material = {"color": comp.color_rgb, "opacity": 1.0}
    scene.groups.append(grp)


def main() -> None:
    """Generate ``palladio_five_orders.igz`` (45 parts) and ``palladio_monuments.igz`` (27)."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from core.layers import Layer
    from core.scene import Scene
    from formats.igz import save_scene
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication(sys.argv)
    out_dir = REPO_ROOT / "ingetrazo_3d"
    out_dir.mkdir(parents=True, exist_ok=True)
    static_models = REPO_ROOT / "docsrc" / "_static" / "models"
    static_models.mkdir(parents=True, exist_ok=True)

    # 1. Palladio Five Orders (.igz — 45 components across 5 layers)
    d_mm = Fraction(600)
    d_m = float(d_mm) / 1000.0
    spacing_x = 4.4 * d_m
    scene_ord = Scene()
    scene_ord.clear()
    for idx, slug in enumerate(PALLADIO_ORDERS):
        layer_name = f"{idx + 1}_{slug.title()}"
        scene_ord.layers.append(Layer(layer_name))
        x_off = (idx - 2.0) * spacing_x
        for comp in build_palladio_order_components_3d(slug, diameter_mm=d_mm):
            _add_component_to_scene(
                scene_ord, comp, x_offset=x_off, y_offset=0.0, layer_name=layer_name
            )
    scene_ord.version += 1
    ord_igz = out_dir / "palladio_five_orders.igz"
    save_scene(scene_ord, ord_igz)
    shutil.copy2(ord_igz, static_models / "palladio_five_orders.igz")
    print(
        f"Saved {ord_igz.name} ({len(scene_ord.groups)} components, "
        f"{sum(len(g.mesh.faces) for g in scene_ord.groups)} faces)"
    )

    # 2. Palladio Four Iconic Monuments (.igz — 27 components across 4 layers)
    placements = [
        ("la_rotonda", -28.0, -24.0),
        ("basilica_serliana", 24.0, -24.0),
        ("cismone_bridge", -26.0, 24.0),
        ("pantheon_rome", 26.0, 22.0),
    ]
    scene_mon = Scene()
    scene_mon.clear()
    for idx, (slug, x_off, y_off) in enumerate(placements):
        layer_name = f"{idx + 1}_{slug}"
        scene_mon.layers.append(Layer(layer_name))
        for comp in build_monument_components_3d(slug):
            _add_component_to_scene(
                scene_mon, comp, x_offset=x_off, y_offset=y_off, layer_name=layer_name
            )
    scene_mon.version += 1
    mon_igz = out_dir / "palladio_monuments.igz"
    save_scene(scene_mon, mon_igz)
    shutil.copy2(mon_igz, static_models / "palladio_monuments.igz")
    print(
        f"Saved {mon_igz.name} ({len(scene_mon.groups)} components, "
        f"{sum(len(g.mesh.faces) for g in scene_mon.groups)} faces)"
    )


if __name__ == "__main__":
    main()
