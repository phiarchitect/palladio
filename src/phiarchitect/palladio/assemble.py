"""Deterministic Digital Scriptorium assembler for Palladio's *Quattro Libri* (1570)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        emit_repo_stats_rst,
        load_structure_map,
        parse_folio_rst,
        render_provenance_table,
        sync_unit_graphics,
    )
except ModuleNotFoundError:  # Fallback to sibling checkout in monorepo
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        emit_repo_stats_rst,
        load_structure_map,
        parse_folio_rst,
        render_provenance_table,
        sync_unit_graphics,
    )

EDITION_SLUG = "quattro_libri_1570"
BOOK_DOCSRC = "quattro_libri_1570"
GH_ORG = "phiarchitect"
GH_REPO = "palladio"
GH_BRANCH = "main"

__all__ = [
    "BOOK_DOCSRC",
    "EDITION_SLUG",
    "assemble_edition",
    "main",
]


def _write_if_changed(path: Path, content: str, *, write: bool) -> bool:
    existing = path.read_text(encoding="utf-8") if path.is_file() else None
    changed = existing != content
    if write and changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return changed


def _discover_units(smap: dict[str, Any]) -> list[tuple[str, list[str], dict[str, Any]]]:
    """Return ordered ``(unit_rel, folio_ids, meta)`` tuples from ``structure_map.json``."""
    ordered: list[str] = []
    by_unit: dict[str, list[str]] = {}
    meta_by_unit: dict[str, dict[str, Any]] = {}
    for fid, info in sorted((smap.get("folios") or {}).items()):
        if not isinstance(info, dict):
            continue
        unit = str(info.get("unit") or "").strip().strip("/")
        if not unit:
            continue
        if unit not in by_unit:
            ordered.append(unit)
            by_unit[unit] = []
            meta_by_unit[unit] = info
        by_unit[unit].append(fid)
    return [(u, by_unit[u], meta_by_unit[u]) for u in ordered]


def _render_heading(title: str) -> str:
    return f"{title}\n{'=' * len(title)}"


def _render_figures(records: list[FolioRecord]) -> str:
    blocks: list[str] = []
    for rec in records:
        for gfx in rec.graphics:
            if not gfx.publish_png:
                continue
            caption = gfx.caption or rec.title
            blocks.append(
                f".. figure:: {gfx.file}\n"
                f"   :class: archival-plate\n"
                f"   :alt: {caption}\n\n"
                f"   {caption}"
            )
    return "\n\n".join(blocks)


def _render_track_doc(
    *,
    title: str,
    tracks: str,
    folios_header: str,
    order: int,
    nav_title: str,
    excerpt: str,
    body: str,
    figure_block: str = "",
    extra_meta: dict[str, str] | None = None,
) -> str:
    lines = [
        ":layout: book",
        f":order: {order}",
        f":nav_title: {nav_title}",
        f":tracks: {tracks}",
        f":folios: {folios_header}",
    ]
    if excerpt:
        lines.append(f":excerpt: {excerpt}")
    if extra_meta:
        for k, v in extra_meta.items():
            if v:
                lines.append(f":{k}: {v}")
    lines.extend(["", _render_heading(title), ""])
    if figure_block:
        lines.extend([figure_block, ""])
    if body.strip():
        lines.extend([body.strip(), ""])
    return "\n".join(lines).rstrip() + "\n"


def assemble_edition(
    repo_root: str | Path,
    *,
    write: bool = True,
    notes_only: bool = False,
) -> dict[str, Any]:
    """Deterministically compile ``docsrc/quattro_libri_1570/`` from folio sources."""
    edition = EDITION_SLUG
    root = Path(repo_root).expanduser().resolve()
    ed_dir = root / "resources" / edition
    folio_dir = ed_dir / "folios"
    smap = load_structure_map(ed_dir)
    book_docsrc = root / "docsrc" / str(smap.get("book_docsrc") or BOOK_DOCSRC)

    audit = audit_edition_structure(ed_dir)
    collections_res = assemble_collection_containers(
        ed_dir, book_docsrc, write=write and not notes_only
    )

    changed_files: list[str] = []
    units_report: list[dict[str, Any]] = []

    # 1. Container summaries (Book Root + Books I, II, III, IV)
    if not notes_only:
        summaries_dir = ed_dir / "summaries"
        for coll in smap.get("collections") or []:
            rel = str(coll.get("path") or "").strip().strip("/")
            src_name = "book.rst" if not rel else f"{rel}.rst"
            dst_rel = Path("summary.rst") if not rel else Path(rel) / "summary.rst"
            src_sum = summaries_dir / src_name
            if not src_sum.is_file():
                continue
            c_title = f"{coll.get('title', src_name.removesuffix('.rst'))} — Summary"
            c_tracks = str(coll.get("tracks") or "English: index | Summary: summary")
            rendered = (
                f":layout: book\n:tracks: {c_tracks}\n\n"
                f"{_render_heading(c_title)}\n\n"
                f"{src_sum.read_text(encoding='utf-8').strip()}\n"
            )
            dst_path = book_docsrc / dst_rel
            if _write_if_changed(dst_path, rendered, write=write):
                changed_files.append(dst_path.relative_to(root).as_posix())

    # 2. Chapter units (English: index | Italian: it | Summary: summary | Notes: notes)
    tracks_str = "English: index | Italian: it | Summary: summary | Notes: notes"
    for unit_rel, fids, umeta in _discover_units(smap):
        records = [
            parse_folio_rst(folio_dir / f"{fid}.rst", structure_entry=smap["folios"][fid])
            for fid in fids
            if (folio_dir / f"{fid}.rst").is_file()
        ]
        if not records:
            continue

        unit_dir = book_docsrc / unit_rel
        folios_hdr = ", ".join(f"{edition}:{fid}" for fid in fids)
        order_num = int(umeta.get("order") or 1)
        en_title = str(umeta.get("title") or records[0].title)
        it_title = str(umeta.get("it_title") or en_title)
        nav_title = str(umeta.get("nav_title") or umeta.get("page") or records[0].page or fids[0])
        fig_block = _render_figures(records)
        card_img = next((g.file for r in records for g in r.graphics if g.publish_png), "")

        en_src = ed_dir / "translations" / f"{unit_rel}.rst"
        sum_src = ed_dir / "summaries" / f"{unit_rel}.rst"
        notes_src = ed_dir / "notes" / f"{unit_rel}.rst"
        it_body = "\n\n".join("\n\n".join(r.body_blocks) for r in records)
        en_body = en_src.read_text(encoding="utf-8").strip() if en_src.is_file() else it_body
        sum_body = sum_src.read_text(encoding="utf-8").strip() if sum_src.is_file() else ""
        notes_body = notes_src.read_text(encoding="utf-8").strip() if notes_src.is_file() else ""
        excerpt = sum_body.splitlines()[0][:220] if sum_body else en_title

        if not notes_only:
            if write:
                sync_unit_graphics(records, unit_dir, invert_art_pngs=True)

            idx_doc = _render_track_doc(
                title=en_title,
                tracks=tracks_str,
                folios_header=folios_hdr,
                order=order_num,
                nav_title=nav_title,
                excerpt=excerpt,
                body=en_body,
                figure_block=fig_block,
                extra_meta={
                    "canonical_id": nav_title,
                    "featured_image": card_img,
                    "card_image": card_img,
                    "media_style": "dark-plate" if card_img else "",
                },
            )
            if _write_if_changed(unit_dir / "index.rst", idx_doc, write=write):
                changed_files.append((unit_dir / "index.rst").relative_to(root).as_posix())

            it_doc = _render_track_doc(
                title=it_title,
                tracks=tracks_str,
                folios_header=folios_hdr,
                order=order_num,
                nav_title=nav_title,
                excerpt="",
                body=it_body,
                figure_block=fig_block,
            )
            if _write_if_changed(unit_dir / "it.rst", it_doc, write=write):
                changed_files.append((unit_dir / "it.rst").relative_to(root).as_posix())

            sum_doc = _render_track_doc(
                title=f"{en_title} — Summary",
                tracks=tracks_str,
                folios_header=folios_hdr,
                order=order_num,
                nav_title=nav_title,
                excerpt="",
                body=sum_body,
            )
            if _write_if_changed(unit_dir / "summary.rst", sum_doc, write=write):
                changed_files.append((unit_dir / "summary.rst").relative_to(root).as_posix())

        prov = render_provenance_table(
            records,
            repo_root=root,
            gh_org=GH_ORG,
            gh_repo=GH_REPO,
            gh_branch=GH_BRANCH,
            unit_rel_docsrc=f"{BOOK_DOCSRC}/{unit_rel}",
        )
        notes_full = f"{notes_body}\n\n{prov}".strip() if notes_body else prov
        notes_doc = _render_track_doc(
            title=f"{en_title} — Critical Notes",
            tracks=tracks_str,
            folios_header=folios_hdr,
            order=order_num,
            nav_title=nav_title,
            excerpt="",
            body=notes_full,
        )
        if _write_if_changed(unit_dir / "notes.rst", notes_doc, write=write):
            changed_files.append((unit_dir / "notes.rst").relative_to(root).as_posix())

        units_report.append(
            {
                "unit": unit_rel,
                "folios": fids,
                "graphics": sum(len(r.graphics) for r in records),
            }
        )

    stats_res = emit_repo_stats_rst(root, write=write and not notes_only)
    return {
        "ok": bool(audit.get("ok")),
        "edition": edition,
        "audit": audit,
        "collections_count": len(collections_res),
        "collections": collections_res,
        "units_count": len(units_report),
        "units": units_report,
        "changed_count": len(changed_files),
        "changed_files": changed_files,
        "stats_written": bool(stats_res),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Palladio Book Codex assembly."""
    parser = argparse.ArgumentParser(description="Assemble Palladio *Quattro Libri* (1570) Codex.")
    parser.add_argument("--repo", default=".", help="Repository root path")
    parser.add_argument("--edition", default=EDITION_SLUG, help="Edition slug")
    parser.add_argument("--check", action="store_true", help="Dry-run check mode")
    parser.add_argument("--notes-only", action="store_true", help="Update notes only")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)
    res = assemble_edition(args.repo, write=not args.check, notes_only=args.notes_only)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Assembled {res['units_count']} units (ok={res['ok']})")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
