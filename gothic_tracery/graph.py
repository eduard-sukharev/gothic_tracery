"""
Planar graph engine: takes window metadata, computes glass hole cycles
for the evenodd border-plane rendering.
"""

import math
from dataclasses import dataclass
from typing import Optional, List, Union

from .geometry import Point, Arc
from .types import WindowGeometry, ComposedWindow, WindowPane


@dataclass
class Curve:
    """A parametric curve segment — line segment or circular arc."""
    p1: Point
    p2: Point
    center: Optional[Point] = None  # None → line, Point → circular arc

    def reverse(self) -> 'Curve':
        return Curve(self.p2, self.p1, self.center)

    def offset(self, d: float) -> 'Curve':
        if self.center is None:
            dx = self.p2.x - self.p1.x
            dy = self.p2.y - self.p1.y
            ln = math.hypot(dx, dy)
            if ln < 1e-12:
                return Curve(self.p1, self.p2)
            nx = -dy / ln * d
            ny = dx / ln * d
            return Curve(
                Point(self.p1.x + nx, self.p1.y + ny),
                Point(self.p2.x + nx, self.p2.y + ny),
            )
        r = self.p1.dist(self.center)
        r_new = r + d
        a1 = math.atan2(self.p1.y - self.center.y, self.p1.x - self.center.x)
        a2 = math.atan2(self.p2.y - self.center.y, self.p2.x - self.center.x)
        return Curve(
            Point(self.center.x + r_new * math.cos(a1), self.center.y + r_new * math.sin(a1)),
            Point(self.center.x + r_new * math.cos(a2), self.center.y + r_new * math.sin(a2)),
            self.center,
        )

    def to_arc(self) -> Optional[Arc]:
        if self.center is None:
            return None
        return Arc(self.p1, self.center, self.p2)

    @staticmethod
    def from_arc(arc: Arc) -> 'Curve':
        return Curve(arc.start, arc.end, arc.center)

    @staticmethod
    def from_line(p1: Point, p2: Point) -> 'Curve':
        return Curve(p1, p2)

    def evaluate(self, t: float) -> Point:
        if self.center is None:
            return Point(
                self.p1.x + t * (self.p2.x - self.p1.x),
                self.p1.y + t * (self.p2.y - self.p1.y),
            )
        r = self.p1.dist(self.center)
        a1 = math.atan2(self.p1.y - self.center.y, self.p1.x - self.center.x)
        a2 = math.atan2(self.p2.y - self.center.y, self.p2.x - self.center.x)
        span = (a2 - a1) % (2 * math.pi)
        if span > math.pi:
            a2 = a1 - (2 * math.pi - span)
        a = a1 + t * ((a2 - a1) % (2 * math.pi))
        return Point(
            self.center.x + r * math.cos(a),
            self.center.y + r * math.sin(a),
        )

    def approximate(self, n: int = 20) -> List[Point]:
        return [self.evaluate(i / n) for i in range(n + 1)]


@dataclass
class Ridge:
    """A centerline curve with left/right offset distances."""
    curve: Curve
    left_offset: float
    right_offset: float
    tag: str


@dataclass
class Cycle:
    """A closed ring of curve segments forming a face boundary.
    Oriented CW (negative area) for holes."""
    edges: List[Curve]
    tag: str          # 'glass_boundary', 'stone_backfill'
    area: float       # Signed area (negative = CW = hole)


def _signed_area(curves: List[Curve]) -> float:
    """Shoelace formula on approximated curves."""
    pts = []
    for c in curves:
        segs = c.approximate(10)
        pts.extend(segs[:-1])
    area = 0.0
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        area += pts[i].x * pts[j].y - pts[j].x * pts[i].y
    return area / 2.0


# ─── PlanarGraph ──────────────────────────────────────────────────────────

class PlanarGraph:
    """
    Takes window metadata + border_width, computes glass holes
    (sub-windows, rosette, fillets) and returns them as Cycle objects.
    """

    def __init__(self):
        self.ridges: List[Ridge] = []

    def add_ridges(self, ridges: List[Ridge]) -> None:
        self.ridges = ridges

    def add_ridge(self, curve: Curve, left_offset: float, right_offset: float, tag: str) -> None:
        self.ridges.append(Ridge(curve, left_offset, right_offset, tag))

    def solve(self, metadata: dict, params: dict) -> List[Cycle]:
        bw = params.get('border_width', 0)
        if bw <= 0:
            return []

        win = metadata.get('window')
        if win is None:
            return []

        cycles: List[Cycle] = []
        self._collect_holes(win.root, win, bw, cycles)
        return cycles

    def _collect_holes(self, node: Union[ComposedWindow, WindowPane],
                       win: WindowGeometry, bw: float,
                       cycles: List[Cycle]) -> None:
        if isinstance(node, ComposedWindow):
            self._collect_composed_holes(node, win, bw, cycles)
        elif isinstance(node, WindowPane):
            self._collect_pane_holes(node, bw, cycles)

    def _collect_composed_holes(self, node: ComposedWindow,
                                 win: WindowGeometry, bw: float,
                                 cycles: List[Cycle]) -> None:
        # Rosette holes
        for inst in node.rosette_instances:
            area = abs(_signed_area(inst.hole_curves))
            cycles.append(Cycle(inst.hole_curves, 'glass_hole', -area))

        # Recurse into children
        for child in node.children:
            self._collect_holes(child, win, bw, cycles)

    def _collect_pane_holes(self, pane: WindowPane, bw: float,
                             cycles: List[Cycle]) -> None:
        """Build glass hole for a WindowPane (cusps are decorative strokes only)."""
        arcs = pane.arch_outer
        pL = arcs[0].start
        pR = arcs[-1].end
        sill_y = pane.sill_y

        curves = [Curve.from_arc(a) for a in arcs]
        curves.append(Curve.from_line(pR, Point(pR.x, sill_y)))
        curves.append(Curve.from_line(Point(pR.x, sill_y), Point(pL.x, sill_y)))
        area = _signed_area(curves)
        cycles.append(Cycle(curves, 'glass_hole', area))
