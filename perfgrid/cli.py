"""Command line: perfgrid 300 200 --size 4 --pitch 6 --out grille"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import SHAPES, Pattern
from .export import to_dxf, to_svg


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="perfgrid",
        description="Lay out a perforated sheet-metal panel and export SVG + DXF.",
    )
    ap.add_argument("width", type=float, help="panel width in mm")
    ap.add_argument("height", type=float, help="panel height in mm")
    ap.add_argument("--shape", choices=SHAPES, default="round")
    ap.add_argument("--size", type=float, default=3.0,
                    help="hole diameter / side / across-flats in mm (default 3)")
    ap.add_argument("--pitch", type=float, default=5.0,
                    help="centre-to-centre spacing in mm (default 5)")
    ap.add_argument("--margin", type=float, default=10.0,
                    help="unperforated border in mm (default 10)")
    ap.add_argument("--straight", action="store_true",
                    help="straight rows instead of 60-degree stagger")
    ap.add_argument("--out", type=Path, help="write <out>.svg and <out>.dxf")
    ap.add_argument("--feed", type=float, default=0.0,
                    help="laser feed in mm/min, adds a rough cut-time estimate")
    ap.add_argument("--pierce", type=float, default=0.5,
                    help="seconds per pierce for the estimate (default 0.5)")
    ap.add_argument("--json", action="store_true", help="print stats as JSON")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        p = Pattern(args.width, args.height, shape=args.shape, size=args.size,
                    pitch=args.pitch, margin=args.margin, stagger=not args.straight)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    stats = p.stats()
    if args.feed > 0:
        stats["est_cut_minutes"] = round(p.estimate_cut_time(args.feed, args.pierce), 1)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.with_suffix(".svg").write_text(to_svg(p))
        args.out.with_suffix(".dxf").write_text(to_dxf(p))
        stats["files"] = [str(args.out.with_suffix(".svg")), str(args.out.with_suffix(".dxf"))]

    if args.json:
        print(json.dumps(stats, indent=2))
    else:
        for k, v in stats.items():
            print(f"{k:>30}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
