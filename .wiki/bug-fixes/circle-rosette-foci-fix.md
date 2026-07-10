---
title: "Circle Rosette Foci Used Central Pane Instead of Side Panes"
type: "bug-fix"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/rosettes.py"
  - "gothic_tracery/styles.py"
updated_at: "2026-07-10"
---

# Circle Rosette Foci Used Central Pane Instead of Side Panes

## Symptoms

For n≥3 odd sub-windows with a circle rosette (`rosette_type='circle'`), the rosette was not tangent to the side pane inner arcs. The central pane was reshaped with a non-equilateral arch (via `pointed_arch(pL, pR, new_excess)`) to meet the rosette, instead of being translated as an equilateral arch.

## Root Cause

Two issues in the original approach:

1. **Wrong ellipse focus** (`rosettes.py:71`): `CentralRosetteLayout.place()` used `sub_windows[mid].arch[0]` (central pane's left arc center) as the second focus instead of `sub_windows[0].arch[1]` (left pane's right arc center). The rosette was tangent only to the outer arch and the central pane arc — not to the side pane arcs.

2. **Wrong central pane treatment** (`styles.py:287-292`): For circle rosettes, the central pane was reshaped via `pointed_arch(pL, pR, new_excess)` with a computed excess parameter, producing a non-equilateral arch. The user wanted the central pane to remain equilateral (excess=1.0) with its base points translated downward so the tip lands on the rosette circle bottom.

## Fix

### rosettes.py:71 — Correct ellipse foci

Uses the arcs that face the rosette from the side panes:

```python
if n >= 3 and n % 2 == 1:
    ls = sub_windows[0].arch[1]   # left pane's right arc
else:
    ls = sub_windows[-1].arch[0]  # right pane's left arc (n=2)
```

The ellipse equation `dist(O, C_outer) + dist(O, C_left) = R_outer + r_left` follows from the two tangency conditions (internal to outer arch, external to left pane right arc). For equilateral arches the two foci coincide at `(-2, 0)` — the ellipse degenerates to a circle, and the solver handles it correctly.

### styles.py:275-292 — Unify central pane translation

The `if ri.boundary_arcs` / `else` split was removed. Both triangle and circle rosettes now use the same equilateral arch translation:

```python
equil_tip_y = -math.sqrt(3.0) * half
dy = target_tip_y - equil_tip_y
if dy < 0:
    dy = 0.0
pL = Point(cp.x_left, dy)
pR = Point(cp.x_right, dy)
new_tip = Point(0.0, dy + equil_tip_y)
new_arch = [
    Arc(pL, pR, new_tip, long_way=False),
    Arc(new_tip, pL, pR, long_way=False),
]
```

## Verification

For n=3 equilateral, width=4:
- Left pane right arc: center `(-2, 0)`, radius `4/3`
- Right pane left arc: center `(2, 0)`, radius `4/3`
- Outer arch right arc: center `(-2, 0)`, radius `4`
- Rosette center: `(0, -1.764)`, radius `1.333`
- Tangent to all three arcs ✓
- Central pane tip: `(0, -0.431)` = rosette bottom ✓

Also verified for n=3 pointed (excess=1.5), n=4, n=6, and triangle rosettes (no regression).
