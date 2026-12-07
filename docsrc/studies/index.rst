:navigation: header
:order: 10
:nav_title: Studies
:breadcrumb_title: Studies
:title: 3D Architectural Studio & 2D Proportion Studies
:excerpt: 72 individually watertight 3D components across Palladio's Five Classical Orders (Book I) and Four Iconic Monuments (La Rotonda, Basilica Palladiana, Cismone Truss Bridge, Pantheon), plus exact Book I harmonic room models.
:featured_image: /_static/images/palladio_monuments_3d.png
:card_image: /_static/images/palladio_monuments_3d.png

======================================================
Palladio — 3D Component Studio & 2D Proportion Studies
======================================================

.. rubric:: 72 Individually Watertight 3D Components · Five Classical Orders (Book I) · Four Iconic Monuments (Books II–IV)

Following Digital Scriptorium content/code separation, executable exact-rational 2D geometry and 3D CAD solids live outside the 1570 Venetian folios in ``src/phiarchitect/palladio/models/`` and are organized hierarchically below.

3D Component Studio Collections
-------------------------------

Browse either 3D studio collection below — each features a live zero-dependency **WebGL2 3D explorer** (orbit, zoom, explode slider, shading modes, and component isolation), studio PNG plates, standalone per-component ``.obj`` files, and native **IngeTrazo ``.igz``** projects:

.. collection::
   :sort: order
   :layout: cards

2D Exact-Rational Proportions (Book I, Ch. 14–23)
-------------------------------------------------

In Book I, Palladio measures all five classical orders in **60-minute lower column diameters (``D = 60'``)** (distinct from Vignola's half-diameter module) and ties domestic vaulted room heights in :doc:`/quattro_libri_1570/book_01_orders_elements/ch21_24_harmonic_rooms/index` to **seven musical room shapes** and **three harmonic ceiling means** (*Arithmetic*, *Geometric*, and *Harmonic*):

.. figure:: /_static/images/palladio_five_orders_2d.svg
   :alt: Andrea Palladio Book I Five Classical Orders Exact Proportions
   :align: center

   **Book I Five Classical Orders (Module ``D = 60'``)** generated from exact ``fractions.Fraction`` ratios by :func:`phiarchitect.palladio.models.render_five_orders_svg`.

.. figure:: /_static/images/palladio_harmonic_rooms_2d.svg
   :alt: Palladio Book I Ch. 21-23 Seven Ideal Room Shapes and Three Harmonic Means
   :align: center

   **Book I Ch. 21 & 23 — Seven Ideal Room Proportions & Arithmetic/Geometric/Harmonic Vault Means** rendered by :func:`phiarchitect.palladio.models.render_harmonic_rooms_svg`.

Native IngeTrazo 3D Projects & FreeCAD ``maker`` Exports
--------------------------------------------------------

Every one of the **72 architectural components** is verified strictly watertight (``verify_watertight == (0, 0)``) and packaged for direct 3D BIM/CAD work:

- **Native IngeTrazo Five Orders Project (45 Components · 5 Layers)**: `palladio_five_orders.igz <../_static/models/palladio_five_orders.igz>`_
- **Native IngeTrazo Monuments Project (27 Components · 4 Layers)**: `palladio_monuments.igz <../_static/models/palladio_monuments.igz>`_
- **72 Individual Component ``.obj`` Files + 9 Full ``.obj``/``.mtl`` Assemblies** under ``docsrc/_static/models/`` and **18 IngeTrazo IFC / FreeCAD ``maker`` specs** under ``docsrc/studies/assets/``.
