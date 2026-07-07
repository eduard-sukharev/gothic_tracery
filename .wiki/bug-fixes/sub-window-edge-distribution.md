---
title: "Sub-Window Edge-to-Edge Distribution"
type: "bug-fix"
status: "active"
language: "default"
source_paths: ["gothic_tracery/styles.py"]
updated_at: "2026-07-07"
---

# Sub-Window Edge-to-Edge Distribution

## Symptoms

With the original `n_subwindows` implementation (option A: walls inset by half-width), 3 lancets produced a visual imbalance — the outer walls were thicker than the inner mullions, and lancets weren't symmetric.

## Root Cause

Two approaches exist for distributing n sub-windows:

- **Option A (inset walls)**: Walls at `±0.5 * sub_width` from outer edge. Leaves gaps at edges, walls are `border_width/2` thick, mullions are `border_width`.
- **Option B (edge-to-edge)**: Walls at the true outer window edges. `border_width` thick everywhere. Inner mullions are `border_width` between adjacent lancets.

The original implementation used Option A, which was inconsistent — outer walls half the thickness of interior mullions.

## Fix

Switch to Option B: distribute sub-windows edge-to-edge with walls at the window boundary. Sub-window `x_left` and `x_right` span the full width:

```python
sub_width = width / n_subwindows
for i in range(n_subwindows):
    x_left = -hw + i * sub_width
    x_right = x_left + sub_width
```

Walls and mullions both get full `border_width`. Symmetric about x=0.

## Related pages

- [[window-geometry]] — SubWindowSpec uses edge-to-edge x_left/x_right
- [[sub-window-width]] — original sub-window width fix (superseded, marked stale)
