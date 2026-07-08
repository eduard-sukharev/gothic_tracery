"""
Typed data model for Gothic window geometry.

Recursive tree: a ComposedWindow contains sub-windows (children), each of
which is either another ComposedWindow or a leaf WindowPane.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Union

from .geometry import Point, Arc


@dataclass
class RosetteInstance:
    """A single rosette placed in the window — carries decorative foil
    arcs and the hole boundary for the border-plane evenodd path."""
    center: Point
    radius: float
    arcs: List[Arc]
    hole_curves: 'List["Curve"]'  # forward ref; Curve is in graph.py
    tag: str


@dataclass
class WindowPane:
    """Leaf node — a single lancet pane with cutouts (cusps) under its arch."""
    x_left: float
    x_right: float
    arch: List[Arc]          # pointed arch from base-left to base-right through tip
    arch_outer: List[Arc]    # offset version for border
    cutouts: List[List[Arc]]  # each element is a closed cusp/foil shape
    sill_y: float


@dataclass
class ComposedWindow:
    """Internal node — an enclosing pointed arch, children, optional rosettes."""
    x_left: float
    x_right: float
    outer_arch: List[Arc]
    outer_arch_outer: List[Arc]
    children: List[Union[ComposedWindow, WindowPane]]
    rosette_instances: List[RosetteInstance]
    sub_base: float           # y where sub-window verticals start


WindowSpec = Union[ComposedWindow, WindowPane]


@dataclass
class WindowGeometry:
    """Complete description of a Gothic window's structural geometry.

    Produced by build_window() and consumed by the graph engine and
    renderers.  The root field holds the recursive composition tree;
    the flat convenience fields are kept for backward compatibility.
    """
    width: float
    height: float
    border_width: float
    root: ComposedWindow

    # Convenience — kept for backward-compatible access
    sub_base: float
    outer_arch: List[Arc]
    outer_arch_outer: List[Arc]
    circle_center: Point
    circle_radius: float
    rosette: List[Arc]
    rosette_instances: List[RosetteInstance]
