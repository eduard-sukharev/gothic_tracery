---
title: "Sub-Level Rosette Ellipse X Must Use Group Midpoint"
type: "bug-fix"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/rosettes.py"
updated_at: "2026-07-10"
---

# Sub-Level Rosette Ellipse X Must Use Group Midpoint

## Symptoms

Rosettes at intermediate tree levels (sub-groups not centered at x=0) were placed at the wrong x position and had tiny radii (~0.005). Visually, they appeared as tiny dots off-center in the sub-group's spandrel.

## Root Cause

`CentralRosetteLayout.place()` hard-coded `ax=0` when intersecting the ellipse with the vertical line:

```python
center = ellipse_line_intersection(f1, f2, sum_dist, 0)
```

The vertical line x=0 is correct only for the root level (centered at 0). For sub-levels (e.g., a sub-group spanning [-2, 0]), the rosette should be placed at the sub-group's midpoint x=-1.

The fallback `Point(0, -width * 0.3)` also used x=0 instead of the group midpoint.

## Fix

Compute the vertical line x from the outer arch's midpoint:

```python
ax = (outer_arch[0].start.x + outer_arch[-1].end.x) / 2.0
center = ellipse_line_intersection(f1, f2, sum_dist, ax)
```

And use the same midpoint for the fallback:

```python
if center is None:
    width = abs(outer_arch[0].start.x - outer_arch[-1].end.x)
    center = Point(ax, -width * 0.3)
```

## Verification

Before: Sub-level rosettes had radius ~0.005 and were placed at x=0 regardless of the sub-group position. After: Sub-level rosettes are properly centered in their sub-group with correct radius (e.g., radius=0.5 for a span-2 subgroup).
