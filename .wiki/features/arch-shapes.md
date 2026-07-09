---
title: "Arch Shape Strategy"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/shapes.py"
  - "gothic_tracery/geometry.py"
updated_at: "2026-07-09"
---

# Arch Shape Strategy

Defined in `gothic_tracery/shapes.py`. The `ArchShape` protocol lets the outer and sub-arches use different geometric constructions while keeping the rest of the pipeline unchanged.

## ArchShape Protocol

```python
class ArchShape:
    def compute(pL: Point, pR: Point, excess: float) -> List[Arc]: ...
    def rosette_foci(arcs: List[Arc]) -> Tuple[Point, Point, float]: ...
```

- `compute()`: Returns `List[Arc]` forming a continuous path from `pL` to `pR` through the arch tip(s).
- `rosette_foci()`: Returns `(focus1, focus2, sum_distance)` for ellipse-line-intersection rosette centre computation. Default returns the first arc's centre, the last arc's centre, and their radius sum.

## PointedArch

Standard circular-arc pointed arch. Returns 2 arcs:

- Midpoint offset: `d = (excess - 1) * span`
- `mL`, `mR` shifted horizontally by `d`
- **Left arc**: start `pL`, center `mR`, end tip
- **Right arc**: start tip, center `mL`, end `pR`
- `excess=1.0` = equilateral (centers coincide with base points)

### Rosette Foci Override

```python
def rosette_foci(self, arcs: List[Arc]) -> Tuple[Point, Point, float]:
    return arcs[1].center, arcs[0].center, arcs[1].radius() + arcs[0].radius()
```

Returns the **right arc's center** (index 1, which is `mL`) and the **left arc's center** (index 0, which is `mR`). These are the arcs that face inward toward the rosette — swapped relative to the default.

## OgeeArch (removed)

Was present in an earlier version of the code. See git history.

## Backward compatibility

The module-level `pointed_arch()` function in `geometry.py` delegates to `PointedArch()` for callers that haven't migrated to the strategy interface.

## Related pages

- [[window-geometry]] — `outer_arch` and sub-window `arch` are `List[Arc]`
- [[rosette-strategy]] — rosette center depends on arch arc centers via `rosette_foci()`
- [[two-layer-architecture]] — arch shape is selected at the style layer
