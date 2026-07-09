---
title: "Two-Layer Architecture"
type: "concept"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/styles.py"
  - "gothic_tracery/cli.py"
  - "gothic_tracery/types.py"
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-09"
---

# Two-Layer Architecture

The system is organized in two layers connected by the assembly code in `styles.py` and `cli.py`:

```
Geometry (pure math) → Renderer (SVG output)
```

The middle **graph/PlanarGraph** layer was removed (see git history for the prior three-layer design). The renderer now walks a recursive `ComposedWindow`/`WindowPane` tree directly.

## Layer 1: Geometry

Pure math with zero dependencies. Produces geometric primitives (`Point`, `Arc`) and assembles them into a recursive tree of window components.

| Module | Role |
|---|---|
| `geometry.py` | Low-level: `Point`, `Arc`, circle intersection, ellipse intersection, multi-foil rosette, pane cusps, convex triangle rosette |
| `types.py` | Data model: `WindowGeometry`, `ComposedWindow`, `WindowPane`, `RosetteInstance` dataclasses |
| `shapes.py` | Strategy: `ArchShape` protocol + `PointedArch` |
| `rosettes.py` | Strategy: `RosetteGenerator` (MultiFoilRosette, ConvexTriangleRosette), `RosetteLayout` (CentralRosetteLayout, PerSubWindowLayout, ConvexTriangleLayout) |

## Layer 2: Renderer

Output backend consuming the `WindowGeometry` tree.

| Module | Role |
|---|---|
| `renderers.py` | `SVGRenderer` (working — tree-walking), `DXFRenderer` / `OpenSCADRenderer` (stubs) |

## Assembly (the bridge)

`styles.py` is the single assembly point:
1. `build_window()` calls arch shape strategy, sub-window partitioning, rosette layout → `WindowGeometry` with a recursive `ComposedWindow` root
2. Each `ComposedWindow` contains children (`WindowPane` leaf nodes) and optional `RosetteInstance`s

`cli.py` is the pipeline entry point:
```python
win = build_window(**params)
SVGRenderer().render(win, filename)
```

## Configuration flow

Parameters flow from CLI config dicts → `build_window()` → `WindowGeometry` → `SVGRenderer`. The typed `WindowGeometry` dataclass carries all structural information; the renderer walks the tree recursively.

## Tree structure

```
WindowGeometry
  └── root: ComposedWindow        (outer arch + children + rosettes)
        ├── children[0]: WindowPane  (or ComposedWindow for recursion)
        │     ├── arch: List[Arc]    (pointed arch arcs)
        │     └── cutouts: cusp arcs
        ├── children[1]: WindowPane
        └── rosette_instances: RosetteInstance[]
              ├── arcs: foil arcs
              └── boundary_arcs: convex triangle boundary
```

## Related pages

- [[window-geometry]] — the data model shared across all layers
- [[rendering]] — Layer 2 output
- [[arch-shapes]] — Layer 1 strategy
- [[rosette-strategy]] — Layer 1 strategy
