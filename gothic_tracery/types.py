"""
Typed data model for Gothic window geometry.

Recursive tree: a ComposedWindow contains sub-windows (children), each of
which is either another ComposedWindow or a leaf WindowPane.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Union, Tuple

from .geometry import Point, Arc
from .debug import DebugInfo


@dataclass
class CuspGeometry:
    """Raw trefoil geometry for a 3-cusp pane — used by the thick renderer."""
    Cl: Point    # left cusp circle center
    Ct: Point    # top cusp circle center
    Cr: Point    # right cusp circle center
    cusp_r: float
    mR: Point    # left arch circle center  (= left_arc.center)
    mL: Point    # right arch circle center (= right_arc.center)
    r_arch: float


@dataclass
class RosetteInstance:
    """A single rosette placed in the window — carries decorative foil arcs."""
    center: Point
    radius: float
    arcs: List[Arc]               # interior decorative foil arcs
    tag: str
    boundary_arcs: List[Arc] = field(default_factory=list)  # convex triangle boundary (3 arcs)
    cutout_radius: float = 0.0  # concentric cutout circle radius (0 = none)
    cutout_path: List[Arc] = field(default_factory=list)  # trefoil cutout path arcs
    foil_radius_ratio: float = 0.5  # user-supplied ratio (0-1) for re-generation


@dataclass
class WindowPane:
    """Leaf node — a single lancet pane with cutouts (cusps) under its arch."""
    x_left: float
    x_right: float
    arch: List[Arc]          # pointed arch from base-left to base-right through tip
    cutouts: List[List[Arc]]  # each element is a closed cusp/foil shape
    sill_y: float
    cusp_geometry: Optional[CuspGeometry] = None  # set when n_cusps == 3


@dataclass
class ComposedWindow:
    """Internal node — an enclosing pointed arch, children, optional rosettes."""
    x_left: float
    x_right: float
    outer_arch: List[Arc]
    children: List[Union[ComposedWindow, WindowPane]]
    rosette_instances: List[RosetteInstance]
    sill_y: float = 0.0

    @property
    def arch(self) -> List[Arc]:
        """Convenience alias for rosette-layout compatibility with WindowPane."""
        return self.outer_arch


WindowSpec = Union[ComposedWindow, WindowPane]


@dataclass
class WindowGeometry:
    """Complete description of a Gothic window's structural geometry."""
    width: float
    height: float
    root: ComposedWindow
    outer_arch: List[Arc]
    circle_center: Point
    circle_radius: float
    rosette: List[Arc]
    rosette_instances: List[RosetteInstance]
    excess: float = 1.0
    thickness: float = 0.0
    debug_info: Optional[DebugInfo] = None
