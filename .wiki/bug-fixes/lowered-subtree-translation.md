---
title: "Lowered ComposedWindow Must Translate Entire Subtree"
type: "bug-fix"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/styles.py"
updated_at: "2026-07-10"
---

# Lowered ComposedWindow Must Translate Entire Subtree

## Symptoms

When a `ComposedWindow` child was lowered as the middle of 3+ odd children, only its `outer_arch` was recomputed at the lowered base. Internal leaf WindowPanes and their cusps remained at y=0, appearing above the lowered arch with misplaced cusps.

Affected: n=6 with group_factor=2 (2 groups of 3 at root), n=9 with group_factor=3 (3 groups of 3 at root), and any level where a ComposedWindow subgroup is lowered.

## Root Cause

`_lower_central_pane()` only replaced the `outer_arch` of the lowered ComposedWindow:

```python
children[mid] = dataclasses.replace(cp, outer_arch=new_outer)
```

This left the internal children (WindowPane arches, cusps, rosette instances) at their original y=0 positions while the outer arch was at y=dy.

## Fix

Translate the entire subtree by dy, then override with the freshly computed outer arch:

```python
lowered = _translate_node(cp, dy)
children[mid] = dataclasses.replace(lowered, outer_arch=new_outer)
```

New helper functions in `styles.py`:
- `_translate_point(p, dy)` — translate a Point
- `_translate_arc(a, dy)` — translate an Arc
- `_translate_ri(ri, dy)` — translate a RosetteInstance
- `_translate_node(node, dy)` — recursively translate a whole subtree (WindowPane or ComposedWindow)

## Verification

Before: After lowering, middle sub-group inner leaf bases were at y=0 while outer arch was at y=0.724. After: inner leaf bases match the outer arch at y=0.724, cusps are translated by the same dy (e.g., from cusp_y=-0.131 to cusp_y=0.593).
