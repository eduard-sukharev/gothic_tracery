---
title: "Coordinate System"
type: "overview"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/geometry.py"
  - "AGENTS.md"
updated_at: "2026-07-09"
---

# Coordinate System

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

## Arc sweep rules

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): long way (outward bulge). `long_way=True`.
- **Cusp arcs** (pane cutouts): short way (`long_way=False`).
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Key parameters (build_window)

| Parameter | Default | Effect |
|---|---|---|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Arch base to sill |
| `excess` | 1.0 | Arch shape (1.0=equilateral) |
| `n_subwindows` | 2 | Number of lancets (0 = single pane with cusps) |
| `n_foils` | 3 | Rosette foil count (0 = no rosette) |
| `foil_type` | 'round' | 'round' or 'pointed' |
| `orientation` | 'standing' | 'standing' or 'lying' |
| `n_cusps` | 3 | Cusps per leaf pane (0 = none) |
| `rosette_type` | 'circle' | 'circle' or 'triangle' |
