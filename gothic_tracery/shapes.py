"""
Arch shape strategies — each defines how an arch is constructed from base
points and an excess parameter.  The result is a list of Arc segments
forming a continuous path from pL (left base) to pR (right base) through
the arch tip(s).

All coordinates are SVG-native (y increases downward; arch tip has y < 0).
"""

import math
from typing import List, Tuple
from .geometry import Point, Arc, circle_intersection


class ArchShape:
    """Protocol for an arch shape strategy.

    Subclasses implement compute() and compute_offset().
    """

    def compute(self, pL: Point, pR: Point, excess: float) -> List[Arc]:
        """Build the arch from pL to pR.  Returns a list of Arc segments
        that form a continuous path from pL to pR through the arch tip(s).
        """
        raise NotImplementedError

    def compute_offset(self, pL: Point, pR: Point, excess: float,
                       offset: float) -> List[Arc]:
        """Offset the arch by *offset* distance (positive = inward).
        The default calls compute() and adjusts each arc individually.
        """
        raise NotImplementedError

    def rosette_foci(self, arcs: List[Arc]) -> Tuple[Point, Point, float]:
        """Return (focus1, focus2, sum_distance) for ellipse-line-intersection
        rosette centre computation.  Subclasses with a meaningful two-circle
        construction override this; the default returns the first arc's centre
        and the last arc's centre with their radius sum.
        """
        f1 = arcs[0].center
        f2 = arcs[-1].center
        return f1, f2, arcs[0].radius() + arcs[-1].radius()


class PointedArch(ArchShape):
    """Standard equilateral / pointed (lancet) arch built from two circular
    arcs that intersect at the apex.  *excess* = 1.0 gives an equilateral
    arch; > 1.0 gives a pointed (higher) arch; < 1.0 gives a four-centred
    (flatter) arch.
    """

    def compute(self, pL: Point, pR: Point, excess: float) -> List[Arc]:
        span = pL.dist(pR)
        r = excess * span
        d = (excess - 1.0) * span
        mL = Point(pL.x - d, pL.y)
        mR = Point(pR.x + d, pR.y)
        q1, q2 = circle_intersection(mL, r, mR, r)
        tip = q1 if q1.y < q2.y else q2
        return [Arc(pL, mR, tip), Arc(tip, mL, pR)]

    def compute_offset(self, pL: Point, pR: Point, excess: float,
                       offset: float) -> List[Arc]:
        span = pL.dist(pR)
        d = (excess - 1.0) * span
        mL = Point(pL.x - d, pL.y)
        mR = Point(pR.x + d, pR.y)
        r = excess * span - offset
        q1, q2 = circle_intersection(mL, r, mR, r)
        tip = q1 if q1.y < q2.y else q2
        pL_new = Point(pL.x + offset, pL.y)
        pR_new = Point(pR.x - offset, pR.y)
        return [Arc(pL_new, mR, tip), Arc(tip, mL, pR_new)]

    def rosette_foci(self, arcs: List[Arc]) -> Tuple[Point, Point, float]:
        return arcs[1].center, arcs[0].center, arcs[1].radius() + arcs[0].radius()


_POINTED = PointedArch()


def pointed_arch(pL: Point, pR: Point, excess: float) -> Tuple[Arc, Arc]:
    """Backward-compatible wrapper returning (left_arc, right_arc)."""
    return tuple(_POINTED.compute(pL, pR, excess))


def offset_pointed_arch(pL: Point, pR: Point, excess: float,
                         offset: float) -> Tuple[Arc, Arc]:
    """Backward-compatible wrapper returning (left_arc, right_arc)."""
    return tuple(_POINTED.compute_offset(pL, pR, excess, offset))
