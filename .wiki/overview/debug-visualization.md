---
title: "Debug Visualization"
type: "overview"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/debug.py"
updated_at: "2026-07-10"
---

# Debug Visualization

Defined in `gothic_tracery/debug.py`. A side-channel recorder for construction geometry — points, circles, lines, and arcs generated during the geometric computation — that can be rendered alongside the SVG output for visual debugging.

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

Collected at the end of `build_window()` and stored in `WindowGeometry.debug_info`:

| Field | Type | Description |
|-------|------|-------------|
| `points` | `List[DebugPoint]` | Named points with coordinates |
| `circles` | `List[DebugCircle]` | Construction circles |
| `lines` | `List[DebugLine]` | Construction lines |
| `arcs` | `List[DebugArc]` | Construction arcs |

## Activation

Pass `--debug` to the CLI to enable recording. When active, the debug geometry is available in the `WindowGeometry` returned by `build_window()` but is **not** rendered by `SVGRenderer` — it requires a separate render pass or a debug-aware renderer.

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
