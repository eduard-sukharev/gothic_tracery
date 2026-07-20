---
title: "Debug Visualization"
type: "overview"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/debug.py"
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-20"
---

# Debug Visualization

Defined in `gothic_tracery/debug.py`. A side-channel recorder for construction geometry — points, circles, lines, and arcs generated during the geometric computation — rendered alongside the SVG output when `--debug` is passed to the CLI.

## DebugRecorder

```python
recorder = DebugRecorder(active=True)
recorder.point('tip', tip_point, group='outer_arch')
recorder.circle(center, radius, group='rosette')
recorder.line(p1, p2, group='ellipse')
recorder.arc(start, end, center, group='foil')
```

All methods are no-ops when `active=False` (zero overhead in production). Color is assigned per group from a 15-color palette.

## DebugInfo

Collected at the end of `build_window()` and stored in `WindowGeometry.debug_info`. Returns `None` when `DebugRecorder` is inactive (`to_debug_info()` at `debug.py:98`).

| Field | Type | Description |
|-------|------|-------------|
| `points` | `List[DebugPoint]` | Named points with coordinates |
| `circles` | `List[DebugCircle]` | Construction circles |
| `lines` | `List[DebugLine]` | Construction lines |
| `arcs` | `List[DebugArc]` | Construction arcs |

## Rendering

`SVGRenderer` renders two layers of debug output:

### Construction geometry (`_render_debug`)

When `win.debug_info is not None`, draws all recorded circles, lines, arcs, and points as dashed strokes with labels. Used by both thin and thick modes. Gated on `win.debug_info` being non-None.

### Rosette cutout overlay (`_render_thick_rosette_debug`)

Active only in thick mode. Draws the three concentric cutout paths for each multi-foil rosette:
- **Red** (`#D32F2F`): outer offset path (radius `r_foil + t_ros`)
- **Green** (`#388E3C`): center cutout path (as-generated)
- **Blue** (`#1976D2`): inner offset path (radius `r_foil - t_ros`)

A legend with connecting lines is rendered in the right margin showing which color maps to which path. The viewBox is expanded by 1.8 units on the right to accommodate the legend.

## Activation

Pass `--debug` to the CLI to enable. When active, the viewBox expands to fit the legend and debug paths are drawn as dashed overlays.

## Instrumentation points

Debug recording is currently wired into:

- `PointedArch.compute()` — arch construction arcs and centers
- `multi_foil_rosette()` — foil circle tangent points and centers
- `convex_triangle_rosette()` — triangle vertex circles and foil circles
- `generate_pane_cusps()` — cusp construction circles
- `CentralRosetteLayout.place()` — ellipse foci and rosette circle
- `build_window()` — pane arch circles and intersection points

## Related pages

- [[window-geometry]] — `debug_info` field on WindowGeometry
- [[two-layer-architecture]] — geometry layer overview
