---
title: "Gothic Window Tracery — Wiki"
type: "index"
status: "active"
language: "default"
last_commit: "b054ec397e3d39d00c1da66dde98a4abbcf6c00d"
updated_at: "2026-07-07"
---

# Gothic Window Tracery

## What is this?

A Python SVG generator that produces Gothic window tracery — the stone arch-and-rosette patterns found in medieval cathedrals. Based on the 2004 paper by Havemann & Fellner, refactored into a modular three-layer architecture (geometry → graph → renderer) with swappable arch shapes (pointed, ogee), variable sub-window counts, and a strategy-based rosette system.

## Get started

```bash
python3 -m gothic_tracery.cli
```

Generates 13 SVG files in the repo root. No dependencies beyond stdlib.

**First files to read:**
- `gothic_tracery/cli.py` — entry point wiring style → graph → renderer for all configs
- `gothic_tracery/styles.py` — `build_window()` and `GothicStyle.generate_ridges()`, the assembly layer
- `gothic_tracery/types.py` — `WindowGeometry`, `SubWindowSpec` data model
- `AGENTS.md` — parameter reference, arc sweep rules, common mistakes

**Safe first change:** Tweak `width`, `height`, or `excess` in one of the config dicts inside `cli.py`.

**Dangerous change:** Swapping the center assignment in `PointedArch` — left arc must use `mR` as center, right arc uses `mL`. See `pointed-arch-center-swap` bug-fix.

## Why does it exist?

To explore the generative parametric design of Gothic window tracery (Havemann & Fellner 2004), implemented as a minimal Python/SVG proof-of-concept. Refactored from a 360-line monolith into a modular framework to support shape variation (ogee arches), variable geometry (n sub-windows), and future backends (OpenSCAD, DXF).

## What happens when I run it?

1. `GothicStyle.generate_ridges()` calls `build_window()` to compute geometry: outer arch, n sub-windows, rosette instances
2. `PlanarGraph.solve()` produces glass hole boundary cycles from the geometry (skipped in thin mode)
3. `SVGRenderer.render()` writes an SVG — thin mode (stroke-only) or thick mode (evenodd border plane with stone fillets)
4. 13 SVG files written to the repo root

## Where is data saved?

SVG files are written to the repo root directory. No other files are created or modified.

## Important moving parts

- **`gothic_tracery/` package** — 10 modules organized in three layers:
  - **Geometry** (`geometry.py`, `shapes.py`, `rosettes.py`, `types.py`): pure math and strategy objects
  - **Graph** (`graph.py`): `PlanarGraph` engine producing glass-hole cycles from ridges
  - **Renderers** (`renderers.py`): `SVGRenderer` (thin stroke + thick evenodd), DXF/OpenSCAD stubs
  - **Assembly** (`styles.py`, `cli.py`): wires geometry → graph → renderer

Detailed breakdown at `concepts/three-layer-architecture.md`.

## What should I avoid breaking?

- **Center assignment**: In `PointedArch`, left arc center = `mR`, right arc center = `mL`. Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral, excess=1.0), falls back to `center.dist(end)`. Removing breaks equilateral arches.
- **Ellipse intersection line length**: Vertical line must extend ±1000 units beyond ellipse center. Clamping produces no intersection.
- **Sweep direction**: Structural arcs use short way (dynamic sweep). Foil arcs use long way (`long_way=True`). Mixing produces inverted cusps.
- **Rosette ellipse foci**: Must use the arcs that face the center — outer arch right arc and rightmost sub-arch left arc.
- **Mullion positions**: Sub-window vertical segments must use same `sub_width` as `build_window`. Renderer reads `window['sub_width']`.

## Where do I look first?

- [[three-layer-architecture]] — overview of the system architecture
- [[window-geometry]] — WindowGeometry, SubWindowSpec data model
- [[planar-graph]] — PlanarGraph, Ridge, Curve, Cycle
- [[arch-shapes]] — PointedArch, OgeeArch strategy
- [[rosette-strategy]] — MultiFoilRosette, rosette layout strategies
- [[rendering]] — thin vs thick rendering, evenodd border plane
- [[gothic-window-tracery-algorithm]] — the paper's algorithm in detail
- [[coordinate-system]] — coordinate conventions and arc sweep rules
- [[pointed-arch-center-swap]] — notable bug fix: swapped centers
- [[rosette-center-wrong-arc]] — notable bug fix: wrong ellipse focus
- [[sub-window-edge-distribution]] — edge-to-edge distribution
- [[svg-viewbox-cropping]] — viewBox computation fix
- [[vermeulen-thesis-2021]] — alternative module-based PCG approach
