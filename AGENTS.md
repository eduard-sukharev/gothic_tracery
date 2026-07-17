# Gothic Window Tracery — AGENTS.md

## Project structure

Package-based Python project. No tests yet, no CI. Python 3.7.

```
gothic_tracery/
  __init__.py           # Public re-exports
  cli.py                # CLI entry point (random + explicit configs)
  geometry.py           # Math primitives: Point, Arc, circle_intersection,
                        #   ellipse_line_intersection, multi_foil_rosette,
                        #   generate_pane_cusps, convex_triangle_rosette
  renderers.py          # SVGRenderer (walks ComposedWindow tree recursively)
  styles.py             # build_window() — recursive hierarchical tree assembly
  types.py              # WindowGeometry, ComposedWindow, WindowPane,
                        #   RosetteInstance dataclasses
  shapes.py             # ArchShape protocol + PointedArch
  rosettes.py           # RosetteGenerator/RosetteLayout strategies:
                        #   MultiFoilRosette, CentralRosetteLayout,
                        #   PerSubWindowLayout, ConvexTriangleRosette,
                        #   ConvexTriangleLayout
  debug.py              # Debug recorder for construction geometry
Generative_parametric_design_of_Gothic_window_trac.md  # OCR paper text
Generative_parametric_design_of_Gothic_window_trac.pdf # Original paper
.github/
  workflows/
    python-package.yml  # CI: lint with ruff, test with pytest
tests/
  test_smoke.py         # Smoke tests: CLI, validation, recursive structure
  __init__.py
```

## How to run

```bash
python3 -m gothic_tracery.cli
```

Generates 1 random SVG file in the repo root. Use `--count N` for multiple, or specify params explicitly (no dependencies beyond stdlib).

## Architecture

Three layers:

1. **Geometry** (`geometry.py`, `shapes.py`, `rosettes.py`, `types.py`) — pure math + strategy objects. Produces `WindowGeometry` with a recursive `ComposedWindow`/`WindowPane` tree.
2. **Tree assembly** (`styles.py`) — `build_window()` builds the recursive window tree. Previously flat (root → N leaf panes); now recursively groups panes into intermediate `ComposedWindow` nodes by factor 2 or 3.
3. **Rendering** (`renderers.py`) — `SVGRenderer` walks the tree and emits SVG paths for outer arches, sub-arches, rosettes (at every level), cusps, and mullions.

Wired together in `cli.py` (entry point).

### Tree grouping

`n_subwindows` must be 2-3-smooth (n = 2^a × 3^b: 1, 2, 3, 4, 6, 8, 9, 12, 16, …). The tree is built recursively:
- **n ≤ 3**: create n leaf `WindowPane`s directly, wrap in `ComposedWindow`
- **n > 3**: choose grouping factor k ∈ {2, 3}, split into k groups of n/k panes, recurse

Each `ComposedWindow` at every level can host its own rosette. Sub-level rosette config is independently controllable.

## Coordinate system

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

## Core types

- `WindowGeometry` — root container: `width`, `height`, `root: ComposedWindow`, convenience fields
- `ComposedWindow` — internal node: `outer_arch`, `children: List[WindowSpec]`, `rosette_instances`, `sill_y`
- `WindowPane` — leaf node: `arch`, `cutouts` (cusps), `sill_y`
- `RosetteInstance` — `center`, `radius`, `arcs`, `tag`, `boundary_arcs`

### ComposedWindow.arch property

`ComposedWindow` has a `.arch` property that returns `.outer_arch`, matching `WindowPane.arch`. This allows rosette layout code to treat both node types uniformly when computing child arch geometry.

## Key parameters (build_window)

| Parameter | Default | Effect |
|-----------|---------|--------|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Window height (arch base to sill) |
| `excess` | 1.0 | Arch shape: 1.0=equilateral, >1.0=pointed, <1.0=four-centered |
| `n_subwindows` | 2 | Number of leaf panes (must be 2-3-smooth). 0 = single pane with cusps |
| `n_foils` | 3 | Rosette foil count (0 = no rosette) |
| `foil_radius_ratio` | 0.5 | Foil circle radius as fraction of rosette radius (min depends on n, max 1.0) |
| `orientation` | 'standing' | 'standing' or 'lying' |
| `n_cusps` | 3 | Number of cusps per WindowPane leaf (0 = none) |
| `rosette_type` | 'circle' | 'circle' or 'triangle' |
| `group_factor` | auto | 2 or 3 — preferred grouping at each level |
| `sub_rosette_type` | same as root | Rosette type for intermediate levels |
| `sub_n_foils` | same as root | Foil count for intermediate levels |

## Arc sweep rules (critical — easy to get wrong)

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): outward bulge toward polygon vertex. The SVG sweep flag is computed explicitly by checking which direction passes through the vertex (away from rosette center). Each `Arc` carries `arc.sweep` (0 or 1) and `arc_svg()` uses it directly. This is necessary because the CCW span toward the vertex can fall below 180° for `foil_radius_ratio &gt; ~0.632` — the old `long_way=True` heuristic would flip to the wrong sweep.
- **Cusp arcs** (pane cutouts): short way (`long_way=False`).
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Rosette geometry

Multi-foil rosettes use an **inscribed-polygon construction** with tangent-constrained foil circles:

1. A regular N-gon is inscribed in the rosette circle, one vertex per foil.
2. Each foil circle center lies on the line from the rosette center C to a vertex, at distance `R - r_foil` from C (internal tangency to the rosette circle).
3. Adjacent foil circles intersect (or touch at the minimum ratio).
4. Each foil arc is the outer arc between its two neighboring intersection points, with SVG sweep computed toward the vertex.

Foil radius is capped to ensure adjacent circles at least touch:
`min_ratio = sin(π/n) / (1 + sin(π/n))`

Examples: n=3 → 0.464, n=4 → 0.414, n=6 → 0.333. A small epsilon (1e-12) above the exact tangent guarantees robust `circle_intersection()`.

## Circle rosette center via Apollonius (ellipse)

For a rosette circle tangent to the outer arch (internally) and the side pane inner arcs (externally), the center lies on the ellipse with:
- Focus 1: outer arch right arc center (`outer_arch[-1].center`)
- Focus 2: left pane's right arc center (`sub_windows[0].arch[1].center`)
- Constant sum: `r_outer + r_left_pane_right`

Solved via `ellipse_line_intersection()` in geometry.py. For n=2, the right pane's left arc (`sub_windows[-1].arch[0]`) is used instead (mirror symmetry gives the same result).

For equilateral arches (excess=1.0), both foci coincide — the ellipse degenerates to a circle, and the solver handles it correctly.

**Sub-level placement**: `CentralRosetteLayout` computes the ellipse intersection vertical line `ax` from the outer arch midpoint (`(outer_arch[0].start.x + outer_arch[-1].end.x) / 2`), not `x=0`. This is critical for correct sub-level rosette positioning.

## Central pane lowering (3+ odd children at any level)

Applies **recursively** at every tree level where a `ComposedWindow` has 3+ odd children AND a rosette. The middle child's arch is lowered so its tip meets the rosette bottom:
- **Triangle rosette**: tip lands on the bottom boundary arc of the convex triangle
- **Circle rosette**: tip lands on the rosette circle bottom (`ri.center.y + ri.radius`)

The arch stays equilateral (excess=1.0) — base points `p_L` and `p_R` are moved from `y=0` to `y=dy`, and the tip is recomputed from the translated base.

**Two key details**:
1. The tip x-coordinate must be the pane's center x (`(x_left + x_right) / 2`), NOT `0.0` (which is only correct at root level).
2. For `ComposedWindow` children being lowered, the entire internal subtree is translated by dy via `_translate_node()`, including child arches, cusps, and rosette instances. The outer arch is recomputed from scratch at the new base.

**Mullion alignment**: Mullions between siblings start at `node.outer_arch[0].start.y` (the node's arch base), NOT hardcoded `0.0`. This ensures that mullions in lowered sub-groups start at the lowered base.

## Recursive lowering in detail

When a `ComposedWindow` has 3+ odd children and a rosette:

1. The middle child is identified.
2. The rosette bottom is computed (circle radius offset or triangle boundary arc).
3. `dy = target_tip_y - equil_tip_y` gives the translation amount.
4. If the middle child is a `WindowPane`: a new equilateral arch is built at y=dy, cusps regenerated from the new arch.
5. If the middle child is a `ComposedWindow`: `_translate_node()` shifts every arc/point/center in the subtree by dy, then the outer_arch is replaced with a freshly computed one at the lowered base. Rosette instances in the subtree are also translated.

Helper functions in `styles.py`:
- `_translate_point(p, dy)` — translate a Point
- `_translate_arc(a, dy)` — translate an Arc
- `_translate_ri(ri, dy)` — translate a RosetteInstance
- `_translate_node(node, dy)` — recursively translate a whole subtree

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
- **Sweep direction**: Structural arcs use short way, foil arcs use explicit sweep (computed toward vertex). Mixing produces inverted cusps.
- **Rosette ellipse foci**: For n≥3 odd, use left pane's right arc (`sub_windows[0].arch[1]`), not the central pane's left arc. For n=2, use the right pane's left arc (mirror symmetry gives the same result).
- **Picking ellipse intersection**: Pick the higher point (lower y in SVG coords).
- **Convex triangle rosette**: Pane cusps and convex triangle rosettes are independent features; don't confuse their geometry.
- **Sub-level central pane lowering tip x**: Must use `cx = (x_left + x_right) / 2`, NOT `0.0`. The hardcoded `0.0` was the root cause of broken 3-pane sub-groups at non-root levels.
- **Sub-level lowering must translate subtree**: When lowering a `ComposedWindow` child, all internal children, cusps, and rosettes must also be translated by dy. Only replacing the `outer_arch` leaves internal geometry at y=0, creating misplaced cusps and arches.
- **Mullion start y in lowered sub-groups**: Mullions must start at `node.outer_arch[0].start.y`, not `0.0`. Hardcoded `0.0` causes mullions to start above the lowered arch base.
- **Sub-level rosette ellipse line x**: The vertical line for ellipse intersection must be at the sub-group's midpoint x, not `x=0`. Hardcoded `x=0` places tiny sub-level rosettes off-center.
