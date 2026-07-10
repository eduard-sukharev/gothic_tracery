# Gothic Window Tracery — AGENTS.md

## Project structure

Package-based Python project. No tests yet, no CI. Python 3.7.

```
gothic_tracery/
  __init__.py           # Public re-exports
  cli.py                # CLI entry point (8 configs)
  geometry.py           # Math primitives: Point, Arc, circle_intersection,
                        #   ellipse_line_intersection, multi_foil_rosette,
                        #   generate_pane_cusps, convex_triangle_rosette
  renderers.py          # SVGRenderer (walks ComposedWindow tree)
  styles.py             # build_window() — recursive tree assembly
  types.py              # WindowGeometry, ComposedWindow, WindowPane,
                        #   RosetteInstance dataclasses
  shapes.py             # ArchShape protocol + PointedArch
  rosettes.py           # RosetteGenerator/RosetteLayout strategies:
                        #   MultiFoilRosette, CentralRosetteLayout,
                        #   PerSubWindowLayout, ConvexTriangleRosette,
                        #   ConvexTriangleLayout
Generative_parametric_design_of_Gothic_window_trac.md  # OCR paper text
Generative_parametric_design_of_Gothic_window_trac.pdf # Original paper
.github/
  workflows/
    python-package.yml  # CI: lint with ruff, test with pytest
```

## How to run

```bash
python3 -m gothic_tracery.cli
```

Generates 8 SVG files in the repo root (no dependencies beyond stdlib).

## Architecture

Two layers (graph.py was removed — see git history for PlanarGraph):

1. **Geometry** (`geometry.py`, `shapes.py`, `rosettes.py`, `types.py`) — pure math + strategy objects. Produces `WindowGeometry` with a recursive `ComposedWindow`/`WindowPane` tree.
2. **Rendering** (`renderers.py`) — `SVGRenderer` walks the tree and emits SVG paths.

Wired together in `styles.py` (tree assembly) and `cli.py` (entry point).

## Coordinate system

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

## Core types

- `WindowGeometry` — root container: `width`, `height`, `root: ComposedWindow`, convenience fields
- `ComposedWindow` — internal node: `outer_arch`, `children: List[WindowSpec]`, `rosette_instances`
- `WindowPane` — leaf node: `arch`, `cutouts` (cusps), `sill_y`
- `RosetteInstance` — `center`, `radius`, `arcs`, `tag`, `boundary_arcs`

## Key parameters (build_window)

| Parameter | Default | Effect |
|-----------|---------|--------|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Window height (arch base to sill) |
| `excess` | 1.0 | Arch shape: 1.0=equilateral, >1.0=pointed, <1.0=four-centered |
| `n_subwindows` | 2 | Number of lancet sub-windows. 0 = single pane with cusps |
| `n_foils` | 3 | Rosette foil count (0 = no rosette) |
| `foil_type` | 'round' | 'round' or 'pointed' |
| `pointedness` | 1.15 | Displacement ratio for pointed foils |
| `orientation` | 'standing' | 'standing' or 'lying' |
| `n_cusps` | 3 | Number of cusps per WindowPane leaf (0 = none) |
| `rosette_type` | 'circle' | 'circle' or 'triangle' |

## Arc sweep rules (critical — easy to get wrong)

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): long way (outward bulge). `long_way=True`.
- **Cusp arcs** (pane cutouts): short way (`long_way=False`).
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Rosette geometry

Foil tangent points are on the **foil circle**, not the main circle:
```
tangent_len = sqrt(d² - r_foil²)
phi = atan2(r_foil, tangent_len)
a = center + tangent_len * (cos(theta-phi), sin(theta-phi))
b = center + tangent_len * (cos(theta+phi), sin(theta+phi))
```

## Circle rosette center via Apollonius (ellipse)

For a rosette circle tangent to the outer arch (internally) and the side pane inner arcs (externally), the center lies on the ellipse with:
- Focus 1: outer arch right arc center (`outer_arch[-1].center`)
- Focus 2: left pane's right arc center (`sub_windows[0].arch[1].center`)
- Constant sum: `r_outer + r_left_pane_right`

Solved via `ellipse_line_intersection()` in geometry.py. For n=2, the right pane's left arc (`sub_windows[-1].arch[0]`) is used instead (mirror symmetry gives the same result).

For equilateral arches (excess=1.0), both foci coincide at `(-2, 0)` — the ellipse degenerates to a circle, and the solver handles it correctly.

## Central pane lowering (3+ odd sub-windows)

For n≥3 odd sub-windows, the central pane's equilateral arch is translated downward so its tip meets the rosette:
- **Triangle rosette**: tip lands on the bottom boundary arc of the convex triangle
- **Circle rosette**: tip lands on the rosette circle bottom (`ri.center.y + ri.radius`)

The arch stays equilateral (excess=1.0) — base points `p_L` and `p_R` are moved from `y=0` to `y=dy`, and the tip is recomputed from the translated base. This is done in `styles.py:263-292`.

## Convex triangle rosette

Between two adjacent sub-arches: three boundary arcs (long-way around circle vertices) plus three inscribed foil circles (trefoil). Foil radii solved by binary search for tangency.

## Cusps

Pane cusps (when `n_subwindows=0`) are circular arcs protruding from the arch into the glass below. Three-cusp trefoil: three equal circles tangent to arch arcs and each other. Coordinates solved geometrically, not iteratively.

## Border plane (thick mode)

Not currently implemented in the tree-walking renderer. Was previously done with `fill-rule="evenodd"` in the old `graph.py`-based pipeline (see git history).

## Common mistakes

- **Center assignment**: In `PointedArch`, left arc center = `mR`, right arc center = `mL`. Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral, excess=1.0), falls back to `center.dist(end)`. Removing breaks equilateral arches.
- **Ellipse intersection line too long** (not too short): must extend ±1000 units, do NOT clamp. The line must be long enough to guarantee intersection.
- **Sweep direction**: Structural arcs use short way, foil arcs use long way. Mixing produces inverted cusps.
- **Rosette ellipse foci**: For n≥3 odd, use left pane's right arc (`sub_windows[0].arch[1]`), not the central pane's left arc. For n=2, use the right pane's left arc (mirror symmetry gives the same result).
- **Picking ellipse intersection**: Pick the higher point (lower y in SVG coords).
- **Convex triangle rosette**: Pane cusps and convex triangle rosettes are independent features; don't confuse their geometry.
