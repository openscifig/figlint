"""Command-line interface for figlint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .checker import check_file
from .specs import JOURNAL_SPECS, SPECS_CHECKED, VERIFIED_SPECS, get_spec


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="figlint",
        description=(
            "Pre-submission checker for scientific graphical abstracts and "
            "TOC graphics against verified publisher guidelines."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    specs_p = sub.add_parser("specs", help="List supported publisher specs")
    specs_p.add_argument("--json", action="store_true", help="Output JSON")
    specs_p.add_argument(
        "--all",
        action="store_true",
        help="Include unverified publishers that only carry official guide links",
    )

    check_p = sub.add_parser(
        "check", help="Check an image file against a publisher specification"
    )
    check_p.add_argument("file", help="Path to the image file")
    check_p.add_argument(
        "--journal",
        "-j",
        required=True,
        help="Publisher spec id (elsevier, mdpi, ieee, acs, rsc-advances)",
    )
    check_p.add_argument(
        "--no-grayscale",
        action="store_true",
        help="Skip optional Pillow-based grayscale colour-clash check",
    )
    check_p.add_argument("--json", action="store_true", help="Output JSON")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "specs":
        items = JOURNAL_SPECS if args.all else VERIFIED_SPECS
        if args.json:
            payload = {
                "specsChecked": SPECS_CHECKED,
                "specs": [s.to_dict() for s in items],
            }
            print(json.dumps(payload, indent=2))
        else:
            print(f"Verified publisher specs (checked {SPECS_CHECKED}):")
            for spec in items:
                tag = "verified" if spec.verified else "link only"
                size = f" — {spec.size}" if spec.size else ""
                print(f"  {spec.id:<16} [{tag}] {spec.publisher}{size}")
        return 0

    if args.command == "check":
        spec = get_spec(args.journal)
        if spec is None:
            valid = ", ".join(s.id for s in JOURNAL_SPECS)
            print(
                f"Unknown publisher id '{args.journal}'. Known ids: {valid}",
                file=sys.stderr,
            )
            return 2
        if not spec.verified:
            print(
                f"No numeric rule verified for '{spec.id}' yet. "
                f"See official guide: {spec.url}",
                file=sys.stderr,
            )
            return 2

        path = Path(args.file)
        if not path.is_file():
            print(f"File not found: {path}", file=sys.stderr)
            return 2

        meta, checks = check_file(
            path, spec, check_grayscale=not args.no_grayscale
        )
        has_fail = any(c.status == "fail" for c in checks)

        if args.json:
            payload = {
                "file": str(path),
                "journal": spec.id,
                "publisher": spec.publisher,
                "specsChecked": SPECS_CHECKED,
                "meta": meta.to_dict(),
                "checks": [c.to_dict() for c in checks],
                "passed": not has_fail,
            }
            print(json.dumps(payload, indent=2))
        else:
            print(f"{path.name} — {spec.publisher} (checked {SPECS_CHECKED})")
            for c in checks:
                print(f"  [{c.status.upper():<4}] {c.label}: {c.detail}")
            print(f"Result: {'FAIL' if has_fail else 'PASS'}")
        return 1 if has_fail else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
