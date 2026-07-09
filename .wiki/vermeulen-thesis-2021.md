---
title: "Vermeulen Thesis 2021 — Module-Based PCG"
type: "reference"
status: "active"
language: "default"
source_paths:
  - "thesis_Procedural_generation_of_man-made_objects.pdf"
updated_at: "2026-07-09"
---

# Procedural Generation of Man-Made Objects: Gothic Window Traceries

## Overview

This document summarizes the approach from the 2021 master's thesis *"Procedural generation of man-made objects: a case study in Gothic window traceries"* by R.V. Vermeulen (Utrecht University). The thesis proposes a **module-based PCG approach** for ornamental man-made objects, with a Gothic window tracery system as a case study.

**Key difference from Havemann & Fellner (2004):** This work focuses on *procedural content generation* (variety, realism, evaluation) rather than parametric modeling. The system generates 2D sketches first, then extrudes to 3D — whereas our Python/SVG implementation only does 2D geometry.

---

## Chapter 3: General Approach — Module-Based PCG

### Core Idea

Man-made objects that are stylistically similar can be generated using uniform algorithms because design elements reoccur across unique designs. The thesis links these **reoccurring design elements** to **reoccurring pieces of code** called **modules**.

A module may represent:
- An algorithm that fills a 2D space
- An algorithm that creates symmetry or repetition
- A specific shape conforming to requirements
- A non-geometric task (analyzing geometry, making design decisions)

### System Structure

```
Starting Module (the object being generated)
  → calls sub-modules (sub-elements or tasks)
    → calls further sub-modules
      → ... until all modules return
```

A system is non-deterministic if one or more modules are non-deterministic. Modules call other modules in a non-deterministic manner, creating a non-deterministic design process.

### Control (Section 3.2)

- Manual module creation gives the developer control over output quality
- Modules map to real-world design steps, making the system understandable to non-technical users
- Modules can be replaced with externally created content

### Variation (Section 3.3)

Two types of variation:

1. **Continuous variation** — random numbers for exact values (dimensions, positions, angles, ratios) within predetermined ranges. Produces many unique values but limited structural variation.

2. **Discrete variation** — random choice between a limited number of alternative solutions (different modules, different algorithms). Produces structural variation but each option needs individual implementation.

A successful system uses both types.

### Module Design Rules (Section 3.4)

In order of importance:

1. **Each module must be reliable** — ensures complex interdependent systems remain manageable
2. **Each module must fulfill a complete, meaningful task** — accurately resembles human design process, makes system easier to understand/maintain
3. **Each module must be as flexible as viable** — minimizes duplicates, maximizes reusability

**Key guideline:** If an existing module is correct, create a new module instead of modifying it. Changes to a module may break dependent modules.

### Module Order (Section 3.5)

Four approaches to fitting outputs of two modules A and B within a parent module C:

| Approach | Description |
|----------|-------------|
| C determines dependent variables, A and B fit to C | Most controlled |
| A is independent, C extracts variables, B fits to A | Sequential |
| B is independent, C extracts variables, A fits to B | Sequential (reversed) |
| A and B are independent, C regenerates until they fit | Expensive, use sparingly |

Multiple approaches can be combined. Implementing multiple versions of C (representing different approaches) maximizes variety.

### Module Parameters (Section 3.6)

All communication between modules happens through a **global data structure** mapping label sets to parameter values. Entries describe:
- General attributes (style, material)
- Previously made design decisions

Parameters can be set in advance by the user, making the system deterministic (useful for debugging).

### Context Tree (Section 3.7)

Each path in the dependency tree is identified by a **unique context string** (module name + additional data). The complete collection of all parameter values for all module executions forms the **context tree** — a complete alternative representation of the generated content.

**Uses:**
- Debugging: reconstruct bugs deterministically
- Machine learning input: reflects design choices rather than raw geometry
- Reproducibility: same context tree as input produces identical output

---

## Chapter 4: System — Gothic Window Tracery Generator

### Architecture (Section 4.1)

```
Start Module (Gothic Window)
  → Sets global parameters, generates outer 2D shape
  → Calls Layered Frame module
    For each layer (most global → most local):
      1. Generate a sketch for all input polygons
      2. Create 3D geometry for each face using cross-section piece
      3. Create inner boundary polygons (offset by cross-section) for next iteration
```

### Sketches (Section 4.2)

A **sketch** is a 2D simplification of a more complex design — the geometry a human viewer perceives, even if not directly represented in the data.

**Key insight:** Gothic windows have multiple **layered 2D sketches** distinguished by differing cross-section shapes of the bars. Inner parts of bars forming a global sketch seamlessly split into bars with smaller cross-sections tracing local sketches contained within faces of the global sketch.

The sketch system uses a **split grammar** variant: each input shape has predefined configurations of output shapes that fit into and completely fill the input shape. Each configuration is implemented as an individual module.

### Shape Types (Section 4.3)

The system defines these shapes (see thesis Fig. 4):

| Shape | Description | Subdividable? |
|-------|-------------|---------------|
| `window` | Complete window (arch + base) | Yes — 6 subtypes |
| `arch` | Rounded or pointed arch (2 circle parts) | No (sub-shape of window) |
| `base` | Topless rectangle | No (sub-shape of window) |
| `circle` | Circle | Yes → lobe_polygon |
| `convex_curved_polygon` | Convex polygon, all edges outwardly curved | Yes → lancet_polygon or complex_polygon |
| `lobe_polygon` | Flower-like motif with round petals (foils) | Yes → cusps or nothing |
| `lobe` | Individual round petal | No (sub-shape of lobe_polygon) |
| `lancet_polygon` | Flower-like motif with pointed petals | Yes → cusps or nothing |
| `lancet` | Individual pointed petal | No (sub-shape of lancet_polygon) |
| `dagger` | Tail + lancet or lobe | Yes → lancet module or nothing |
| `tail` | Sub-shape of dagger | No |
| `cusp` | Thorn-shaped element | No |
| `complex_polygon` | Complex polygon (3 cusps per edge) | No |
| `complex_arch` | Complex arch | No |
| `raster_face` | Diamond-shaped face from raster pattern | Yes → circle or lobe_polygon |
| `rest` | Catch-all for undivided shapes | No |

### Window Sketch Subtypes (Section 4.3)

The window module determines `base_n` (number of vertical divisions) and selects one of six subtypes:

1. **No subwindows** — returns input or adds cusps to arch via lancet module
2. **Two subwindows** — arches adjacent to input arch; space decorated with: third sub-arch (dagger), largest circle (high-Gothic style), Reuleaux triangle, curved diamond, or lobe/lancet polygon
3. **Three subwindows** — similar to type 2; decoration: two maximally sized circles
4. **Raster pattern** — circles moved horizontally in steps; diamond faces (raster_face) filled with circles or lobe_polygons. Preferred for 5 or 7 subwindows
5. **Subwindows below arch** — arch transformed into Reuleaux triangle edges; sub-arches touch bottom edge
6. **Decoration-first** — circle, lobe_polygon, or three circles placed highest possible; sub-arches placed below. Only module that handles non-arch tops

### Rosette Parameters (from thesis)

| Parameter | Values | Description |
|-----------|--------|-------------|
| `circle_n` | 3–8 | Number of lobes, depends on radius + random |
| `point_up` | true/false | Whether motif has single highest point (prob 7/8) |
| `rosette_dr` | 2 or 1 + 2/3 | Distance between neighboring lobe centers / lobe radius. 2 = touching, 1+2/3 = overlapping by 1/3 radius |
| `shape_n` | 3 or 4 | Number of petals for placed motifs |

### Layered Frame Algorithm (Section 4.4)

The layered frame combines sketches into a complete window:

1. **Determine number of layers:** `2 × log(base_n)` + optional layers for non-dividing subwindows and cusps
2. **Select cross-section vector:** one 2D shape per layer, each describing part of the left half of the most global cross-section. Last shape = smallest cross-section
3. **Process each layer** (most global first):
   - Generate sketch for all input polygons
   - Create 3D geometry for each face using the cross-section piece
   - Create inner boundary polygons (offset by cross-section) for next iteration

**Cross-section handling:** Each inner edge is defined twice (once in each direction due to CCW face definition). The cross-section geometry is mirrored along the y-axis, so only the left half needs to be specified. The x-values of the cross-section correspond to the normal of counter-clockwise edges (straight edges: translate by normal × x-value; circle arcs: add x-value to radius).

### Mesh Generation (Section 4.5)

3D geometry is defined as quads with surface defined by edge interpolation. No adjacency data stored — edges geometrically near each other are merged.

**Discretization:** Each patch is discretized into a quad-mesh. Vertices along edges are parameterized by `t` (0 = start, 1 = end). For straight edges: `t = distance / length`. For circular edges: `t = angle difference / total angle`. Inner vertices use linear interpolation of offset vectors from opposing edges.

**Stitching:** Adjacent patches are found by comparing edge alignment. Vertices are ordered by position on the exact edge and merged if too close.

### Implementation Details

- Language: C++ for Windows 10
- Libraries: GLFW 3 (visualization), Eigen (matrix calculations)
- No external dependencies for the core generation logic

---

## Key Differences from Our Implementation

| Aspect | Vermeulen Thesis | Our Python/SVG |
|--------|-----------------|----------------|
| Output | 3D mesh (C++, OpenGL) | 2D SVG (Python, stdlib) |
| Approach | Module-based PCG system | Direct parametric geometry |
| Shapes | 16 shape types with split grammar | 1 window type, 2 sub-arches, 1 rosette |
| Variation | Non-deterministic module selection | Fixed parameters per call |
| Borders | Layered frame with cross-sections | Offset curves (outer_border, inner_border) |
| Rosette | lobe_polygon with cusps on circle-parts | Multi-foil with round/pointed foils |
| Evaluation | User study (quality + variety) | None |

---

## References

- Vermeulen, R.V. (2021). *Procedural generation of man-made objects: a case study in Gothic window traceries*. Master's thesis, Utrecht University.
- Takayama, K. (2010). *Procedural Generation of Ornamental Patterns for Game Environments*. Master's thesis, Utrecht University. (Source of the "motif" concept used in the thesis)
