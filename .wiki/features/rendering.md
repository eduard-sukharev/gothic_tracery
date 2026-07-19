---
title: "SVG Rendering"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-19"
---

# SVG Rendering

Defined in `gothic_tracery/renderers.py`. `SVGRenderer` produces SVG output by recursively walking the `ComposedWindow`/`WindowPane` tree.

## Architecture

The renderer no longer uses a PlanarGraph intermediary. It walks the tree directly:

```
SVGRenderer.render(win)
  ├── _render_thin(win)   (thickness=0)
  │     └── _draw_node_thin(root, node, win)
  │           ├── ComposedWindow: draw outer arch, rosette circle + cutout path + boundary arcs,
  │           │                   recurse into children, draw mullions between siblings
  │           └── WindowPane: draw sub-arch, draw cusps (cutouts)
  └── _render_thick(win)  (thickness>0)
        └── _draw_node_thick(root, node, win, thickness)
              ├── ComposedWindow: draw outer arch frame (evenodd), rosette ring + cutout frame
              │   (multi_foil_rosette for both outer/inner boundaries) + boundary arcs,
              │   recurse, mullions
              └── WindowPane: draw sub-arch frame, draw cusps (cutouts)
```

## Key behaviors

- **Rosette cutout path** is drawn per-level from `node.rosette_instances` (replaces separate foil-ring and center-ring elements).
- **Rosette circle** is drawn BEFORE children (behind the children's geometry).
- **Mullions** start at `node.outer_arch[0].start.y` (the node's arch base), not hardcoded `0.0`. This correctly handles lowered sub-groups.
- **Convex triangle boundary arcs** are drawn at each level from `node.rosette_instances[].boundary_arcs`.

## Thin mode (only mode)

Stroke-only output with dashed/dotted overlay lines:

| Element | Stroke | Width | Class |
|---|---|---|---|
| Outer arch | Black | 0.025 | `outer-arch` |
| Sub-arches | Dark gray (#444) | 0.02 | `sub-arch` |
| Mullions | Dark gray (#444) | 0.02 | vertical line |
| Cusps | Medium gray (#555) | 0.015 | `cusp` |
| Rosette circle | Black | 0.025 | `rosette-circle` |
| Cutout path | Medium gray (#888) | 0.01 | `cutout-path` |
| Convex triangle boundary | Dark gray (#444) | 0.02 | `convex-triangle` |
| Sill | Black | 0.025 | horizontal line |
| Outer walls | Black | 0.025 | vertical lines |

## Arc sweep rules

`arc_svg()` computes sweep flags dynamically:

- **Structural arcs** (outer arch, sub-arches): `long_way=False` — short way around. Sweep flag computed from CW angular span.
- **Foil arcs** (rosette cusps): explicit `sweep` flag toward vertex (not `long_way` heuristic).
- **Cutout path arcs** (6-arc): foil outer arcs use `sweep=1` (CCW, outward), center-circle arcs use `long_way=False`.
- **Cutout path arcs** (3-arc): each arc uses `sweep=1` (CCW, outward through vertex), `long_way` based on CCW span.
- **Cusp arcs** (pane cutouts): use `arc.long_way` field (set to `False` during generation).

## ViewBox computation

Computed from actual geometry bounding box:
```python
tip_y = _arch_tip(win.outer_arch).y
min_x = -hw - margin
min_y = tip_y - margin
max_x = hw + margin
max_y = h + margin
```

No coordinate shifting — points are used as-is, viewBox handles padding.

## Thick mode

Border plane rendering using `fill-rule="evenodd"`. Active when `thickness > 0`.

Each stone frame is an SVG `<path>` with two concentric outlines (outer + inner offset by `thickness/2`) of the same shape, filled with evenodd rule to create a ring.

For rosettes with a trefoil cutout, the cutout-frame is constructed by calling `multi_foil_rosette()` twice — once for the outer boundary (radius `R + t_ros`, ratio `(r_foil + t_ros)/(R + t_ros)`) and once for the inner boundary (radius `R - t_ros`, ratio `(r_foil - t_ros)/(R - t_ros)`). Each uses its own ratio, ensuring both trefoils follow the inscribed-polygon construction appropriate for their radius. Falls back to `_offset_cutout_path()` when the inner ratio drops below the minimum for the foil count.

| Element | Fill | Class |
|---|---|---|
| Outer arch frame | `#333` evenodd | `composed-frame-l0`, `pane-frame-l1` |
| Rosette main ring | `#333` evenodd | `rosette-ring` |
| Rosette cutout frame | `#333` evenodd | `cutout-frame` |
| Convex triangle boundary | `#333` evenodd | `convex-triangle-ring` |
| Mullions | `#444` stroke | `mullion` |

## DXF and OpenSCAD

`DXFRenderer` and `OpenSCADRenderer` are stubs raising `NotImplementedError`.

## Related pages

- [[window-geometry]] — WindowGeometry consumed by renderer
- [[arch-shapes]] — arch arc sweep rules must be correct
- [[rosette-strategy]] — rosette foil arcs
- [[two-layer-architecture]] — how the renderer walks the tree
