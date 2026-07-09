---
title: "Window Geometry Data Model"
type: "entity"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/types.py"
  - "gothic_tracery/styles.py"
updated_at: "2026-07-09"
---

# Window Geometry Data Model

Defined in `gothic_tracery/types.py`. These dataclasses form a recursive tree that the renderer walks directly.

## RosetteInstance

A single rosette placed in the window — carries decorative foil arcs:

| Field | Type | Description |
|---|---|---|
| `center` | `Point` | Rosette center |
| `radius` | `float` | Rosette circle radius |
| `arcs` | `List[Arc]` | Interior decorative foil arcs |
| `tag` | `str` | Semantic label (`'center'`, `'side'`, `'pair_0_1'`) |
| `boundary_arcs` | `List[Arc]` | Convex triangle boundary arcs (3 arcs, default empty) |

## WindowPane

Leaf node — a single lancet pane with cutouts (cusps) under its arch:

| Field | Type | Description |
|---|---|---|
| `x_left` | `float` | Left boundary x-coordinate |
| `x_right` | `float` | Right boundary x-coordinate |
| `arch` | `List[Arc]` | Pointed arch from base-left to base-right through tip |
| `cutouts` | `List[List[Arc]]` | Each element is a closed cusp/foil shape |
| `sill_y` | `float` | Y-coordinate of the sill (bottom) |

## ComposedWindow

Internal node — an enclosing pointed arch, children, and optional rosettes:

| Field | Type | Description |
|---|---|---|
| `x_left` | `float` | Left boundary x-coordinate |
| `x_right` | `float` | Right boundary x-coordinate |
| `outer_arch` | `List[Arc]` | Main arch centerline arcs |
| `children` | `List[WindowSpec]` | Sub-windows (leaf panes or nested ComposedWindows) |
| `rosette_instances` | `List[RosetteInstance]` | Rosettes in this window's spandrel |

## WindowGeometry

Complete description of a Gothic window's structural geometry:

| Field | Type | Description |
|---|---|---|
| `width` | `float` | Total width |
| `height` | `float` | Arch base to sill |
| `root` | `ComposedWindow` | Root of the recursive composition tree |
| `outer_arch` | `List[Arc]` | Convenience: root's outer arch |
| `circle_center` | `Point` | Convenience: first rosette's center |
| `circle_radius` | `float` | Convenience: first rosette's radius |
| `rosette` | `List[Arc]` | Convenience: all rosette foil arcs flattened |
| `rosette_instances` | `List[RosetteInstance]` | Convenience: all rosette instances |

Python 3.7 note: uses `from __future__ import annotations` to avoid circular imports with `rosettes.py`.

## Related pages

- [[arch-shapes]] — produces the `List[Arc]` values
- [[rosette-strategy]] — produces `RosetteInstance` metadata
- [[rendering]] — walks the tree during SVG output
- [[two-layer-architecture]] — how the tree is assembled
