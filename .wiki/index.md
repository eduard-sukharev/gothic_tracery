---
title: "Gothic Window Tracery — Wiki"
type: "index"
status: "active"
language: "default"
last_commit: "5257b782d528c4bc4a3752c9ccbc24fbead4e843"
updated_at: "2026-07-06"
---

# Gothic Window Tracery

## What is this?

A Python SVG generator that produces Gothic window tracery — the stone arch-and-rosette patterns found in medieval cathedrals. Based on the 2004 paper by Havemann & Fellner.

## Get started

```bash
python3 gothic_tracery.py
```

Generates 4 SVG files in the repo root (`gothic_window_simple.svg`, `gothic_window_trefoil.svg`, `gothic_window_quadrefoil.svg`, `gothic_window_lying_quadrefoil.svg`). No dependencies beyond stdlib.

**First files to read:**
- `gothic_tracery.py` — the entire implementation (~360 lines)
- `AGENTS.md` — parameter reference, arc sweep rules, common mistakes
- `.wiki/gothic-window-tracery-algorithm.md` — algorithm reference from the paper

**Safe first change:** Tweak `width`, `height`, or `excess` in the `build_window()` call inside `main()`.

**Dangerous change:** Changing the center assignment in `pointed_arch()` — the left arc must use `mR` as its center and the right arc must use `mL`. Swapping them produces a concave arch.

## Why does it exist?

To explore the generative parametric design of Gothic window tracery as formalized by Havemann & Fellner (2004), implemented as a minimal Python/SVG proof-of-concept.

## What happens when I run it?

1. `build_window()` computes the geometry: outer pointed arch, two sub-arches, optional rosette with multi-foil cusps
2. `render()` converts the geometry to SVG XML with a computed viewBox
3. An SVG file is written to disk

## Where is data saved?

SVG files are written to the repo root directory. No other files are created or modified.

## Important moving parts

- **`pointed_arch()`** — constructs a pointed arch from two base points and an excess parameter. Returns `(left_arc, right_arc)` where the left arc is centered at `mR` and the right arc at `mL`.
- **`ellipse_line_intersection()`** — finds the rosette center by intersecting an ellipse (foci at the outer arch right arc center and the right sub-arch left arc center — the arcs that face inward) with the vertical symmetry axis.
- **`multi_foil_rosette()`** — generates round or pointed foils arranged around a center circle.
- **`arc_svg()`** — converts an `Arc` to an SVG path command, with dynamic sweep-flag selection and a `long_way` option for foil cusps.
- **`render()`** — computes the bounding box from the arch tip to the sill, sets the viewBox accordingly, and writes the SVG.

## What should I avoid breaking?

- **Center assignment in `pointed_arch()`**: The left arc's start point `pL` lies on the circle centered at `mR` (not `mL`). The right arc's end point `pR` lies on the circle centered at `mL` (not `mR`). Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral arch, excess=1.0), the method falls back to `center.dist(end)`. Removing this breaks equilateral arches.
- **Ellipse intersection line length**: The vertical search line must extend ±1000 units beyond the ellipse center. Clamping produces no intersection.
- **Sweep direction**: Structural arcs use the short way (dynamic sweep). Foil arcs use the long way (`long_way=True`). Mixing them produces inverted cusps.
- **Rosette ellipse foci**: The ellipse for the rosette center must use the arcs that face the center — outer arch right arc (center `mL`) and right sub-arch left arc (center `mR`). Using the wrong sub-arch arc produces a rosette that doesn't touch the sub-arches.

## Where do I look first?

- `gothic_tracery.py` — read the whole file, it's only ~360 lines
- `AGENTS.md` — parameter reference and common mistakes
- `.wiki/gothic-window-tracery-algorithm.md` — the paper's algorithm in detail
- `.wiki/bug-fixes/pointed-arch-center-swap.md` — the most notable bug fix
- `.wiki/bug-fixes/rosette-center-wrong-arc.md` — rosette used wrong sub-arch arc for ellipse foci
- `.wiki/vermeulen-thesis-2021.md` — Vermeulen (2021) thesis: module-based PCG approach, 16 shape types, layered frame algorithm, sketch system
