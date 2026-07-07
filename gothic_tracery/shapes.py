"""
Arch shape strategies — each defines how an arch is constructed from base
points and an excess parameter.  The result is a list of Arc segments
forming a continuous path from pL (left base) to pR (right base) through
the arch tip(s).

All coordinates are SVG-native (y increases downward; arch tip has y < 0).
"""

import math
from typing import List, Tuple
from .geometry import Point, Arc, circle_intersection, offset_pointed_arch as _legacy_offset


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
        # right arc of outer arch → arcs[1]; left arc of sub-arch → arcs[0]
        return arcs[1].center, arcs[0].center, arcs[1].radius() + arcs[0].radius()


class OgeeArch(ArchShape):
    """Ogee (keel) arch: lower portion bulges outward like a pointed arch,
    upper portion curves inward to a sharp apex.  *excess* controls the
    overall pointedness — higher values make a sharper, taller ogee.

    The arch is built from 4 circular arcs (2 per side) with tangent-
    continuous junctions at the inflection points.
    """

    def compute(self, pL: Point, pR: Point, excess: float) -> List[Arc]:
        span = pL.dist(pR)
        hw = span / 2.0
        r_lower = excess * span
        d = (excess - 1.0) * span
        mL = Point(pL.x - d, pL.y)   # left lower centre
        mR = Point(pR.x + d, pR.y)   # right lower centre

        # Apex of the underlying pointed arch
        q1, q2 = circle_intersection(mL, r_lower, mR, r_lower)
        pointed_tip = q1 if q1.y < q2.y else q2

        # Ogee apex: a bit higher and sharper
        tip = Point(0, pointed_tip.y * 1.15 if excess > 1.0 else pointed_tip.y * 0.85)

        # Inflection points at ~55 % of the arch height
        inf_y = tip.y * 0.55

        # Left inflection: on the lower arc through mL at height inf_y
        # pL angle around mL
        a_pL = math.atan2(pL.y - mL.y, pL.x - mL.x)
        a_inf = math.asin(max(-1.0, min(1.0, (inf_y - mL.y) / r_lower)))
        # Choose the arc direction that goes from pL upward (toward tip)
        if a_inf < a_pL:
            a_inf = math.pi - a_inf
        inf_L = Point(mL.x + r_lower * math.cos(a_inf),
                      mL.y + r_lower * math.sin(a_inf))

        # Right inflection: mirror
        a_pR = math.atan2(pR.y - mR.y, pR.x - mR.x)
        a_inf_r = math.asin(max(-1.0, min(1.0, (inf_y - mR.y) / r_lower)))
        if a_inf_r > a_pR:
            a_inf_r = math.pi - a_inf_r
        inf_R = Point(mR.x + r_lower * math.cos(a_inf_r),
                      mR.y + r_lower * math.sin(a_inf_r))

        # Upper centres: on the line from lower centre through inflection,
        # extended past inflection, so that the upper arc passes through tip
        def _upper_centre(lower_c, inf, tip_pt):
            dx_i = inf.x - lower_c.x
            dy_i = inf.y - lower_c.y
            d_i = math.hypot(dx_i, dy_i)
            if d_i < 1e-12:
                return inf
            ux, uy = dx_i / d_i, dy_i / d_i
            # O = inf + u * s,  O.dist(tip) = O.dist(inf) = s
            # (inf + u*s - tip).² = s²
            dtx = inf.x - tip_pt.x
            dty = inf.y - tip_pt.y
            dot = dtx * ux + dty * uy
            if abs(dot) < 1e-12:
                s = 1.0
            else:
                s = -(dtx * dtx + dty * dty) / (2.0 * dot)
            return Point(inf.x + ux * s, inf.y + uy * s)

        O_L = _upper_centre(mL, inf_L, tip)
        O_R = _upper_centre(mR, inf_R, tip)

        return [
            Arc(pL, mL, inf_L),       # left lower (bulge outward)
            Arc(inf_L, O_L, tip),     # left upper (curve inward)
            Arc(tip, O_R, inf_R),     # right upper
            Arc(inf_R, mR, pR),       # right lower
        ]

    def compute_offset(self, pL: Point, pR: Point, excess: float,
                       offset: float) -> List[Arc]:
        # For offset, adjust each arc's radius by -offset
        arches = self.compute(pL, pR, excess)
        result = []
        for arc in arches:
            r = arc.radius() - offset
            if r < 0.01:
                r = 0.01
            a1 = math.atan2(arc.start.y - arc.center.y,
                            arc.start.x - arc.center.x)
            a2 = math.atan2(arc.end.y - arc.center.y,
                            arc.end.x - arc.center.x)
            result.append(Arc(
                Point(arc.center.x + r * math.cos(a1),
                      arc.center.y + r * math.sin(a1)),
                arc.center,
                Point(arc.center.x + r * math.cos(a2),
                      arc.center.y + r * math.sin(a2)),
            ))
        return result

    def rosette_foci(self, arcs: List[Arc]) -> Tuple[Point, Point, float]:
        # Use the outermost arcs (first and last)
        return arcs[-1].center, arcs[0].center, arcs[-1].radius() + arcs[0].radius()


# ── Convenience instances & backward-compat wrappers ──────────────────────

_POINTED = PointedArch()


def pointed_arch(pL: Point, pR: Point, excess: float) -> Tuple[Arc, Arc]:
    """Backward-compatible wrapper returning (left_arc, right_arc)."""
    return tuple(_POINTED.compute(pL, pR, excess))


def offset_pointed_arch(pL: Point, pR: Point, excess: float,
                         offset: float) -> Tuple[Arc, Arc]:
    """Backward-compatible wrapper returning (left_arc, right_arc)."""
    return tuple(_POINTED.compute_offset(pL, pR, excess, offset))
