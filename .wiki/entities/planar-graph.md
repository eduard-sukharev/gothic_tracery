---
title: "PlanarGraph Engine"
type: "entity"
status: "active"
language: "default"
source_paths: ["gothic_tracery/graph.py"]
updated_at: "2026-07-07"
---

# PlanarGraph Engine

Defined in `gothic_tracery/graph.py`. Produces glass-hole boundary cycles from style metadata.

## Curve

A parametric curve segment (line or circular arc):

| Method | Description |
|---|---|
| `offset(d)` | Returns a new Curve offset by distance `d` (left of direction) |
| `reverse()` | Reversed direction |
| `to_arc()` | Returns `Arc(start, center, end)` or `None` for straight lines |
| `evaluate(t)` | Point at parameter `t ∈ [0,1]` |
| `approximate(n)` | List of `n+1` sample points |

## Ridge

A centerline curve with per-side offset distances and a tag:

- `curve`: the centerline `Curve`
- `left_offset`, `right_offset`: offset distance for each side
- `tag`: semantic label

`GothicStyle.generate_ridges()` produces ridges from window geometry when `border_width > 0`.

## Cycle

A closed ring of Curve edges, oriented CW (negative area) for holes:

- `edges: List[Curve]`
- `tag`: semantic label (`'glass_hole'`, `'outer_boundary'`, etc.)
- `area`: signed area (negative = CW = hole)

## PlanarGraph

`.solve(metadata, params) -> List[Cycle]`

Currently builds glass holes directly from `WindowGeometry`:
- Sub-window `inner` arcs + vertical side walls + sill → one `Cycle` per lancet
- Rosette `hole_curves` → one `Cycle` per rosette instance

Returns an empty list in thin mode (`border_width=0`) — the renderer handles that path separately.

## Related pages

- [[window-geometry]] — input to PlanarGraph via `GothicStyle.generate_ridges()`
- [[rendering]] — cycles consumed by SVGRenderer
- [[three-layer-architecture]] — where PlanarGraph fits in the pipeline
