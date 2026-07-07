---
title: "Arch Shape Strategy"
type: "feature"
status: "active"
language: "default"
source_paths: ["gothic_tracery/shapes.py", "gothic_tracery/geometry.py"]
updated_at: "2026-07-07"
---

# Arch Shape Strategy

Defined in `gothic_tracery/shapes.py`. The ArchShape protocol lets the outer and sub-arches use different geometric constructions while keeping the rest of the pipeline unchanged.

## ArchShape Protocol

```python
class ArchShape:
    def compute(pL: Point, pR: Point, excess: float) -> List[Arc]: ...
    def compute_offset(pL, pR, excess, offset_left, offset_mid, offset_right) -> List[Arc]: ...
    def rosette_foci(outer_arch, sub_windows): ...
```

Return type is `List[Arc]` (not `Tuple[Arc, Arc]`) to support shapes with more than 2 segments.

## PointedArch

Standard circular-arc pointed arch. Same geometry as the original `pointed_arch()` in `geometry.py`. Returns 2 arcs:

- Midpoint offset: `d = (excess - 1) * span`
- `mL`, `mR` shifted horizontally by `d`
- Left arc: start `pL`, center `mR`, end tip
- Right arc: start tip, center `mL`, end `pR`
- `excess=1.0` = equilateral (centers coincide with base points)

## OgeeArch

An S-curve arch with 4 arcs — 2 on each side, tangent-continuous at an inflection point at ~55% of the arch height:

- Lower arcs bulge outward (larger radius)
- Upper arcs curve inward to a sharp apex
- Single `excess` parameter drives both lower and upper curvature proportionally
- Inflection angle computed via `asin(inf_y / r_lower)`

## Backward compatibility

The module-level `pointed_arch()` and `offset_pointed_arch()` functions in `geometry.py` delegate to `PointedArch()` for callers that haven't migrated to the strategy interface.

## Related pages

- [[window-geometry]] — `outer_arch` and sub-window `outer`/`inner` are `List[Arc]`
- [[rosette-strategy]] — rosette center depends on arch arc centers
- [[three-layer-architecture]] — arch shape is selected at the style layer
