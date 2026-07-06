# Gothic Window Tracery — AGENTS.md

## Project structure

Single-file Python project. No tests, no CI, no package manager.

```
gothic_tracery.py              # Main generator (~384 lines)
.wiki/gothic-window-tracery-algorithm.md  # Algorithm reference from the paper
Generative_parametric_design_of_Gothic_window_trac.pdf  # Source paper
```

## How to run

```bash
python3 gothic_tracery.py
```

Generates 8 SVG files in the repo root (4 thin + 4 with thickness). No dependencies beyond stdlib.

## Architecture

`gothic_tracery.py` has three layers:

1. **Geometry primitives** (`Point`, `Arc`, `circle_intersection`, `pointed_arch`, `offset_pointed_arch`, `ellipse_line_intersection`, `multi_foil_rosette`) — pure math, no I/O
2. **SVG rendering** (`arc_svg`, `path_svg`, `render`) — converts geometry to SVG XML
3. **Builder** (`build_window`, `main`) — wires geometry to rendering with parameter presets

## Coordinate system

SVG-native: **y increases downward**. Arch base at y=0. Arch tip at y<0 (higher on screen). Vertical mullions and sill at y>0 (lower on screen).

## Key parameters (build_window)

| Parameter | Default | Effect |
|-----------|---------|--------|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Window height (arch base to sill) |
| `excess` | 1.0 | Arch shape: 1.0=equilateral, >1.0=pointed, <1.0=four-centered |
| `sub_offset` | 0.5 | How far sub-arch bases are lowered below main arch base |
| `n_foils` | 3 | Rosette foil count (0 = no rosette) |
| `foil_type` | 'round' | 'round' or 'pointed' |
| `pointedness` | 1.15 | Displacement ratio for pointed foils |
| `orientation` | 'standing' | 'standing' or 'lying' |
| `outer_border` | 0.0 | Border width between outer arch and interior (shrinks outer arch inward) |
| `inner_border` | 0.0 | Border width between interior regions (shrinks sub-arches and rosette inward) |

## Arc sweep rules (critical — easy to get wrong)

- **Structural arcs** (outer arch, sub-arches): always take the **short way** around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): always take the **long way** (outward bulge). Pass `long_way=True` to `arc_svg()`.
- For equilateral arches (excess=1.0), circle centers coincide with base points (mL=pL, mR=pR). Left arc is CCW (sweep=0), right arc is CW (sweep=1).

## Rosette geometry

Foil tangent points are on the **foil circle**, not the main circle. Compute via:
```
tangent_len = sqrt(d² - r_foil²)   # d = distance from rosette center to foil center
phi = atan2(r_foil, tangent_len)
a = center + tangent_len * (cos(theta-phi), sin(theta-phi))
b = center + tangent_len * (cos(theta+phi), sin(theta+phi))
```

## Offset curves (Section 2.4)

When `outer_border > 0` or `inner_border > 0`, all regions are **shrunk inward** to create a contiguous border plane:
- `offset_pointed_arch(pL, pR, excess, offset)` — computes offset arch keeping circle centers constant, changing radius by `-offset`. Positive offset = inward (smaller), negative = outward (larger).
- `arch_hole_path(arch, sill_y)` — closed SVG path for a sub-arch hole (opening in the border plane).
- The border plane is rendered as a **single SVG path** with `fill-rule="evenodd"`: the outer boundary (original outer arch + walls + sill) with holes for the offset sub-arches and offset rosette.
- The rosette circle is also shrunk inward by `inner_border` (rendered as a circular hole).
- Foils get proportional stroke width based on `inner_border`.

When both borders are 0, falls back to original line-based rendering.

## Common mistakes

- **Mismatched mullion positions**: sub-arch vertical segments must use the same `sw` (sub-arch half-width) as `build_window`. The `render` function reads `window['sub_width']` — keep in sync.
- **Wrong arc direction**: structural arcs use short way (sweep computed from `cw_span`), foil arcs use long way (`long_way=True`). Mixing these produces inverted cusps or broken arches.
- **Radius=0 for equilateral arches**: when mL=pL, `center.dist(start)` is 0. The `Arc.radius()` method falls back to `center.dist(end)` — do not remove this fallback.
- **Ellipse intersection line segment too short**: the vertical line for rosette center search must extend well beyond the ellipse (±1000 units). Do not clamp t to [0,1].

## Reference

Algorithm details in `.wiki/gothic-window-tracery-algorithm.md` and the PDF paper.
