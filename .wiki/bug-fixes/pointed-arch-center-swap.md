---
title: "Pointed Arch Center Swap"
type: "bug-fix"
status: "active"
language: "default"
source_paths: ["gothic_tracery/geometry.py", "gothic_tracery/shapes.py"]
updated_at: "2026-07-06"
---

# Pointed Arch Center Swap

## Symptoms

The outer arch of the generated window had a concave left section and a convex right section. The left arc curved inward instead of outward.

## Root Cause

In `pointed_arch()` (originally `gothic_tracery.py:71`, now in `gothic_tracery/shapes.py`), the arc centers were assigned to the wrong arcs:

```python
# Before (broken):
return Arc(pL, mL, tip), Arc(tip, mR, pR)
```

The left arc `Arc(pL, mL, tip)` uses `mL` as its center, but `pL` is **not** on the circle centered at `mL` — the distance from `mL` to `pL` is `d = (excess-1)*span`, while the radius is `r = excess*span`. These are only equal when `excess` is infinite.

The correct center for the left arc is `mR`: the distance from `mR` to `pL` is `span + d = excess*span = r`, so `pL` lies on the circle centered at `mR`. Similarly, `pR` lies on the circle centered at `mL`.

## Fix

```python
# After (fixed):
return Arc(pL, mR, tip), Arc(tip, mL, pR)
```

## Verification

For an equilateral arch (excess=1.0, width=4.0):
- `pL = (-2, 0)`, `pR = (2, 0)`, `mL = (-2, 0)`, `mR = (2, 0)`
- Left arc: center `mR = (2, 0)`, start `pL = (-2, 0)`, end `tip = (0, -3.464)`
  - `dist(mR, pL) = 4.0 = radius` ✓
  - `dist(mR, tip) = 4.0 = radius` ✓
- Right arc: center `mL = (-2, 0)`, start `tip = (0, -3.464)`, end `pR = (2, 0)`
  - `dist(mL, tip) = 4.0 = radius` ✓
  - `dist(mL, pR) = 4.0 = radius` ✓

Both arcs are now convex, forming a proper pointed arch.
