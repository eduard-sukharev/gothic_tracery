---
title: "Rosette Strategy"
type: "feature"
status: "active"
language: "default"
source_paths: ["gothic_tracery/rosettes.py"]
updated_at: "2026-07-07"
---

# Rosette Strategy

Defined in `gothic_tracery/rosettes.py`. Rosette generation is split across two orthogonal strategy axes: how foils are generated (RosetteGenerator) and where rosettes are placed (RosetteLayout).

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

## RosetteLayout

Decides where rosettes are placed within the window:

```python
def place(outer_arch, sub_windows, generator, params) -> List[RosetteInstance]
```

### CentralRosetteLayout

Classic single rosette centered in the spandrel (couronnement) above the sub-windows. Center computed via ellipse-line intersection: foci at outer arch right arc center + rightmost sub-window left arc center.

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

## RosetteInstance

Carries everything a consumer needs:

| Field | Description |
|---|---|
| `center` | Rosette center point |
| `radius` | Rosette circle radius |
| `arcs` | Decorative foil arcs (for stroke rendering) |
| `hole_curves` | Closed boundary `Curve` list (for border-plane evenodd fill) |
| `tag` | Semantic label |

## Backward compatibility

When `build_window()` receives flat `n_foils`/`foil_type` params (no explicit generator/layout), it auto-creates `MultiFoilRosette` + `CentralRosetteLayout`.

## Related pages

- [[window-geometry]] — `rosette_instances` in WindowGeometry
- [[planar-graph]] — consumes `RosetteInstance.hole_curves`
- [[rendering]] — rosette strokes + holes in SVG output
