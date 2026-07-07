---
title: "Window Geometry Data Model"
type: "entity"
status: "active"
language: "default"
source_paths: ["gothic_tracery/types.py"]
updated_at: "2026-07-07"
---

# Window Geometry Data Model

Defined in `gothic_tracery/types.py`. These dataclasses replace the ad-hoc dict return from the original monolith.

## SubWindowSpec

Represents a single lancet (pointed-arch sub-window):

| Field | Type | Description |
|---|---|---|
| `x_left` | float | Left boundary x-coordinate |
| `x_right` | float | Right boundary x-coordinate |
| `outer` | `List[Arc]` | Centerline arch arcs (shared with border plane) |
| `inner` | `List[Arc]` | Offset inner arcs for glass hole boundary (bw mode) |

## WindowGeometry

Complete structural description of a window, produced by `build_window()`:

| Field | Type | Description |
|---|---|---|
| `width` | float | Total width |
| `height` | float | Arch base to sill |
| `sub_base` | float | Y-offset where sub-arch bases begin |
| `sub_windows` | `List[SubWindowSpec]` | All lancets |
| `outer_arch` | `List[Arc]` | Main arch centerline |
| `outer_arch_outer` | `List[Arc]` | Outset outer arch (border plane boundary) |
| `circle_center` | `Optional[Point]` | Rosette center (None if no rosette) |
| `circle_radius` | float | Rosette radius (0 if no rosette) |
| `rosette` | `List[Arc]` | Foil decorative arcs |
| `rosette_instances` | `List[RosetteInstance]` | Rosette metadata with hole curves |
| `border_width` | float | Uniform border width |
| `arch_shape` | `ArchShape` | The arch shape strategy used |
| `sub_arch_shape` | `ArchShape` | Sub-arch shape strategy (usually same) |

Python 3.7 note: uses `from __future__ import annotations` to avoid circular imports with `rosettes.py`.

## Related pages

- [[planar-graph]] — consumes `rosette_instances` and sub-window `inner` arcs
- [[arch-shapes]] — produces the `List[Arc]` values
- [[rosette-strategy]] — produces `RosetteInstance` metadata
