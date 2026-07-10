---
title: "Three-Layer Architecture"
type: "concept"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/styles.py"
  - "gothic_tracery/cli.py"
  - "gothic_tracery/types.py"
  - "gothic_tracery/renderers.py"
updated_at: "2026-07-10"
---

# Three-Layer Architecture

The system is organized in three layers:

```
Geometry (pure math) → Tree Assembly (styles.py) → Renderer (SVG output)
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
| `debug.py` | Side-channel `DebugRecorder` for construction geometry visualization (no-op when inactive) |

## Layer 2: Tree Assembly

`styles.py` is the assembly layer. `build_window()` calls arch shape strategy, recursive group partitioning, rosette layout, and central pane lowering → `WindowGeometry`.

### Tree grouping

`n_subwindows` must be 2-3-smooth (n = 2^a × 3^b). The tree is built recursively:
- **n ≤ 3**: create n leaf `WindowPane`s directly, wrap in `ComposedWindow`
- **n > 3**: choose grouping factor k ∈ {2, 3}, split into k groups of n/k panes, recurse

Each `ComposedWindow` at every level can host its own rosette. Sub-level rosette config is independently controllable via `sub_rosette_type` / `sub_n_foils`.

### Recursive central pane lowering

Applied at any level with 3+ odd children and a rosette. The middle child's arch is lowered to meet the rosette bottom. Helper functions:
- `_translate_point(p, dy)` — translate a Point
- `_translate_arc(a, dy)` — translate an Arc
- `_translate_ri(ri, dy)` — translate a RosetteInstance
- `_translate_node(node, dy)` — recursively translate a whole subtree

## Layer 3: Renderer

Output backend consuming the `WindowGeometry` tree.

| Module | Role |
|---|---|
| `renderers.py` | `SVGRenderer` (working — tree-walking), `DXFRenderer` / `OpenSCADRenderer` (stubs) |

### Mullion alignment

Mullions between siblings start at `node.outer_arch[0].start.y` (the node's arch base), NOT hardcoded `0.0`. This ensures that mullions in lowered sub-groups start at the lowered base.

### Rosette rendering

Roette foil arcs are rendered per-level from `node.rosette_instances`, not from a flat `win.rosette` list. Each `ComposedWindow` draws its own rosette circle, foil arcs, and convex triangle boundary arcs before recursing into children.

## Configuration flow

Parameters flow from CLI args → `resolve_window_params()` → `build_window()` → `WindowGeometry` → `SVGRenderer`. The typed `WindowGeometry` dataclass carries all structural information; the renderer walks the tree recursively. Debug geometry is stored in `WindowGeometry.debug_info` (set via `--debug` CLI flag).

## Tree structure examples

```
n=4 (group_factor=2):
Root ComposedWindow [full width, outer arch, root rosette]
├── ComposedWindow [left half, sub-arch, sub-rosette]
│   ├── WindowPane (0)
│   └── WindowPane (1)
└── ComposedWindow [right half, sub-arch, sub-rosette]
    ├── WindowPane (2)
    └── WindowPane (3)
```

```
n=8 (group_factor=2):
Root ComposedWindow
├── ComposedWindow (left half)
│   ├── ComposedWindow (left quarter)
│   │   ├── WindowPane (0)
│   │   └── WindowPane (1)
│   └── ComposedWindow (right quarter)
│       ├── WindowPane (2)
│       └── WindowPane (3)
└── ComposedWindow (right half)
    ├── ComposedWindow (left quarter)
    │   ├── WindowPane (4)
    │   └── WindowPane (5)
    └── ComposedWindow (right quarter)
        ├── WindowPane (6)
        └── WindowPane (7)
```

## Related pages

- [[window-geometry]] — the data model shared across all layers
- [[rendering]] — Layer 3 output
- [[arch-shapes]] — Layer 1 strategy
- [[rosette-strategy]] — Layer 1 strategy
