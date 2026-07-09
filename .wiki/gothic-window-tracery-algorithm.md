---
title: "Procedural Generation Algorithm"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/geometry.py"
  - "gothic_tracery/styles.py"
  - "gothic_tracery/rosettes.py"
  - "gothic_tracery/shapes.py"
updated_at: "2026-07-09"
---

# Procedural Generation of Gothic Window Tracery

## Overview

This document summarizes the algorithmic approach from "Generative Parametric Design of Gothic Window Tracery" by Sven Havemann and Dieter W. Fellner (VAST 2004) and relates it to the current Python/SVG implementation.

---

## Core Geometric Primitives

### Basic Elements
- **Circles** and **straight lines** only
- Operations: **intersection**, **offsetting**, **extrusion**
- Based on historical compass-and-ruler construction

### Pointed Arch (Fundamental Building Block)

Construction based on intersection of two circles:
- Two vertical line segments define the arch basis points: `pL` (left), `pR` (right)
- Circle midpoints `mL`, `mR` lie on horizontal line through `pL`, `pR`
- Both circles have same radius `r = dist(pL, mR) = dist(pR, mL)`

**Excess Parameter** (key high-level parameter):
```
excess = r / dist(pL, pR)
```
- `excess = 1.0` → equilateral arch (standard pointed arch)
- `excess > 1.0` → pointed arch (sharper)
- `excess < 1.0` → four-centered arch (flatter)
- `excess = 0.5` → round arch (extreme case)

**Center assignment (critical):** Left arc uses `mR` as center, right arc uses `mL`. Swapping produces a concave arch.

---

## Window Tree Assembly

The current implementation uses a recursive composition tree rather than the paper's flat 8-polygon GML approach:

### build_window()

```
WindowGeometry
  └── root: ComposedWindow
        ├── outer_arch: List[Arc]          (from ArchShape.compute())
        ├── children: List[WindowSpec]
        │     └── WindowPane               (one per sub-window)
        │           ├── arch: List[Arc]    (sub-arch)
        │           ├── cutouts: cusps     (if n_cusps > 0)
        │           └── sill_y
        └── rosette_instances: List[RosetteInstance]
              ├── arcs: foil geometry
              └── boundary_arcs: triangle boundary
```

### Sub-window Distribution

Edge-to-edge distribution (`styles.py`):
```python
sw_width = width / n_subwindows
for i in range(n_subwindows):
    x_left = -hw + i * sw_width
    x_right = x_left + sw_width
```

- `n_subwindows=0`: single `WindowPane` with cusps (from Vermeulen thesis: "no subwindows" subtype)
- `n_subwindows>=1`: lancets distributed edge-to-edge

---

## Rosette Construction

### Circular Rosette (Simple Circle)

Find circle touching outer arch and two inner arches:
- Locus of points equidistant to two circles = **ellipse**
- Foci: obtained via `ArchShape.rosette_foci()` — for `PointedArch`: right arc center (`mL`) and left arc center (`mR` — these face inward)
- Ellipse constant sum: `rR + rLR`
- Rosette midpoint `mC` = intersection of this ellipse with vertical symmetry axis
- Computed via `ellipse_line_intersection()`: intersect unit circle with affinely transformed line (lines extend ±1000 units)

### Multi-Foil Rosettes (Trefoil, Quadrefoil, etc.)

**Round foils**:
```
n = number of foils
α = 2π / n
r = sin(α/2) / (1 + sin(α/2))  [in unit circle]
```

- Tangent from center to foil circle defines arc endpoints
- Arc rotated and copied `n` times
- Foil arcs use **long-way** sweep for outward bulge

**Pointed foils**:
- Displace midpoints `m', m''` along lines from foil center to arc endpoints by `pointedness` ratio
- New arcs defined by endpoints and intersection point of displaced circles
- Two arcs per foil (instead of one for round)

**Lying vs Standing**: rotation offset of `-π/2` (standing) vs `-π/2 + α/2` (lying)

### Convex Triangle Rosette

Between adjacent sub-arches — curved equilateral triangle with trefoil:
- Three boundary arcs: each centered at one vertex, radius = side_length, short way
- Three equal foil circles at corners, solved by **binary search** (60 iterations) for mutual tangency
- Foil arcs use **long-way** sweep for outward scalloped boundary
- Independent from pane cusps (don't confuse the geometry)

### Per-Sub-Window Layout

One rosette per lancet, positioned at `(sub_mid_x, sub_tip_y * 0.5)` with radius `sub_width * 0.35`. Supports per-position config overrides.

---

## Pane Cusps

When `n_subwindows=0`, the single pane can have cusps (circular cutouts under the arch):

**Three-cusp trefoil** (primary implementation):
```python
cusp_r = hw * 0.4  # radius as fraction of half-width
d = r_arch - cusp_r  # distance from arch center to cusp center
```

- Top circle center `Ct`: on centerline at distance `d` from `mR`
- Left/right circle centers `Cl`/`Cr`: intersection of two circles — `circle_intersection(mR, d, Ct, 2*cusp_r)`
- Tangent points computed geometrically (not iteratively)
- Returns 5 arcs: left circle, 3 arcs on top circle, right circle
- All cusp arcs use **short-way** sweep (`long_way=False`)

**One-cusp mode** (`n_cusps=1`): single circle centered on pane centerline.

---

## SVG Rendering

The `SVGRenderer` walks the `ComposedWindow`/`WindowPane` tree:

```
_render_thin()
  └── _draw_node_thin(root, node, win)
        ├── ComposedWindow: draw outer arch, rosette foils, convex triangle boundary,
        │   recurse into children, draw mullions between siblings
        └── WindowPane: draw sub-arch, draw cusp arcs
```

**Arc sweep in SVG** (`arc_svg()`):
- Computes CW angular span from start/end angles
- `long_way=True` → large-arc flag = 1 (if span ≤ π) or 0 (if span > π), sweep-flag = 1
- `long_way=False` → large-arc flag = 0 (if span ≤ π) or 1 (if span > π), sweep-flag = 1

**ViewBox** computed from actual geometry bounding box with margin, no coordinate shifting.

---

## Style System (Paper vs Implementation)

### Paper (GML)
- `gothic-window` generates 8 polygons on stack: main arch, 2 sub-arches, circle, 4 fillets
- `gothic-window-style` wraps with 4 style functions: `style-arch`, `style-circle`, `style-sub-arch`, `style-fillet`
- Dictionary stack for name lookup → recursive styles
- Profiles via `extrudestable` operator (straight line skeleton)

### Implementation (Python)
- No fillet geometry (handled implicitly by evenodd fill in old graph.py pipeline)
- No 3D profiles or extrusion
- Recursive style system replaced by direct tree composition
- Parameters passed as flat dicts, not stack-based

---

## Parameters

### Window Geometry

| Parameter | Type | Default | Description |
|---|---|---|---|
| `width` | float | 4.0 | Window width |
| `height` | float | 6.0 | Arch base to sill |
| `excess` | float | 1.0 | Arch shape (1.0 = equilateral) |
| `n_subwindows` | int | 2 | Lancets (0 = single pane with cusps) |
| `n_cusps` | int | 3 | Cusps per leaf pane (0 = none) |

### Rosette Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `n_foils` | int | 3 | Foils (3, 4, 5, 6...) |
| `foil_type` | str | 'round' | 'round' / 'pointed' |
| `orientation` | str | 'standing' | 'standing' / 'lying' |
| `pointedness` | float | 1.15 | Displacement ratio for pointed foils |
| `rosette_type` | str | 'circle' | 'circle' / 'triangle' |

---

## Generated Examples (8 CLI configs)

| File | Sub-windows | Rosette | Feature |
|---|---|---|---|
| `gothic_window_simple.svg` | 2 | none | Fig 5a style |
| `gothic_window_trefoil.svg` | 2 | 3 round standing | Classic trefoil |
| `gothic_window_quadrefoil.svg` | 2 | 4 round standing | Quadrefoil |
| `gothic_window_lying_quadrefoil.svg` | 2 | 4 round lying | Rotated quadrefoil |
| `gothic_window_triple_lancet.svg` | 3 | none | 3 lancets |
| `gothic_window_quad_lancet.svg` | 4 | none | 4 lancets |
| `gothic_window_pane_trefoil.svg` | 0 | none | Single pane, 3 cusps |
| `gothic_window_convex_triangle.svg` | 2 | triangle | Convex triangle trefoil |

---

## Code Size Reference

- Complete GML code for paper's examples: **~27 KB**
- Python SVG implementation: **~900 lines** across 9 modules
- Most complex window: < 1 second on modern hardware

---

## References

- Havemann, S., Fellner, D.W. (2004). *Generative Parametric Design of Gothic Window Tracery*. VAST 2004.
- Vermeulen, R.V. (2021). *Procedural generation of man-made objects*. Master's thesis, Utrecht University. (Source of the single-pane cusp concept)
