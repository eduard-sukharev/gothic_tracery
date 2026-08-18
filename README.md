# Gothic Window Tracery

Procedural generation of Gothic window tracery — parametric, recursive, and rendered to SVG. Inspired by the paper *Generative parametric design of Gothic window tracery*.

![Example](gothic_window_n8_circle_f4.svg)

## Overview

This package generates authentic Gothic window tracery as a **recursive tree** of arches, rosettes, cusps, and mullions. A single `build_window()` call produces a `WindowGeometry` tree that an `SVGRenderer` walks to emit SVG paths.

Three layers:

1. **Geometry** — pure math primitives (`Point`, `Arc`, circle/ellipse intersections) plus strategy objects for rosettes and arch shapes.
2. **Tree assembly** — `build_window()` recursively groups panes into `ComposedWindow` nodes by factor 2 or 3.
3. **Rendering** — `SVGRenderer` walks the tree and emits SVG for outer arches, sub-arches, rosettes (at every level), cusps, and mullions.

## Requirements

- Python 3.10+
- No third-party dependencies (stdlib only)

## Installation

```bash
pip install -e .
```

This also installs the `gothic-tracery` console script.

## Usage

### CLI

```bash
# Random window
python -m gothic_tracery.cli

# Circle rosette with 4 foils
python -m gothic_tracery.cli --rosette-type circle --n-foils 4

# Triangle rosette with 2 lancets
python -m gothic_tracery.cli --n-subwindows 2 --rosette-type triangle

# Five reproducible windows
python -m gothic_tracery.cli --count 5 --seed 42
```

Each run writes an SVG file to the current directory.

### Key options

| Option | Effect |
|--------|--------|
| `-r, --rosette-type` | `circle` or `triangle` |
| `-f, --n-foils` | Foil count: 3, 4, 6, or 8 (circle); fixed 3 (triangle) |
| `-s, --n-subwindows` | Lancets: 2-3-smooth numbers (1, 2, 3, 4, 6, 8, 9, 12, …); 1 = single pane |
| `--n-cusps` | Cusps per pane (default 3; 0 = none) |
| `--foil-radius-ratio` | Foil size: 0.0 = tangent foils, 1.0 = widest (default 0.5) |
| `--cusp-radius-ratio` | Cusp size: 0.0 = tangent cusps, 1.0 = widest (default 0.5) |
| `--thickness` | Stone border thickness (default 0.08; 0 = thin mode) |
| `--excess` | Arch shape: 1.0 = equilateral, >1.0 = pointed, <1.0 = four-centered |
| `--orientation` | `standing` or `lying` |
| `--group-factor` | Grouping factor at each level: 2 or 3 (default auto) |
| `--sub-*` | Independent rosette config for intermediate tree levels |
| `--count`, `--seed` | Generate N windows; reproducible seeding |
| `--debug` | Render construction geometry (circles, lines, labeled points) |
| `-o, --output` | Output filename (single-window runs) |

### Library

```python
from gothic_tracery import build_window, SVGRenderer

win = build_window(
    width=4.0, height=6.0, excess=1.0,
    n_subwindows=2, n_foils=4, rosette_type='circle',
)
SVGRenderer().render(win, 'window.svg')
```

## How it works

### Recursive tree grouping

`n_subwindows` must be **2-3-smooth** (n = 2^a × 3^b). The tree is built recursively:

- **n ≤ 3**: create n leaf `WindowPane`s, wrap in a `ComposedWindow`.
- **n > 3**: choose a grouping factor k ∈ {2, 3}, split into k groups of n/k panes, recurse.

Every `ComposedWindow` at every level can host its own rosette, independently configured via the `sub-*` options.

### Rosette geometry

Multi-foil rosettes use an **inscribed-polygon construction**: a regular N-gon is inscribed in the rosette circle, and each foil circle is internally tangent to the rosette circle and intersects its neighbors. Foil radius is capped so adjacent circles at least touch:

```
min_ratio = sin(π/n) / (1 + sin(π/n))
```

Circle rosettes are positioned via an **Apollonius ellipse** — the center lies on the ellipse with foci at the outer arch and side-pane arc centers, solved by `ellipse_line_intersection()`.

### Central pane lowering

When a `ComposedWindow` has 3+ odd children and a rosette, the middle child's arch is lowered so its tip meets the rosette bottom. This applies recursively at every tree level.

## Project layout

```
gothic_tracery/
  __init__.py     # Public re-exports
  cli.py          # CLI entry point
  geometry.py     # Math primitives (Point, Arc, intersections, rosettes, cusps)
  renderers.py    # SVGRenderer (walks the tree recursively)
  styles.py       # build_window() — recursive tree assembly
  types.py        # WindowGeometry, ComposedWindow, WindowPane, RosetteInstance
  shapes.py       # ArchShape protocol + PointedArch
  rosettes.py     # RosetteGenerator/RosetteLayout strategies
  debug.py        # Debug recorder for construction geometry
tests/
  test_smoke.py   # Smoke tests: CLI, validation, recursive structure
```

## Testing

```bash
python -m pytest
```

## License

See the repository for license details.
