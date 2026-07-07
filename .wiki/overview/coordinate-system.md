---
title: "Coordinate System"
type: "overview"
status: "active"
language: "default"
source_paths: ["gothic_tracery/geometry.py", "AGENTS.md"]
updated_at: "2026-07-07"
---

# Coordinate System

SVG-native: y increases downward. Arch base at y=0, tip at y<0 (higher on screen), sill at y>0.

## Arc sweep rules

- **Structural arcs** (outer arch, sub-arches): short way around. `arc_svg()` computes sweep dynamically from angular span.
- **Foil arcs** (rosette cusps): long way (outward bulge). `long_way=True`.
- For equilateral arches (excess=1.0), circle centers coincide with base points. Left arc CCW (sweep=0), right arc CW (sweep=1).

## Key parameters

| Parameter | Default | Effect |
|---|---|---|
| `width` | 4.0 | Window width |
| `height` | 6.0 | Arch base to sill |
| `excess` | 1.0 | Arch shape (1.0=equilateral) |
| `sub_offset` | 0.5 | Sub-arch base lowering |
| `n_subwindows` | 2 | Number of lancets |
| `border_width` | 0.0 | Uniform bar thickness |
