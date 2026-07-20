---
title: "Gothic Window Tracery — Wiki"
type: "index"
status: "active"
language: "default"
last_commit: "5b2c499da3146f6efa338409b0b6f9a90ea182b2"
updated_at: "2026-07-20"
---

# Gothic Window Tracery

## What is this?

A Python SVG generator that produces Gothic window tracery — the stone arch-and-rosette patterns found in medieval cathedrals. Based on the 2004 paper by Havemann & Fellner, implemented as a three-layer architecture (geometry → tree assembly → SVG renderer) with recursive `ComposedWindow`/`WindowPane` composition, 2-3-smooth tree grouping, swappable arch shapes, strategy-based rosette system, and pane cusps.

## Get started

```bash
python3 -m gothic_tracery.cli
```

Generates 1 random SVG file in the repo root (use `--count N` for more). No dependencies beyond stdlib.

**First files to read:**
- `gothic_tracery/cli.py` — entry point wiring params → style → renderer
- `gothic_tracery/styles.py` — `build_window()`, recursive tree assembly with `_build_composed_window()`
- `gothic_tracery/types.py` — `WindowGeometry`, `ComposedWindow`, `WindowPane`, `RosetteInstance`
- `AGENTS.md` — parameter reference, arc sweep rules, common mistakes

**Safe first change:** Tweak `width`, `height`, or `excess` in the CLI call.

**Dangerous change:** Hardcoding `0.0` for sub-level central pane tip x — must use the pane's center `cx`. See `lowered-pane-tip-x` bug-fix.

## Why does it exist?

To explore the generative parametric design of Gothic window tracery (Havemann & Fellner 2004), implemented as a minimal Python/SVG proof-of-concept. Refactored from a 360-line monolith into a modular framework using recursive tree composition with 2-3-smooth grouping, multi-foil and convex triangle rosettes at every tree level, and future backends (OpenSCAD, DXF).

## What happens when I run it?

1. `resolve_window_params()` normalizes/randomizes parameters (n_subwindows must be 2-3-smooth)
2. `build_window()` recursively assembles the tree: panels are grouped by factor 2 or 3 at each level, each `ComposedWindow` gets its own outer arch and rosette
3. Central pane lowering applies recursively at any level with 3+ odd children and a rosette
4. `SVGRenderer.render()` walks the tree and emits SVG paths for outer arches, sub-arches, rosettes (at every level), cusps, and mullions
5. Output written to the repo root

## Where is data saved?

SVG files are written to the repo root directory. No other files are created or modified.

## Important moving parts

- **`gothic_tracery/` package** — 9 modules organized in three layers:
  - **Geometry** (`geometry.py`, `shapes.py`, `rosettes.py`, `types.py`, `debug.py`): pure math and strategy objects. Produces a recursive `ComposedWindow`/`WindowPane` tree.
  - **Tree assembly** (`styles.py`): `build_window()` with recursive `_build_composed_window()`, 2-3-smooth validation, central pane lowering, subtree translation.
  - **Renderers** (`renderers.py`): `SVGRenderer` walks the tree, SVG output. DXF/OpenSCAD stubs.
  - **Entry point** (`cli.py`): accepts `--group-factor`, `--sub-rosette-type`, `--sub-n-foils`, `--foil-radius-ratio`, `--debug`.
  - **Tests** (`tests/test_smoke.py`): smoke tests run via pytest in CI.

Detailed breakdown at [[two-layer-architecture]].

## What should I avoid breaking?

- **Center assignment**: In `PointedArch`, left arc center = `mR`, right arc center = `mL`. Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral, excess=1.0), falls back to `center.dist(end)`. Removing breaks equilateral arches.
- **Ellipse intersection line length**: Vertical line must extend ±1000 units beyond ellipse center. Clamping produces no intersection.
- **Sweep direction**: Structural arcs use short way (dynamic sweep). Foil arcs use explicit sweep toward the vertex (not `long_way` heuristic — the CCW span can drop below 180° for large foil radii). Cusp arcs use short way (`long_way=False`).
- **Rosette ellipse foci**: Must use the arcs that face the rosette from the side panes — outer arch right arc and left pane's right arc for n≥3 odd; right pane's left arc for n=2.
- **Sub-level rosette placement**: Must use the sub-group's midpoint x for ellipse intersection, not `x=0`. See `sub-level-rosette-ax` bug-fix.
- **Central pane lowering tip x**: Must use `cx = (x_left + x_right) / 2`, not `0.0`. See `lowered-pane-tip-x` bug-fix.
- **Subtree translation on lowered ComposedWindow**: All internal children, cusps, and rosettes must be translated by dy. See `lowered-subtree-translation` bug-fix.
- **Mullion start y in lowered sub-groups**: Must start at `node.outer_arch[0].start.y`, not `0.0`.
- **Cutout path sweep direction**: 3-arc cutout uses `sweep=1` (CCW, outward through vertex), not `sweep=0` (CW, inward through ci_a). The `long_way` flag is based on CCW span, not CW span.
- **_offset_cutout_path inner offset for short-path cutouts**: For 4+ foils at min ratio, the short-path cutout (4 arcs, no connecting arcs) has no intersecting adjacent circles when offset inward. The centroid-projection approach changes arc radii — `_offset_cutout_path` must insert connecting arcs centered at the rosette center to maintain correct foil arc radii. See `non-intersecting-offset-circles` bug-fix.
- **graph.py**: Was deleted. The old PlanarGraph engine is gone — renderer walks the tree directly. See git history.

## Where do I look first?

- [[two-layer-architecture]] — overview of the system architecture
- [[window-geometry]] — WindowGeometry, ComposedWindow, WindowPane data model
- [[arch-shapes]] — PointedArch strategy
- [[rosette-strategy]] — MultiFoilRosette, ConvexTriangleRosette, layout strategies
- [[rendering]] — tree-walking SVG renderer
- [[gothic-window-tracery-algorithm]] — the paper's algorithm in detail
- [[coordinate-system]] — coordinate conventions and arc sweep rules
- [[pointed-arch-center-swap]] — notable bug fix: swapped centers
- [[rosette-center-wrong-arc]] — notable bug fix: wrong ellipse focus
- [[circle-rosette-foci-fix]] — notable bug fix: used central pane instead of side pane arcs
- [[sub-level-rosette-ax]] — bug fix: sub-level rosette ellipse x must use group midpoint
- [[lowered-pane-tip-x]] — bug fix: central pane lowering tip x must use pane center
- [[lowered-subtree-translation]] — bug fix: lowered ComposedWindow must translate entire subtree
- [[sub-window-edge-distribution]] — edge-to-edge distribution
- [[svg-viewbox-cropping]] — viewBox computation fix
  - [[debug-visualization]] — construction geometry debug recorder and rosette cutout overlay
  - [[non-intersecting-offset-circles]] — bug fix: connecting arcs for non-intersecting offset foil circles
- [[testing]] — smoke test suite
- [[vermeulen-thesis-2021]] — alternative module-based PCG approach
- [[havemann-fellner-2004]] — full paper text
