---
title: "Rosette Center Used Wrong Sub-Arch Arc"
type: "bug-fix"
status: "active"
language: "default"
source_paths: ["gothic_tracery/styles.py", "gothic_tracery/geometry.py"]
updated_at: "2026-07-06"
---

# Rosette Center Used Wrong Sub-Arch Arc

## Symptoms

The rosette was too small (radius 0.667 instead of 1.0 for a 4-unit-wide equilateral window) and did not touch the sub-arch arcs. The rosette appeared floating in the couronnement space.

## Root Cause

In `build_window()` (originally `gothic_tracery.py:312-315`, now in `gothic_tracery/styles.py`), the ellipse foci used the **right** arc of the right sub-arch (center at `(0,0)`, the arc that faces outward) instead of the **left** arc (center at `(2,0)`, the arc that faces inward toward the rosette):

```python
# Before (broken):
_, ro = outer_arch
_, rs = right_sub   # right arc: center=mL=(0,0) — faces outward
center = ellipse_line_intersection(ro.center, rs.center, ...)
```

The right sub-arch's right arc (center `mL=(0,0)`) is the outer wall of the sub-window. The arc that faces the rosette is the left arc (center `mR=(2,0)`). Using the wrong center placed the ellipse too close to the center, producing a smaller rosette that was tangent to the sub-arch circle at a point not on the visible arc.

## Fix

```python
# After (fixed):
_, ro = outer_arch
ls, _ = right_sub   # left arc: center=mR=(2,0) — faces inward
center = ellipse_line_intersection(ro.center, ls.center, ...)
```

## Verification

For a 4-unit-wide equilateral window:
- Outer arch right arc: center `(-2,0)`, radius 4.0
- Right sub-arch left arc: center `(2,0)`, radius 2.0
- Ellipse foci: `(-2,0)` and `(2,0)`, sum = 6.0
- Rosette center: `(0, -2.236)`, radius = 1.0
- Distance from rosette center to sub-arch center: 3.0 = 1.0 + 2.0 ✓
- Tangent point `(0.667, -1.491)` lies on the visible sub-arch arc ✓
