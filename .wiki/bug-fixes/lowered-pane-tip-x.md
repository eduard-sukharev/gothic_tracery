---
title: "Central Pane Lowering Tip X Must Use Pane Center"
type: "bug-fix"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/styles.py"
updated_at: "2026-07-10"
---

# Central Pane Lowering Tip X Must Use Pane Center

## Symptoms

When a sub-level 3-pane group had its central pane lowered to meet a rosette, the arch was drawn at the wrong horizontal position — the tip was at x=0 instead of the pane's actual center x. This caused the central pane's arch to be asymmetric and cusps to fail or render incorrectly.

Affected configurations: n=6 with group_factor=2 (2 groups of 3), n=9 with group_factor=3 (3 groups of 3), and any tree level where a 3-pane sub-group's central pane is lowered.

## Root Cause

`styles.py:_lower_central_pane()` hard-coded `0.0` as the tip x-coordinate:

```python
new_tip = Point(0.0, dy + equil_tip_y)  # wrong — only correct at root level
```

At root level the window is centered at x=0, so `0.0` works. At sub-levels (e.g., left half of the window at [-2, 0]), the central pane's center is at x=-1.0, not 0.

## Fix

Use the pane's actual center x-coordinate:

```python
cx = (cp.x_left + cp.x_right) / 2.0
new_tip = Point(cx, dy + equil_tip_y)
```

## Verification

Before: central pane of left sub-group had tip at `(0.000, -0.215)` instead of `(-1.000, -0.215)`. The arch spanned from base at `(-1.333, 0.362)` to tip at `(0.000, -0.215)` — dramatically asymmetric, cusps failed to generate.

After: tip is at the correct `(-1.000, -0.215)`, arch is symmetric within the pane, all 5 cusps generated correctly.
