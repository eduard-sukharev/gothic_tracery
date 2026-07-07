---
title: "Three-Layer Architecture"
type: "concept"
status: "active"
language: "default"
source_paths: ["gothic_tracery/styles.py", "gothic_tracery/cli.py"]
updated_at: "2026-07-07"
---

# Three-Layer Architecture

The system is organized in three layers connected by the assembly code in `styles.py` and `cli.py`:

```
Geometry (pure math) → Graph (computational geometry) → Renderer (output)
```

## Layer 1: Geometry

Pure math with zero dependencies. Produces geometric primitives (Points, Arcs) and composite shapes.

| Module | Role |
|---|---|
| `geometry.py` | Low-level: `Point`, `Arc`, circle intersection, ellipse intersection, multi-foil rosette |
| `types.py` | Data model: `WindowGeometry`, `SubWindowSpec` dataclasses |
| `shapes.py` | Strategy: `ArchShape` protocol + `PointedArch`, `OgeeArch` |
| `rosettes.py` | Strategy: `RosetteGenerator`, `MultiFoilRosette`, `RosetteLayout` |

## Layer 2: Graph

Computational geometry engine that produces glass-hole boundaries from style ridges.

| Module | Role |
|---|---|
| `graph.py` | `PlanarGraph` with `Curve`, `Ridge`, `Cycle` |

## Layer 3: Renderer

Output backends consuming cycles + window metadata.

| Module | Role |
|---|---|
| `renderers.py` | `SVGRenderer` (working), `DXFRenderer` / `OpenSCADRenderer` (stubs) |

## Assembly (the bridge)

`styles.py` is the bridge between Layer 1 and Layer 2:
1. `build_window()` calls arch shapes, sub-window partitioning, rosette layout → `WindowGeometry`
2. `GothicStyle.generate_ridges()` produces ridge curves for the graph engine

`cli.py` is the pipeline entry point:
```python
ridges, metadata = GothicStyle().generate_ridges(params)
cycles = PlanarGraph().solve(metadata, params)
SVGRenderer().render(cycles, metadata, params, filename)
```

## Configuration flow

Parameters flow from CLI config dicts → `build_window()` → `WindowGeometry` → `PlanarGraph` → `SVGRenderer`. Each layer consumes only the fields it needs, communicated through the typed `WindowGeometry` dataclass and the metadata dict.

## Related pages

- [[window-geometry]] — the data model shared across all layers
- [[planar-graph]] — Layer 2 engine
- [[rendering]] — Layer 3 output
- [[arch-shapes]] — Layer 1 strategy
- [[rosette-strategy]] — Layer 1 strategy
