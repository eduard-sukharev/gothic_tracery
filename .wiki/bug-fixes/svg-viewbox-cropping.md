---
title: "SVG ViewBox Cropping"
type: "bug-fix"
status: "active"
language: "default"
source_paths: ["gothic_tracery/renderers.py"]
updated_at: "2026-07-06"
---

# SVG ViewBox Cropping

## Symptoms

Generated SVG files showed only the lower-right corner of the window when opened in a browser or image viewer. The arch tip was cropped.

## Root Cause

The viewBox was hardcoded to start at `(0, 0)`:

```python
viewBox: f'0 0 {svg_w} {svg_h}'
```

But the arch tip has negative y (upward in SVG coordinates). For an equilateral arch with width=4.0, the tip is at `y ≈ -3.464`. A viewBox starting at `y=0` clips everything above the arch base.

Additionally, a coordinate-shift function `s(p) = Point(p.x + margin, p.y + margin)` was used to add padding, but this couldn't fix the negative-y problem since the tip stayed negative after shifting.

## Fix

Compute the actual bounding box from the window geometry and set the viewBox to include everything:

```python
tip_y = window['outer_arch'][0].end.y  # arch tip (negative)
min_x = -hw - margin
min_y = tip_y - margin
max_x = hw + margin
max_y = h + margin
viewBox: f'{min_x} {min_y} {max_x-min_x} {max_y-min_y}'
```

The `s(p)` function was removed — points are used as-is, and the viewBox handles the padding.
