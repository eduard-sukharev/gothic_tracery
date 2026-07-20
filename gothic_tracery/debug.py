"""
Debug visualization support for Gothic window tracery.
Construction geometry recording and types — no circular dependencies.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class DebugPoint:
    name: str
    x: float
    y: float
    color: str


@dataclass
class DebugCircle:
    cx: float
    cy: float
    r: float
    color: str


@dataclass
class DebugLine:
    x1: float
    y1: float
    x2: float
    y2: float
    color: str


@dataclass
class DebugArc:
    sx: float
    sy: float
    ex: float
    ey: float
    cx: float
    cy: float
    color: str


@dataclass
class DebugInfo:
    points: List[DebugPoint] = field(default_factory=list)
    circles: List[DebugCircle] = field(default_factory=list)
    lines: List[DebugLine] = field(default_factory=list)
    arcs: List[DebugArc] = field(default_factory=list)


DEBUG_COLORS = [
    '#D32F2F', '#1976D2', '#388E3C', '#F57C00', '#7B1FA2',
    '#00796B', '#C2185B', '#303F9F', '#689F38', '#E64A19',
    '#5D4037', '#1565C0', '#2E7D32', '#E65100', '#6A1B9A',
]


class DebugRecorder:
    """Side-channel collector for construction geometry debug info.
    All methods are no-ops when active=False."""

    def __init__(self, active=False):
        self.active = active
        self.points = []
        self.circles = []
        self.lines = []
        self.arcs = []
        self._color_map = {}
        self._color_idx = 0

    def point(self, name: str, pt, group: str = 'default'):
        if not self.active:
            return
        color = self._get_color(group)
        self.points.append(DebugPoint(name, pt.x, pt.y, color))

    def circle(self, center, radius: float, group: str = 'default'):
        if not self.active:
            return
        color = self._get_color(group)
        self.circles.append(DebugCircle(center.x, center.y, radius, color))

    def line(self, p1, p2, group: str = 'default'):
        if not self.active:
            return
        color = self._get_color(group)
        self.lines.append(DebugLine(p1.x, p1.y, p2.x, p2.y, color))

    def arc(self, p1, p2, center, group: str = 'default'):
        if not self.active:
            return
        color = self._get_color(group)
        self.arcs.append(DebugArc(p1.x, p1.y, p2.x, p2.y, center.x, center.y, color))

    def to_debug_info(self) -> Optional[DebugInfo]:
        if not self.active:
            return None
        return DebugInfo(points=self.points, circles=self.circles, lines=self.lines, arcs=self.arcs)

    def _get_color(self, group: str) -> str:
        if group not in self._color_map:
            self._color_map[group] = DEBUG_COLORS[self._color_idx % len(DEBUG_COLORS)]
            self._color_idx += 1
        return self._color_map[group]