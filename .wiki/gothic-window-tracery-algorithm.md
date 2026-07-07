# Procedural Generation of Gothic Window Tracery

## Overview
This document summarizes the algorithmic approach from "Generative Parametric Design of Gothic Window Tracery" by Sven Havemann and Dieter W. Fellner (VAST 2004). The paper presents a formalization of Gothic window construction using the Generative Modeling Language (GML).

---

## Core Geometric Primitives

### Basic Elements
- **Circles** and **straight lines** only
- Operations: **intersection**, **offsetting**, **extrusion**
- Based on historical compass-and-ruler construction

### Pointed Arch (Fundamental Building Block)
Construction based on intersection of two circles:
- Two vertical line segments define the arch basis points: `pL` (left), `pR` (right)
- Circle midpoints `mL`, `mR` lie on horizontal line through `pL`, `pR`
- Both circles have same radius `r = dist(pL, mR) = dist(pR, mL)`

**Excess Parameter** (key high-level parameter):
```
excess = r / dist(pL, pR)
```
- `excess = 1.0` → equilateral arch (standard pointed arch)
- `excess > 1.0` → pointed arch (sharper)
- `excess < 1.0` → four-centered arch (flatter)
- `excess = 0.5` → round arch (extreme case)

---

## Prototype Window Structure

### High-Level Parameters
1. **Base points**: `pL`, `pR` (arch basis)
2. **Height**: vertical segment height of lower window part
3. **Excess**: arch shape parameter (shared by outer and sub-arches)
4. **Vertical offset**: distance between outer and inner arch basis points (creates space for couronnement)
5. **Outer border thickness**
6. **Inner border thickness**

### Components (8 polygons generated in order)
1. **Main outer arch**
2. **Left sub-arch**
3. **Right sub-arch**
4. **Central circle** (rosette container)
5. **4 fillets** (transition regions between arches and circle)

---

## Rosette Construction

### Circular Rosette (Simple Circle)
Find circle touching outer arch and two inner arches:
- Locus of points equidistant to two circles = **ellipse**
- Foci: midpoints of outer circle (`mR`) and inner circle (`mLR`)
- Ellipse constant sum: `rR + rLR`
- Rosette midpoint `mC` = intersection of this ellipse with vertical symmetry axis
- Computed via: intersect unit circle with affinely transformed line

### Multi-Foil Rosettes (Trefoil, Quadrefoil, etc.)
**Round foils** (Fig. 9):
```
n = number of foils
α = 2π / n
r = sin(α/2) / (1 + sin(α/2))  [in unit circle]
```
- Tangent from center to foil circle defines arc endpoints
- Arc rotated and copied `n` times

**Pointed foils** (Fig. 10):
- Displace midpoints `m', m''` along lines from foil center to arc endpoints
- Displacement amount controls pointedness (relative to original radius)
- New arcs defined by endpoints and intersection point

**Lying vs Standing** (Fig. 8): rotation offset of π/n

---

## Offset Curves

### Uniform Border Width (current implementation)
A single `border_width` parameter controls all borders uniformly:
- **Interior elements** (sub-arches, rosette): inset inward from prototype positions
- **Main arch**: outset outward (expanded) — the only element that grows outward
- **Mullions**: each prototype centerline becomes a bar of width `2 × border_width`

### Two Offset Parameters (original paper)
1. **Interior offset**: between adjacent regions
2. **Outer offset**: ensemble to outer pointed arch

### Properties
- Offset of circular arc = circular arc (same midpoint, radius ± offset)
- Offset of pointed arch **changes excess** but **keeps circle midpoints constant**
- At corners: compute intersection of offset circles
- Simple scaling insufficient for offset curves

### Stable Offset (extrudestable)
- Based on **straight line skeleton** (related to medial axis)
- Handles self-intersections in sharp corners
- Supports multiple simultaneous extrusions (profile = array of dx, dy, mode)

---

## Profiles (3D Appearance)

### Profile Definition
- 2D polygon composed of line and circle segments
- Swept along region border curves
- Profile plane **orthogonal to tangent** of curve

### Corner Handling
- Locally symmetric: sweep continues on **bisector plane**
- General case: follows **medial axis** of curve parts

### Implementation
```
extrudestable operator takes array of (dx, dy, mode) triplets
```
- `dx`: horizontal shrink offset
- `dy`: vertical push distance
- `mode`: vertex types and edge sharpness

---

## GML Implementation Details

### Language Characteristics
- Stack-based, interpreted (like PostScript)
- Named registers: `!q` (set), `:q` (get)
- Functions = executable arrays `{ ... }`
- Dictionary stack for name lookup (style system)

### Key Operators
| Operator | Purpose |
|----------|---------|
| `intersect_circles` | Circle-circle intersection |
| `intersect_line_ellipse` | Line-ellipse intersection (rosette center) |
| `line_2pt` | Compute midpoint from two points and excess |
| `move_2pt` | Move point toward another by distance |
| `circleseg` | Polygonize circular arc |
| `poly2doubleface` | Create double-sided face from polygon |
| `extrude` / `extrudestable` | Sweep profile along face |
| `killFmakeRH` | Make ring hole (Euler operator) |
| `mate` | Halfedge navigation |

### Pointed Arch Function (compute-arcs)
```
{ !nrml !offset !excess !pR !pL
  :pR :pL :excess line_2pt !mR
  :pL :pR :excess line_2pt !mL
  :pR :mR dist :offset sub !r
  :mL :r :mR :r :nrml intersect_circles pop !q
  [ :q :mL :pL ]
  [ :pR :pL :offset move_2pt :mR :q ]
} /compute-arcs exch def
```

### Mesh Creation
```
nrml 4 1 circleseg exch
nrml 4 1 circleseg arrayappend
[ bL dup bR dup ] arrayappend
5 poly2doubleface (0.0,1.0,5) extrude
```
- Mode 5: sharp edges, crease vertices, single corner from repeated points
- Combined BRep (CBRep): edges have sharp/smooth flags
- Sharp faces = polygonal or BSpline borders
- Smooth faces = Catmull-Clark subdivision surfaces

### Window in Wall
- Negative extrusion creates inverted arch (backface CW)
- `killFmakeRH` makes backface a ring of wall front face
- Ring trims hole in wall face

---

## Style System

### gothic-window
Generates 8 polygons on stack (fixed order):
1. Main arch
2. Left sub-arch
3. Right sub-arch
4. Circle
5-8. Four fillets

### gothic-window-style
```
{ !eBack !eWall
  gothic-window
  style-arch !eArch
  :eWall
  style-circle
  :eArch :eBack
  2 { :eArch :eBack style-sub-arch } repeat
  4 { :eArch :eBack style-fillet } repeat
} /gothic-window-styles exch def
```

### Style Dictionary
Each style defines 4 functions:
- `style-arch`: inserts main arch into wall, returns halfedge
- `style-circle`: inserts rosette into main arch face
- `style-sub-arch`: inserts sub-arches
- `style-fillet`: inserts fillets

**Usage:**
```
My-Simple-Style begin
  (-1,0,2) (1,0,2) 4.0 1.25 (0,-1,0) 0.2 0.1 0.05 gothic-window-style
end
```

### Recursive Styles
Sub-arches can use same style as outer arch → recursive refinement
Example: 3-level recursion in Fig. 20h

---

## Complete Parameter Summary

### Window Geometry
| Parameter | Type | Description |
|-----------|------|-------------|
| `pL`, `pR` | 3D points | Arch basis points |
| `height` | float | Lower vertical segment height |
| `excess` | float | Arch shape (1.0 = equilateral) |
| `normal` | 3D vector | Construction plane normal |
| `subOffset` | float | Vertical offset of sub-arches |
| `outerBorder` | float | Offset from outer arch |
| `innerBorder` | float | Interior offset between regions |

### Rosette Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `numFoils` | int | Number of foils (3, 4, 5, 6...) |
| `foilType` | enum | round / pointed |
| `orientation` | enum | lying / standing |
| `pointedness` | float | Displacement ratio for pointed foils |

### Profile Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `profile` | array | Array of (dx, dy, mode) triplets |
| `wallThickness` | float | Extrusion depth |

---

## Implementation Roadmap

### Phase 1: Core Geometry
1. [x] Pointed arch construction (circle intersection)
2. [x] Ellipse-line intersection (rosette center)
3. [x] Multi-foil rosette generation (round + pointed)
4. [ ] Offset curve computation (with straight line skeleton)

### Phase 2: Window Assembly
1. [x] Prototype window polygon generation (8 regions)
2. [ ] Profile sweeping (extrudestable)
3. [ ] Combined BRep mesh with sharp/smooth edges
4. [ ] Ring/hole creation for wall insertion

### Phase 3: Style System
1. [ ] Style dictionary mechanism
2. [ ] 4 style functions (arch, circle, sub-arch, fillet)
3. [ ] Recursive style application

### Phase 4: Advanced Features
1. [ ] Parameter validation
2. [ ] Interactive parameter exploration
3. [ ] Export to standard mesh formats (OBJ, STL)
4. [ ] Reconstruction from reference images

---

## References
- Havemann, S., Fellner, D.W. (2004). *Generative Parametric Design of Gothic Window Tracery*. VAST 2004.
- GML Homepage: http://www.generative-modeling.org
- Combined BRep: Havemann, Fellner (2002). *A versatile 3D model representation for cultural reconstruction*.
- Straight line skeleton: Eppstein, Erickson (1999). *Raising roofs, crashing cycles, and playing pool*.

---

## SVG Implementation (Python)

A Python SVG generator implements the core 2D geometry from the paper, refactored into a modular package.

### Files
- `gothic_tracery/` — Package (10 modules, ~1000 lines total)
- `gothic_window_*.svg` — Generated SVG outputs (13 variants)

### Architecture
```
styles.py (assembly)
  → geometry.py / shapes.py (arch geometry)
  → rosettes.py (foil generation)
  → types.py (data model)
  → graph.py (PlanarGraph hole engine)
  → renderers.py (SVG output)
```

See `.wiki/concepts/three-layer-architecture.md` for the full breakdown.

### Key Implementation Details

Geometry primitives in `gothic_tracery/geometry.py`:

**Pointed Arch** — now via `PointedArch` in `gothic_tracery/shapes.py`:
- Midpoint offset: `d = (excess - 1) * span`
- Left arc uses `mR` as center, right arc uses `mL` as center
- Returns `List[Arc]` (not tuple) to support compound shapes like OgeeArch (4 arcs)

**Rosette Center** (`ellipse_line_intersection`):
- Ellipse foci at outer arch right arc center and rightmost sub-arch left arc center
- These are the arcs that face the center of the window
- Constant sum: `rR + rLR`
- Intersect vertical symmetry axis, pick higher (lower y) point
- Vertical line must extend ±1000 units beyond ellipse center

**Multi-Foil Rosettes** — via `MultiFoilRosette` in `gothic_tracery/rosettes.py`:
- Round foils: `r_foil = sin(α/2) / (1 + sin(α/2)) * radius`
- Pointed foils: displace midpoints by `pointedness` ratio
- Lying vs standing: different rotation offsets

**SVG Rendering** — `SVGRenderer` in `gothic_tracery/renderers.py`:
- Thin mode (bw=0): stroke-only output
- Thick mode (bw>0): single `<path>` with `fill-rule="evenodd"` — outer boundary minus glass holes
- Sweep direction computed dynamically from CW angular span
- ViewBox from actual bounding box: `min_x = -hw - margin`, `min_y = tip_y - margin`

### Generated Examples
| File | Sub-windows | Arch | Rosette | Feature |
|------|-------------|------|---------|---------|
| `gothic_window_simple.svg` | 2 | Pointed | none | Fig 5a style |
| `gothic_window_trefoil.svg` | 2 | Pointed | 3 round standing | Classic trefoil |
| `gothic_window_quadrefoil.svg` | 2 | Pointed | 4 round standing | Quadrefoil |
| `gothic_window_lying_quadrefoil.svg` | 2 | Pointed | 4 round lying | Rotated quadrefoil |
| `gothic_window_thick_*.svg` | 2 | Pointed | varies | With border_width=0.12 |
| `gothic_window_ogee_trefoil.svg` | 2 | Ogee | 3 round | Ogee arch variant |
| `gothic_window_triple_lancet.svg` | 3 | Pointed | none | 3 sub-windows |
| `gothic_window_quad_lancet.svg` | 4 | Pointed | none | 4 sub-windows |
| `gothic_window_thick_triple_trefoil.svg` | 3 | Pointed | 3 per sub-window | Per-sub-window rosettes |

### Running
```bash
python3 -m gothic_tracery.cli
```

## Code Size Reference
- Complete GML code for all examples, styles, and library: **~27 KB**
- Most complex window (3-level recursion): **< 2 seconds** on modern hardware
- Python SVG implementation: **~1000 lines** across 10 modules
