"""
Typed data model for Gothic window geometry.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

from .geometry import Point, Arc


@dataclass
class SubWindowSpec:
    """Describes a single sub-window (lancet) in a multi-lancet arrangement."""
    x_left: float
    x_right: float
    outer: List[Arc]  # arcs from base-left to base-right through tip
    inner: List[Arc]  # offset versions for border


@dataclass
class WindowGeometry:
    """Complete description of a Gothic window's structural geometry.

    Produced by build_window() and consumed by the graph engine and
    renderers.  This replaces the ad-hoc return dict.
    """
    width: float
    height: float
    sub_base: float
    sub_windows: List[SubWindowSpec]
    outer_arch: List[Arc]       # arcs from base-left to base-right through tip
    outer_arch_outer: List[Arc]  # offset version for border
    circle_center: Point
    circle_radius: float
    rosette: List[Arc]          # flattened foil arcs from all instances
    rosette_instances: List[RosetteInstance]  # individual instances for hole generation
    border_width: float
