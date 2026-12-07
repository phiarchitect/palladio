:navigation: header
:order: 15
:nav_title: About
:breadcrumb_title: About

=====
About
=====

.. rubric:: Extracting Historical Semantic Knowledge & Repurposing It for Exact Symbolic Reasoning

About This Edition
------------------

Andrea Palladio • I Quattro Libri dell'Architettura (Venice, 1570) • Digital Scriptorium Codex & 2D/3D Models

Digital Edition of *The Four Books of Architecture* (Andrea Palladio), structured under :doc:`/quattro_libri_1570/index` with 3D architectural studies in :doc:`/studies/index` and prosopographical, source, and bibliographic apparatus in :ref:`persons`, :ref:`sources`, and :ref:`bibliography`.


Sources, Provenance & Repository Architecture
---------------------------------------------

- **Python Package**: ``src/phiarchitect/palladio/`` (Python 3.13)
- **Digital Edition Track**: ``docsrc/quattro_libri_1570/`` (``:layout: book``)
- **Edition Structure Map**: ``resources/quattro_libri_1570/structure_map.json``
- **Archival PDFs & Folios**: ``resources/quattro_libri_1570/pdfs/`` (parsed via ``publish folio-ingest``)
- **Scholarly Apparatus**: ``resources/persons.json``, ``resources/citations.json``, ``resources/glossary.json``
- **Automated Verification**: ``tests/`` (``pytest`` + ``ruff``) and ``docsrc/`` (``publish build``)
