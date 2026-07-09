---
title: "PlanarGraph Engine (Removed)"
type: "entity"
status: "stale"
language: "default"
source_paths: []
updated_at: "2026-07-09"
---

# PlanarGraph Engine — Removed

**Status: STALE** — `gothic_tracery/graph.py` has been **deleted**. The PlanarGraph engine, Curve, Ridge, and Cycle dataclasses no longer exist.

The renderer now walks the `ComposedWindow`/`WindowPane` tree directly rather than going through an intermediate graph layer. See [[two-layer-architecture]] for the current architecture.

## History

The PlanarGraph engine was a computational geometry layer that produced glass-hole boundary cycles from style metadata. It was used in the original three-layer architecture (Geometry → Graph → Renderer) but was removed when the system was simplified to a recursive tree model.

Key removed components:
- `PlanarGraph.solve()` — produced glass hole cycles
- `Ridge` — centerline curve with per-side offset distances
- `Cycle` — closed ring of Curve edges (CW = hole)
- `Curve` — parametric curve segment with offset/reverse/evaluate

## Related pages

- [[two-layer-architecture]] — current architecture (PlanarGraph removed)
- [[rendering]] — tree-walking renderer replaced graph-based rendering
