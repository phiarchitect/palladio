:navigation: footer
:order: 10
:nav_title: Usage

=====
Usage
=====

Run the ``palladio`` command-line interface or verify the codex and 2D/3D models locally with ``uv`` on Python 3.13:

.. code-block:: bash

   palladio --help
   uv run --no-sync pytest
   ruff check src tests demos ingetrazo_3d
   publish assemble --check
   publish audit-book --strict
   publish build --clean
