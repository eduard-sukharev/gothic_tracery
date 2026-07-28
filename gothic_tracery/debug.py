"""
Debug visualization support for Gothic window tracery.
Construction geometry recording and types — no circular dependencies.
"""

import enum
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


class DebugRole(enum.Enum):
    """Semantic roles for debug geometry groups — each gets a fixed color."""

    CENTER_LINE    = 'center_line'
    OUTER_OFFSET   = 'outer_offset'
    INNER_OFFSET   = 'inner_offset'
    ARCH           = 'arch'
    CUSP           = 'cusp'
    ROSETTE        = 'rosette'
    ROSETTE_LAYOUT = 'rosette_layout'
    LOWERED_PANE   = 'lowered_pane'
    LEAF_PANE      = 'leaf_pane'


ROLE_COLORS = {
    DebugRole.CENTER_LINE:    '#D32F2F',   # red
    DebugRole.OUTER_OFFSET:   '#388E3C',   # green
    DebugRole.INNER_OFFSET:   '#1976D2',   # blue
    DebugRole.ARCH:           '#F57C00',   # orange
    DebugRole.CUSP:           '#7B1FA2',   # purple
    DebugRole.ROSETTE:        '#00796B',   # teal
    DebugRole.ROSETTE_LAYOUT: '#C2185B',   # pink
    DebugRole.LOWERED_PANE:   '#303F9F',   # indigo
    DebugRole.LEAF_PANE:      '#689F38',   # olive
}

# Exact group name → semantic role
_GROUP_ROLE_MAP = {
    'center_line':    DebugRole.CENTER_LINE,
    'outer_offset':   DebugRole.OUTER_OFFSET,
    'inner_offset':   DebugRole.INNER_OFFSET,
    'arch':           DebugRole.ARCH,
    'outer_arch':     DebugRole.ARCH,
    'cusps':          DebugRole.CUSP,
    'rosette':        DebugRole.ROSETTE,
    'rosette_layout': DebugRole.ROSETTE_LAYOUT,
    'pane_arch_lower': DebugRole.LOWERED_PANE,
    'convex_triangle': DebugRole.ROSETTE,
}

# Prefix-based rules for dynamic group names (more specific first)
_GROUP_ROLE_PREFIXES = [
    ('outer_arch_l',     DebugRole.ARCH),
    ('lowered_arch_l',   DebugRole.LOWERED_PANE),
    ('cusps_',           DebugRole.CUSP),
    ('leaf_',            DebugRole.LEAF_PANE),
    ('rosette_',         DebugRole.ROSETTE),
    ('convex_triangle_', DebugRole.ROSETTE),
]

_DEFAULT_ROLE = DebugRole.ARCH


def _resolve_role(group: str) -> DebugRole:
    """Map a group name string to its semantic DebugRole."""
    role = _GROUP_ROLE_MAP.get(group)
    if role is not None:
        return role
    for prefix, role in _GROUP_ROLE_PREFIXES:
        if group.startswith(prefix):
            return role
    return _DEFAULT_ROLE


class DebugRecorder:
    """Side-channel collector for construction geometry debug info.
    All methods are no-ops when active=False."""

    def __init__(self, active=False):
        self.active = active
        self.points = []
        self.circles = []
        self.lines = []
        self.arcs = []
        self._color_cache = {}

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
        if group not in self._color_cache:
            self._color_cache[group] = ROLE_COLORS[_resolve_role(group)]
        return self._color_cache[group]
