---
title: "Rosette Strategy"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/rosettes.py"
  - "gothic_tracery/geometry.py"
updated_at: "2026-07-19"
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
- `foil_radius_ratio`: foil circle radius as fraction of rosette radius (default 0.5, min depends on n, max 1.0)
- `orientation`: `'standing'` or `'lying'`

Foil construction uses an inscribed-polygon approach (`geometry.py:455`):

1. A regular N-gon is inscribed in the rosette circle, one vertex per foil
2. Each foil circle is centered along the line from the rosette center C to a vertex, at distance `R - r_foil` from C — this makes it internally tangent to the rosette circle
3. Adjacent foil circles intersect at two points (or touch at one at the minimum ratio)
4. Each foil arc uses the outer arc between its two neighboring intersection points, with the SVG sweep flag computed explicitly toward the vertex (away from C)

The foil radius is clamped to ensure adjacent circles at least touch: `foil_radius_ratio ≥ sin(π/n) / (1 + sin(π/n))`. For n=3 this caps at ~0.464, for n=4 at ~0.414, for n=6 at ~0.333. A small epsilon (1e-12) above the exact tangent point guarantees robust circle intersection.

At the default ratio of 0.5 (n=3), each foil circle passes through the rosette center C — adjacent circles intersect at C and one other point, matching the classic trefoil geometry.

The SVG sweep flag is computed per-foil by checking whether the vertex direction lies in the CCW angular range from the arc start to end (`geometry.py:475`). This avoids the `long_way=True` heuristic that fails when the CCW angular span crosses 180° (which happens for `foil_radius_ratio &gt; ~0.632`).

### Trefoil cutout path

The rosette generates a closed trefoil-shaped cutout path for evenodd-fill rendering whenever the foil circles are large enough to intersect the rosette center circle (guard: `d_center > 1e-12`, effectively always true for `foil_radius_ratio &lt; 1.0`). The path uses two strategies depending on whether foil arcs self-cross:

**Self-crossing detection:** For each foil, checks whether `ci_a` falls inside the `P_prev → P_next` CW arc on that foil's circle. If true for any foil, the 6-arc path's foil arcs would overlap — switches to the 3-arc path. This occurs at `foil_radius_ratio &gt; ~0.5`.

**6-arc path (no self-crossing):** Alternates foil outer arcs (`ci_a → ci_b` on each foil circle, long way, sweep=1) with center-circle short arcs (`ci_b → next ci_a` on the inner circle). Visits foils in sequential `[0, 1, 2, …]` order.

**3-arc path (self-crossing detected):** Each arc goes from `P_prev` to `P_next` on foil i's circle, the outer CCW arc passing through the vertex (sweep=1). `P_prev = P[(i-1)%n]`, `P_next = P[i]` are intersections of adjacent foil circles. `long_way` is determined dynamically from CCW span.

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

`sub_windows` can contain both `WindowPane` and `ComposedWindow` instances. Both types have an `.arch` property (`.arch` for WindowPane, `.arch`→`.outer_arch` for ComposedWindow), so layout code treats them uniformly.

### CentralRosetteLayout

Classic single rosette centered in the spandrel (couronnement) above the sub-windows. Center computed via ellipse-line intersection (Apollonius circle problem):

- Focus 1: outer arch right arc center (`outer_arch[-1].center`)
- Focus 2: left pane's right arc center (`sub_windows[0].arch[1].center`) for n≥3 odd; right pane's left arc center (`sub_windows[-1].arch[0].center`) for n=2
- Constant sum: `ro.radius() + ls.radius()`
- Vertical line x: midpoint of the outer arch (`(outer_arch[0].start.x + outer_arch[-1].end.x) / 2`)
- Solved via `ellipse_line_intersection()` in geometry.py

The ellipse equation `dist(O, C_outer) + dist(O, C_left) = R_outer + r_left` follows from the two tangency constraints (rosette internally tangent to outer arch, externally tangent to side pane inner arc). For equilateral arches (excess=1.0) the foci coincide — the ellipse degenerates to a circle, and the solver handles it correctly.

**Sub-level placement**: The vertical line x for ellipse intersection is computed from the outer arch midpoint, not hardcoded `x=0`. This ensures correct positioning at any tree level.

Falls back to `center = (ax, -width * 0.3)` if ellipse intersection fails.

### PerSubWindowLayout

One rosette per sub-window. Each rosette is centered at `(sub_mid_x, sub_tip_y * 0.5)` with radius `sub_width * 0.35`. Supports per-position configuration:

```python
rosette_configs = {
    'default': {'n_foils': 3, ...},  # fallback
    'center': {'n_foils': 5, ...},   # wider center window
    'side': {'n_foils': 3, ...},     # narrower side windows
}
```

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
| `cutout_radius` | Trefoil cutout circle radius (0 = none) |
| `cutout_path` | Trefoil cutout path arcs (closed path for evenodd fill) |

## Per-level rosette configuration

In the recursive tree architecture, each level has its own rosette config:

```python
root_ros_cfg = {'type': 'circle', 'n_foils': 3, ...}
sub_ros_cfg = {'type': 'triangle', 'n_foils': 3, ...}  # sub-levels
```

Controlled via CLI args `--sub-rosette-type` and `--sub-n-foils`. Default: sub-levels use the same config as root.

## Related pages

- [[window-geometry]] — `rosette_instances` in WindowGeometry
- [[rendering]] — rosette strokes + convex triangle boundaries in SVG output
- [[arch-shapes]] — rosette centre via `rosette_foci()`
