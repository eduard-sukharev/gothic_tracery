---
title: "Non-intersecting Inner Offset Circles"
type: "bug-fix"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-20"
---

# Non-intersecting Inner Offset Circles

## Problem

For 4-foil circle rosettes with `foil_radius_ratio=0.4` (capped to `min_ratio=0.414`), the inner offset path in thick mode was wrong. `_offset_cutout_path` produced arcs with incorrect radii (0.416 vs expected 0.374), causing the inner cutout boundary to not maintain a uniform `t_ros` distance from the center cutout.

## Root cause

`multi_foil_rosette` generates different cutout_path structures depending on the geometry:

- **3-foil** (ratio 0.46): **6-arc path** — 3 foil arcs alternating with 3 connecting arcs centered at the rosette center. Adjacent center spacing is `d_center ≈ 0.54 < 2 × inner_r ≈ 0.85`, so ALL offset circle pairs intersect → correct joints.
- **4-foil** (ratio 0.41): **4-arc short-path** — all centers are foil centers spaced at `d_center ≈ 0.83 > 2 × inner_r ≈ 0.75`. NO offset pairs intersect.

The old `_offset_cutout_path` used centroid projection for non-intersecting pairs, forcing both arcs to share a single joint point. This changed the distance from the foil center to the arc endpoint, producing incorrect arc radii.

## Fix

`_offset_cutout_path` (`renderers.py:98-141`) now uses **centroid-centered connecting arcs** for non-intersecting pairs:

1. Each foil arc keeps its **independently-offset** start/end, maintaining the correct radius (`r_foil + delta`)
2. A **connecting arc** centered at the centroid bridges the gap between each foil arc's end and the next foil arc's start
3. The result mirrors the 2n-arc structure used by multi_foil_rosette for 3-foil layouts

The fix applies to both inner (negative delta) and outer (positive delta) offsets, though the outer case never triggers it (circles always intersect when expanding).

Additionally, the thick rendering now selects the outer and inner cutout paths **independently** — `multi_foil_rosette` is used when the ratio exceeds the per-N minimum, falling back to `_offset_cutout_path` only when needed for that specific boundary (`renderers.py:396-405`).

## Related pages

- [[rendering]] — thick mode and `_offset_cutout_path`
- [[rosette-strategy]] — cutout path structure (6-arc vs 3-arc)
