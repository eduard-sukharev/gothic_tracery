---
title: "SVG Rendering"
type: "feature"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-09"
---

# SVG Rendering

Defined in `gothic_tracery/renderers.py`. `SVGRenderer` produces SVG output by recursively walking the `ComposedWindow`/`WindowPane` tree.

## Architecture

The renderer no longer uses a PlanarGraph intermediary. It walks the tree directly:

```
SVGRenderer.render(win)
  └── _render_thin(win)
        └── _draw_node_thin(root, node, win)
              ├── ComposedWindow: draw outer arch, rosette foils, recurse into children, draw mullions
              └── WindowPane: draw sub-arch, draw cusps (cutouts)
```

## Thin mode (only mode)

Stroke-only output with dashed/dotted overlay lines:

| Element | Stroke | Width | Class |
|---|---|---|---|
| Outer arch | Black | 0.025 | `outer-arch` |
| Sub-arches | Dark gray (#444) | 0.02 | `sub-arch` |
| Mullions | Dark gray (#444) | 0.02 | vertical line |
| Cusps | Medium gray (#555) | 0.015 | `cusp` |
| Rosette foils | Medium gray (#666) | 0.015 | `foil` |
| Convex triangle boundary | Dark gray (#444) | 0.02 | `convex-triangle` |
| Sill | Black | 0.025 | horizontal line |
| Outer walls | Black | 0.025 | vertical lines |

## Arc sweep rules

`arc_svg()` computes sweep flags dynamically:

- **Structural arcs** (outer arch, sub-arches): `long_way=False` — short way around. Sweep flag computed from CW angular span.
- **Foil arcs** (rosette cusps): `long_way=True` — long way for outward bulge.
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

## Auto-generated configs (8 outputs)

| File | Key Features |
|---|---|
| `gothic_window_simple.svg` | 2 sub-windows, no rosette |
| `gothic_window_trefoil.svg` | 3 round standing foils |
| `gothic_window_quadrefoil.svg` | 4 round standing foils |
| `gothic_window_lying_quadrefoil.svg` | 4 round lying foils |
| `gothic_window_triple_lancet.svg` | 3 sub-windows, no rosette |
| `gothic_window_quad_lancet.svg` | 4 sub-windows, no rosette |
| `gothic_window_pane_trefoil.svg` | Single pane with 3 cusps (`n_subwindows=0`) |
| `gothic_window_convex_triangle.svg` | Convex triangle rosette between 2 sub-arches |

## Thick mode (not implemented)

Border plane rendering (`fill-rule="evenodd"`) was previously done in the old `graph.py`-based pipeline. Not currently implemented in the tree-walking renderer. See git history for the prior approach: single SVG `<path>` with outer boundary minus glass holes, fillets emerging naturally between holes.

## DXF and OpenSCAD

`DXFRenderer` and `OpenSCADRenderer` are stubs raising `NotImplementedError`.

## Related pages

- [[window-geometry]] — WindowGeometry consumed by renderer
- [[arch-shapes]] — arch arc sweep rules must be correct
- [[rosette-strategy]] — rosette foil arcs
- [[two-layer-architecture]] — how the renderer walks the tree
