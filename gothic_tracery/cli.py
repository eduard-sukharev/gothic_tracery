#!/usr/bin/env python3
"""
CLI entry point for Gothic Window Tracery generation.

Run with no arguments for a single random window.
Specify any subset of parameters to control; the rest are randomized.

Examples:
    python -m gothic_tracery.cli
    python -m gothic_tracery.cli --rosette-type circle --n-foils 4
    python -m gothic_tracery.cli --n-subwindows 2 --rosette-type triangle
    python -m gothic_tracery.cli --count 5 --seed 42
"""

import argparse
import random
import sys

from .styles import resolve_window_params, build_window, _is_2_3_smooth
from .renderers import SVGRenderer


# ── Filename generation ───────────────────────────────────────────────

def _make_filename(params, index=None):
    n_label = params['user_subwindows']
    base = f"gothic_window_n{n_label}"

    rtype = params['rosette_type']
    n_foils = params['n_foils']

    if n_foils > 0 and params['n_subwindows'] > 0:
        if rtype == 'triangle':
            base += "_triangle"
        else:
            base += f"_{rtype}_f{n_foils}"

    if index is not None:
        base += f"_{index:03d}"
    return base + ".svg"


def _describe(params):
    n_foils = params['n_foils']
    n_subwindows = params['n_subwindows']
    user = params['user_subwindows']
    rtype = params['rosette_type']

    label = "1 pane" if user == 1 else f"{user} lancets"
    rosette_label = (
        "no rosette"
        if n_foils == 0 or n_subwindows == 0
        else f"{rtype} ({n_foils} foils)" if rtype == 'circle'
        else f"{rtype}"
    )
    return f"  [{label}, {rosette_label}]"


# ── CLI ───────────────────────────────────────────────────────────────

def create_parser():
    parser = argparse.ArgumentParser(
        description="Generate Gothic window tracery SVGs with parametric control.",
    )
    parser.add_argument('-r', '--rosette-type', choices=['circle', 'triangle'],
                        help='Rosette style (default: random)')
    parser.add_argument('-f', '--n-foils', type=int,
                        help='Foil count: 3, 4, 6, or 8 (circle); fixed 3 (triangle)')
    parser.add_argument('-s', '--n-subwindows', type=int,
                        help='Lancets: 2-3-smooth numbers (1, 2, 3, 4, 6, 8, 9, 12, ...); 1 = single pane')
    parser.add_argument('--n-cusps', type=int,
                        help='Cusps per pane (default: 3; 0 = none)')
    parser.add_argument('-o', '--output',
                        help='Output SVG filename (default: auto-generated)')
    parser.add_argument('-c', '--count', type=int, default=1,
                        help='Number of windows to generate (default: 1)')
    parser.add_argument('--seed', type=int,
                        help='Random seed for reproducibility')
    parser.add_argument('--no-rosette', action='store_true',
                        help='Suppress rosette entirely')
    parser.add_argument('--width', type=float, default=4.0)
    parser.add_argument('--height', type=float, default=6.0)
    parser.add_argument('--excess', type=float, default=1.0)
    parser.add_argument('--foil-type', choices=['round', 'pointed'], default='round')
    parser.add_argument('--pointedness', type=float, default=1.15)
    parser.add_argument('--orientation', choices=['standing', 'lying'], default='standing')
    parser.add_argument('--group-factor', type=int, choices=[2, 3],
                        help='Grouping factor at each level (default: auto)')
    parser.add_argument('--sub-rosette-type', choices=['circle', 'triangle'],
                        help='Rosette type for sub-levels (default: same as root)')
    parser.add_argument('--sub-n-foils', type=int,
                        help='Foil count for sub-level rosettes')
    parser.add_argument('--thickness', type=float, default=0.08,
                        help='Stone border thickness (default: 0.08; 0 = thin mode)')
    parser.add_argument('--foil-radius-ratio', type=float, default=0.5,
                        help='Foil size: 0.0 = tangent foils, 1.0 = widest '
                             '(default: 0.5)')
    parser.add_argument('--cusp-radius-ratio', type=float, default=0.5,
                        help='Cusp size: 0.0 = tangent cusps, 1.0 = widest '
                             '(default: 0.5)')
    parser.add_argument('--debug', action='store_true',
                        help='Render construction geometry (circles, lines, labeled points)')
    return parser


def main(argv=None):
    parser = create_parser()
    args = parser.parse_args(argv)

    # ── Validate count ───────────────────────────────────────────────
    if args.count < 1:
        print(f"Error: --count must be >= 1 (got {args.count}).",
              file=sys.stderr)
        sys.exit(1)

    if args.seed is not None:
        random.seed(args.seed)

    if args.output and args.count > 1:
        print("Warning: --output ignored when --count > 1; "
              "using auto-generated filenames.", file=sys.stderr)

    renderer = SVGRenderer()

    for i in range(args.count):
        try:
            kw = resolve_window_params(
                rosette_type=args.rosette_type,
                n_foils=args.n_foils,
                n_subwindows=args.n_subwindows,
                no_rosette=args.no_rosette,
                width=args.width,
                height=args.height,
                excess=args.excess,
                foil_type=args.foil_type,
                pointedness=args.pointedness,
                orientation=args.orientation,
                n_cusps=args.n_cusps if args.n_cusps is not None else 3,
                sub_rosette_type=args.sub_rosette_type,
                sub_n_foils=args.sub_n_foils,
                group_factor=args.group_factor,
                randomize_missing=True,
                rng=random,
                foil_radius_ratio=args.foil_radius_ratio,
                cusp_radius_ratio=args.cusp_radius_ratio,
            )
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        if args.count == 1 and args.output:
            fname = args.output
        else:
            fname = _make_filename(kw, index=i if args.count > 1 else None)

        print(f"Generating {fname} ...")
        print(_describe(kw))

        sub_rt = kw.pop('sub_rosette_type', None)
        sub_nf = kw.pop('sub_n_foils', None)
        gf = kw.pop('group_factor', None)
        del kw['user_subwindows']
        win = build_window(**kw, sub_rosette_type=sub_rt, sub_n_foils=sub_nf,
                           group_factor=gf, thickness=args.thickness,
                           debug=args.debug, rng=random)
        renderer.render(win, fname)

    print("\nDone.")


if __name__ == '__main__':
    main()
