# Gothic Window Tracery — AGENTS.md

## Project structure

Package-based Python project. No tests yet, no CI. Python 3.7.

```
gothic_tracery/
  __init__.py           # Public re-exports
  cli.py                # CLI entry point (8 configs)
  geometry.py           # Math primitives: Point, Arc, pointed_arch, multi_foil_rosette
  graph.py              # PlanarGraph engine + Curve/Ridge/Cycle dataclasses
  renderers.py          # SVGRenderer (+ DXF/OpenSCAD stubs)
  styles.py             # build_window() + GothicStyle.generate_ridges()
gothic_tracery_old.py   # Removed in Phase 5
.pyproject.toml         # Entry point: gothic-tracery
.wiki/gothic-window-tracery-algorithm.md
Generative_parametric_design_of_Gothic_window_trac.pdf
```

## How to run

```bash
python3 -m gothic_tracery.cli
```

Generates 8 SVG files in the repo root (4 thin + 4 with thickness). No dependencies beyond stdlib.

## Architecture

Three layers:

1. **Geometry** (`geometry.py`) — pure math: `Point`, `Arc`, `circle_intersection`, `pointed_arch`, `offset_pointed_arch`, `ellipse_line_intersection`, `multi_foil_rosette`
2. **Graph engine** (`graph.py`) — `Curve`, `Ridge`, `Cycle` dataclasses; `PlanarGraph` computes glass hole boundaries from window metadata
3. **Rendering** (`renderers.py`) — `SVGRenderer` consumes cycles + metadata; DXF/OpenSCAD stubs

Wired together in `cli.py` as `style → graph → renderer`.

## Coordinate system

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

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
| `border_width` | 0.0 | Uniform border width |

## Arc sweep rules (critical — easy to get wrong)

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): long way (outward bulge). `long_way=True`.
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Rosette geometry

Foil tangent points are on the **foil circle**, not the main circle:
```
tangent_len = sqrt(d² - r_foil²)
phi = atan2(r_foil, tangent_len)
a = center + tangent_len * (cos(theta-phi), sin(theta-phi))
b = center + tangent_len * (cos(theta+phi), sin(theta+phi))
```

## Border plane (thick mode)

Single SVG path with `fill-rule="evenodd"`: outer boundary (outer_arch_outer + walls + sill) minus sub-arch holes minus rosette hole. Fillets emerge naturally as the stone between holes.

## Common mistakes

- **Mismatched mullion positions**: sub-arch vertical segments must use same `sub_width` as `build_window`. The renderer reads `window['sub_width']`.
- **Wrong arc direction**: structural arcs use short way, foil arcs use long way.
- **Radius=0 for equilateral arches**: `Arc.radius()` falls back to `center.dist(end)` — do not remove.
- **Ellipse intersection line too short**: must extend ±1000 units, do not clamp t to [0,1].
