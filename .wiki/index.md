---
title: "Gothic Window Tracery — Wiki"
type: "index"
status: "active"
language: "default"
last_commit: "fb3965189498117ae80d881217834bfa8cc0c649"
updated_at: "2026-07-10"
---

# Gothic Window Tracery

## What is this?

A Python SVG generator that produces Gothic window tracery — the stone arch-and-rosette patterns found in medieval cathedrals. Based on the 2004 paper by Havemann & Fellner, implemented as a two-layer architecture (geometry tree → SVG renderer) with `ComposedWindow`/`WindowPane` recursive composition, swappable arch shapes (pointed), strategy-based rosette system (multi-foil, convex triangle), and pane cusps.

## Get started

```bash
python3 -m gothic_tracery.cli
```

Generates 8 SVG files in the repo root. No dependencies beyond stdlib.

**First files to read:**
- `gothic_tracery/cli.py` — entry point wiring style → renderer for 8 configs
- `gothic_tracery/styles.py` — `build_window()`, the recursive tree assembly layer
- `gothic_tracery/types.py` — `WindowGeometry`, `ComposedWindow`, `WindowPane` data model
- `AGENTS.md` — parameter reference, arc sweep rules, common mistakes

**Safe first change:** Tweak `width`, `height`, or `excess` in one of the config dicts inside `cli.py`.

**Dangerous change:** Swapping the center assignment in `PointedArch` — left arc must use `mR` as center, right arc uses `mL`. See `pointed-arch-center-swap` bug-fix.

## Why does it exist?

To explore the generative parametric design of Gothic window tracery (Havemann & Fellner 2004), implemented as a minimal Python/SVG proof-of-concept. Refactored from a 360-line monolith into a modular framework using recursive tree composition, supporting variable geometry (n sub-windows, single-pane cusp mode), multi-foil and convex triangle rosettes, and future backends (OpenSCAD, DXF).

## What happens when I run it?

1. `build_window()` in `styles.py` computes geometry recursively: outer arch, n sub-windows (or single pane with cusps), rosette instances → `WindowGeometry` with `ComposedWindow` root
2. `SVGRenderer.render()` walks the `ComposedWindow`/`WindowPane` tree and emits SVG paths — outer arch, sub-arches, mullions, cusps, rosette foils, sill
3. 8 SVG files written to the repo root

## Where is data saved?

SVG files are written to the repo root directory. No other files are created or modified.

## Important moving parts

- **`gothic_tracery/` package** — 9 modules organized in two layers:
  - **Geometry** (`geometry.py`, `shapes.py`, `rosettes.py`, `types.py`): pure math and strategy objects. Produces a recursive `ComposedWindow`/`WindowPane` tree.
  - **Renderers** (`renderers.py`): `SVGRenderer` walks the tree, SVG output. DXF/OpenSCAD stubs.
  - **Assembly** (`styles.py`, `cli.py`): wires geometry → renderer

Detailed breakdown at `concepts/two-layer-architecture.md`.

## What should I avoid breaking?

- **Center assignment**: In `PointedArch`, left arc center = `mR`, right arc center = `mL`. Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral, excess=1.0), falls back to `center.dist(end)`. Removing breaks equilateral arches.
- **Ellipse intersection line length**: Vertical line must extend ±1000 units beyond ellipse center. Clamping produces no intersection.
- **Sweep direction**: Structural arcs use short way (dynamic sweep). Foil arcs use long way (`long_way=True`). Cusp arcs use short way (`long_way=False`). Mixing produces inverted geometry.
- **Rosette ellipse foci**: Must use the arcs that face the rosette from the side panes — outer arch right arc and left pane's right arc (`sub_windows[0].arch[1]`) for n≥3 odd; right pane's left arc for n=2.
- **Central pane lowering**: For n≥3 odd, the central pane's equilateral arch is translated downward (not reshaped) so its tip meets the rosette circle bottom. Both circle and triangle rosettes use the same equilateral translation.
- **Convex vs cusp rosettes**: `ConvexTriangleRosette` solves foil radius via binary search; `generate_pane_cusps` uses exact geometry. Don't conflate them.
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
- [[sub-window-edge-distribution]] — edge-to-edge distribution
- [[svg-viewbox-cropping]] — viewBox computation fix
- [[vermeulen-thesis-2021]] — alternative module-based PCG approach
- [[havemann-fellner-2004]] — full paper text
