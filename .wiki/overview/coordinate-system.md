---
title: "Coordinate System"
type: "overview"
status: "active"
language: "default"
source_paths:
  - "gothic_tracery/geometry.py"
  - "AGENTS.md"
updated_at: "2026-07-17"
---

# Coordinate System

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

## Arc sweep rules

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): outward bulge. The SVG sweep flag is computed explicitly toward the vertex direction (away from the rosette center), not inferred from angular span alone. This is necessary because the CCW span toward the vertex can fall below 180° for `foil_radius_ratio > ~0.632`.
- **Cusp arcs** (pane cutouts): short way (`long_way=False`).
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Key parameters (build_window)

| Parameter | Default | Effect |
|---|---|---|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Arch base to sill |
| `excess` | 1.0 | Arch shape (1.0=equilateral) |
| `n_subwindows` | 2 | Number of leaf panes (2-3-smooth: 2, 3, 4, 6, 8, 9, 12...; 0 = single pane with cusps) |
| `n_foils` | 3 | Rosette foil count (0 = no rosette) |
| `foil_radius_ratio` | 0.5 | Foil circle radius as fraction of rosette radius (min depends on n, max 1.0) |
| `orientation` | 'standing' | 'standing' or 'lying' |
| `n_cusps` | 3 | Cusps per leaf pane (0 = none) |
| `rosette_type` | 'circle' | 'circle' or 'triangle' |
| `group_factor` | auto | 2 or 3 — preferred grouping at each level |
| `sub_rosette_type` | same as root | Rosette type for intermediate levels |
| `sub_n_foils` | same as root | Foil count for intermediate levels |
