---
title: "Gothic Window Tracery — Wiki"
type: "index"
status: "active"
language: "default"
last_commit: "0f919d5e361419303d2e3dc93bd7574ea2b8919c"
updated_at: "2026-07-07"
---

# Gothic Window Tracery

## What is this?

A Python SVG generator that produces Gothic window tracery — the stone arch-and-rosette patterns found in medieval cathedrals. Based on the 2004 paper by Havemann & Fellner.

## Get started

```bash
python3 gothic_tracery.py
```

Generates 8 SVG files in the repo root (4 thin + 4 thick with border plane). No dependencies beyond stdlib.

**First files to read:**
- `gothic_tracery.py` — the entire implementation (~550 lines)
- `AGENTS.md` — parameter reference, arc sweep rules, common mistakes
- `.wiki/gothic-window-tracery-algorithm.md` — algorithm reference from the paper

**Safe first change:** Tweak `width`, `height`, `excess`, or `border_width` in `build_window()` inside `main()`.

**Dangerous change:** Changing the center assignment in `pointed_arch()` — the left arc must use `mR` as its center and the right arc must use `mL`. Swapping them produces a concave arch.

## Why does it exist?

To explore the generative parametric design of Gothic window tracery as formalized by Havemann & Fellner (2004), implemented as a minimal Python/SVG proof-of-concept.

## What happens when I run it?

1. `build_window()` computes the geometry: outer pointed arch, two sub-arches, optional rosette with multi-foil cusps
2. Two render modes:
   - **Thin mode** (`border_width=0`): strokes for arches, mullions, sill, rosette circle, and foil arcs
   - **Thick mode** (`border_width>0`): a single evenodd SVG path — outer border boundary minus sub-arch and rosette holes — producing a contiguous stone plane
3. An SVG file is written to disk

## Where is data saved?

SVG files are written to the repo root directory (8 files: `gothic_window_simple.svg`, `gothic_window_trefoil.svg`, `gothic_window_quadrefoil.svg`, `gothic_window_lying_quadrefoil.svg`, and their `_thick_` counterparts). No other files are created or modified.

## Important moving parts

- **`pointed_arch()`** — constructs a pointed arch from two base points and an excess parameter. Returns `(left_arc, right_arc)` where the left arc is centered at `mR` and the right arc at `mL`.
- **`offset_pointed_arch()`** — computes an offset (inset/outset) of a pointed arch, keeping circle centers constant and only changing radius by `-offset`. Used for border plane generation.
- **`arch_hole_path()`** — builds a closed SVG path for a sub-arch opening in the border plane (arches + walls + sill closed loop).
- **`ellipse_line_intersection()`** — finds the rosette center by intersecting an ellipse (foci at the outer arch right arc center and the right sub-arch left arc center — the arcs that face inward) with the vertical symmetry axis.
- **`multi_foil_rosette()`** — generates round or pointed foils arranged around a center circle.
- **`arc_svg()`** — converts an `Arc` to an SVG path command, with dynamic sweep-flag selection and a `long_way` option for foil cusps.
- **`render()`** — handles both thin and thick rendering. Thin mode: stroke paths. Thick mode: evenodd border plane with holes for sub-arches and rosette.

## What should I avoid breaking?

- **Center assignment in `pointed_arch()`**: The left arc's start point `pL` lies on the circle centered at `mR` (not `mL`). The right arc's end point `pR` lies on the circle centered at `mL` (not `mR`). Swapping produces a concave arch.
- **`Arc.radius()` fallback**: When `center == start` (equilateral arch, excess=1.0), the method falls back to `center.dist(end)`. Removing this breaks equilateral arches.
- **Ellipse intersection line length**: The vertical search line must extend ±1000 units beyond the ellipse center. Clamping produces no intersection.
- **Sweep direction**: Structural arcs use the short way (dynamic sweep). Foil arcs use the long way (`long_way=True`). Mixing them produces inverted cusps.
- **Rosette ellipse foci**: The ellipse for the rosette center must use the arcs that face the center — outer arch right arc (center `mL`) and right sub-arch left arc (center `mR`). Using the wrong sub-arch arc produces a rosette that doesn't touch the sub-arches.
- **Offset direction**: `offset_pointed_arch()` keeps circle centers constant, changing radius by `-offset`. Positive offset = inward (smaller). Used for sub-arch holes. The main arch is *outset* outward (negative offset) for the border plane outer boundary.

## Where do I look first?

- `gothic_tracery.py` — read the whole file, it's ~550 lines
- `AGENTS.md` — parameter reference and common mistakes
- `.wiki/gothic-window-tracery-algorithm.md` — the paper's algorithm in detail
- `.wiki/bug-fixes/pointed-arch-center-swap.md` — the most notable bug fix
- `.wiki/bug-fixes/rosette-center-wrong-arc.md` — rosette used wrong sub-arch arc for ellipse foci
- `.wiki/bug-fixes/sub-window-width.md` — mullion position mismatch
- `.wiki/bug-fixes/svg-viewbox-cropping.md` — viewBox bounds calculation fix
- `.wiki/vermeulen-thesis-2021.md` — Vermeulen (2021) thesis: module-based PCG approach, 16 shape types, layered frame algorithm, sketch system
