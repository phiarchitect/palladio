# phiarchitect/palladio

Digital Scriptorium Book Codex (`:layout: book`) and 72-component watertight 3D architectural studio for **Andrea Palladio**, *I Quattro Libri dell'Architettura* (Venice: Dominico de' Franceschi, 1570).

## Structure

- `resources/quattro_libri_1570/` — Primary source witness (`pdfs/qvattrolibridel00pall.pdf`, git-ignored), 300-DPI folio scans (`scans/`, git-ignored), vision-transcribed Italian & English `<NNNN>.rst` folios, figure crop manifests `<NNNN>.json`, `structure_map.json`, summaries, and notes.
- `src/phiarchitect/palladio/assemble.py` — Deterministic source-first Book Codex compiler (`publish assemble`).
- `src/phiarchitect/palladio/models/` — Executable exact-rational 2D proportion models (`orders_2d.py`: Five Orders in 60-minute diameter modules + Book I Ch. 21/23 Seven Ideal Rooms & Harmonic Means), watertight 3D Five Orders (`orders_3d.py`: 45 closed solids), watertight 3D Palladian Monuments (`monuments_3d.py`: *La Rotonda*, *Basilica Palladiana Serliana*, *Cismone Truss Bridge*, and *The Pantheon* — 27 closed solids), and software Z-buffered 3D studio renderer (`render_3d.py`).
- `ingetrazo_3d/` — Native IngeTrazo `.igz` project builders (`palladio_five_orders.igz` & `palladio_monuments.igz`).
- `docsrc/quattro_libri_1570/` — Compiled `:layout: book` edition covering all Four Books (`English · Italian · Summary · Notes`).
- `docsrc/studies/` — Interactive zero-dependency WebGL2 3D explorer, studio PNG renders, 2D `.euclid-graphic` SVGs, and dedicated per-order & per-monument study pages.

## Verification Gates

- `pytest` (all 72 components strictly watertight `unpaired == 0`, exact Palladian module & harmonic mean checks, CLI, SVGs, and codex assembler zero-drift)
- `ruff check src tests demos ingetrazo_3d` (0 errors)
- `publish audit-book --repo . --strict` (0 issues)
- `publish build --repo . --clean` (0 warnings)
