---
title: "Rosette Strategy"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/rosettes.py"
  - "gothic_tracery/geometry.py"
updated_at: "2026-07-09"
---

# Rosette Strategy

Defined in `gothic_tracery/rosettes.py`. Rosette generation is split across two orthogonal strategy axes: how foils are generated (`RosetteGenerator`) and where rosettes are placed (`RosetteLayout`).

## RosetteGenerator

Produces the foil geometry for a single rosette:

```python
def generate(center, radius, tag, **params) -> RosetteInstance
```

### MultiFoilRosette

The primary implementation. Calls `multi_foil_rosette()` from `geometry.py`. Parameters:
- `n_foils`: number of foils (3=trefoil, 4=quadrefoil, etc.)
- `foil_type`: `'round'` or `'pointed'`
- `pointedness`: displacement ratio for pointed foils (default 1.15)
- `orientation`: `'standing'` or `'lying'`

Foil geometry: tangent points computed on the foil circle via `sqrt(d² - r_foil²)`. Foil arcs use long-way sweep for outward bulge.

### ConvexTriangleRosette

Curved triangle rosette between adjacent sub-arches. Uses `convex_triangle_rosette()` in `geometry.py`:

- Three boundary arcs form a curved triangle (each centered at a vertex, radius = side_length, short way)
- Three equal foil circles inscribed at each corner — binary search for tangency
- Foil arcs use long-way sweep for outward scalloped boundary
- Returns both `boundary_arcs` and foil `arcs` in the `RosetteInstance`

## RosetteLayout

Decides where rosettes are placed within the window:

```python
def place(outer_arch, sub_windows, generator, params) -> List[RosetteInstance]
```

### CentralRosetteLayout

Classic single rosette centered in the spandrel (couronnement) above the sub-windows. Center computed via ellipse-line intersection (Apollonius circle problem):

- Focus 1: outer arch right arc center (`outer_arch[-1].center`)
- Focus 2: left pane's right arc center (`sub_windows[0].arch[1].center`) for n≥3 odd; right pane's left arc center (`sub_windows[-1].arch[0].center`) for n=2
- Constant sum: `ro.radius() + ls.radius()`
- Solved via `ellipse_line_intersection()` in geometry.py

The ellipse equation `dist(O, C_outer) + dist(O, C_left) = R_outer + r_left` follows from the two tangency constraints (rosette internally tangent to outer arch, externally tangent to side pane inner arc). For equilateral arches (excess=1.0) the foci coincide — the ellipse degenerates to a circle, and the solver handles it correctly.

Falls back to `center = (0, -width * 0.3)` if ellipse intersection fails.

For n≥3 odd sub-windows, the central pane's equilateral arch is translated downward so its tip lands on the rosette circle bottom (`ri.center.y + ri.radius`). This is done in `styles.py:263-292` for both circle and triangle rosettes.

### PerSubWindowLayout

One rosette per sub-window. Each rosette is centered at `(sub_mid_x, sub_tip_y * 0.5)` with radius `sub_width * 0.35`. Supports per-position configuration:

```python
rosette_configs = {
    'default': {'n_foils': 3, ...},  # fallback
    'center': {'n_foils': 5, ...},   # wider center window
    'side': {'n_foils': 3, ...},     # narrower side windows
}
```

This produces hierarchical layouts like a larger center hexafoil with smaller side trefoils.

### ConvexTriangleLayout

Places convex triangle rosettes between adjacent sub-arch pairs:
- For exactly 2 sub-windows: one triangle in the center
- For >2 sub-windows: one triangle between each adjacent pair
- Each triangle uses the same apex (`mt = outer_arch tip`) and the two adjacent sub-window tips as base vertices

## RosetteInstance

Carries everything a consumer needs:

| Field | Description |
|---|---|
| `center` | Rosette center point |
| `radius` | Rosette circle radius |
| `arcs` | Decorative foil arcs (for stroke rendering) |
| `boundary_arcs` | Convex triangle boundary arcs (3 arcs, empty for multi-foil) |
| `tag` | Semantic label (`'center'`, `'side'`, `'pair_0_1'`) |

## Backward compatibility

When `build_window()` receives flat `n_foils`/`foil_type` params (no explicit generator/layout), it auto-creates `MultiFoilRosette` + `CentralRosetteLayout`. When `rosette_type='triangle'` and `n_subwindows >= 2`, it auto-creates `ConvexTriangleRosette` + `ConvexTriangleLayout`.

## Related pages

- [[window-geometry]] — `rosette_instances` in WindowGeometry
- [[rendering]] — rosette strokes + convex triangle boundaries in SVG output
- [[arch-shapes]] — rosette centre via `rosette_foci()`
