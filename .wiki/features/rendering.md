---
title: "SVG Rendering"
type: "feature"
status: "active"
language: "default"
source_paths: ["gothic_tracery/renderers.py"]
updated_at: "2026-07-07"
---

# SVG Rendering

Defined in `gothic_tracery/renderers.py`. `SVGRenderer` produces SVG output with two modes depending on `border_width`.

## Thin mode (border_width = 0)

Stroke-only output: dashed/dotted overlay lines become the primary visible geometry.
- Outer arch: stroke, black
- Sub-arches: stroke, dark gray
- Mullions: vertical lines at sub-window boundaries
- Sill: horizontal line at y = height
- Rosette circle: stroke, gray
- Foil arcs: stroke, gray (long-way arcs)

## Thick mode (border_width > 0)

Single SVG `<path>` with `fill-rule="evenodd"`:
- **Outer boundary**: outer_arch_outer (offset outward) + walls + sill → one closed path
- **Glass holes**: sub-window inner arcs + rosette hole curves → subtracted via evenodd
- **Result**: fillets emerge naturally as the stone between holes — no explicit fillet geometry needed
- **Foil strokes**: drawn on top of the stone plane as decorative lines

A dashed debug overlay (ridge centerlines) is drawn on top in all thick outputs.

## DXF and OpenSCAD

`DXFRenderer` and `OpenSCADRenderer` are stubs raising `NotImplementedError`.

## Related pages

- [[window-geometry]] — WindowGeometry consumed by renderer
- [[planar-graph]] — cycles provide glass hole boundaries
- [[arch-shapes]] — arch arc sweep rules must be correct
