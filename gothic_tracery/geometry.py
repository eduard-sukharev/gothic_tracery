"""
Geometry primitives for Gothic window tracery.
Pure math, no I/O or rendering concerns.
"""

import math
from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class Point:
    x: float
    y: float
    def dist(self, o: 'Point') -> float:
        return math.hypot(self.x - o.x, self.y - o.y)


@dataclass
class Arc:
    start: Point
    center: Point
    end: Point
    def radius(self) -> float:
        r = self.center.dist(self.start)
        if r < 1e-10:
            r = self.center.dist(self.end)
        return r
    def angles(self):
        return (math.atan2(self.start.y - self.center.y, self.start.x - self.center.x),
                math.atan2(self.end.y - self.center.y, self.end.x - self.center.x))


def circle_intersection(c1: Point, r1: float, c2: Point, r2: float) -> Tuple[Point, Point]:
    d = c1.dist(c2)
    if d > r1 + r2 or d < abs(r1 - r2) or d == 0:
        return Point(0, 0), Point(0, 0)
    a = (r1*r1 - r2*r2 + d*d) / (2*d)
    h = math.sqrt(max(0, r1*r1 - a*a))
    p = Point(c1.x + a*(c2.x-c1.x)/d, c1.y + a*(c2.y-c1.y)/d)
    dx = h*(c2.y-c1.y)/d
    dy = h*(c2.x-c1.x)/d
    return Point(p.x+dx, p.y-dy), Point(p.x-dx, p.y+dy)


def pointed_arch(pL: Point, pR: Point, excess: float) -> Tuple[Arc, Arc]:
    """
    Pointed arch sitting on pL, pR (arch base, y=0).
    Arch goes UPWARD (negative y in SVG).
    Returns (left_arc, right_arc) where:
      left_arc: pL -> tip around mL
      right_arc: tip -> pR around mR
    """
    span = pL.dist(pR)
    r = excess * span
    d = (excess - 1.0) * span
    mL = Point(pL.x - d, pL.y)
    mR = Point(pR.x + d, pR.y)
    q1, q2 = circle_intersection(mL, r, mR, r)
    tip = q1 if q1.y < q2.y else q2  # lower y = higher on screen
    return Arc(pL, mR, tip), Arc(tip, mL, pR)


def offset_pointed_arch(pL: Point, pR: Point, excess: float, offset: float) -> Tuple[Arc, Arc]:
    """
    Offset a pointed arch by offset amount.
    Positive offset = inward (smaller radius, base points move toward center).
    Negative offset = outward (larger radius, base points move away from center).
    Keeps circle centers (mL, mR) constant, changes radius by -offset.
    """
    span = pL.dist(pR)
    r = excess * span
    d = (excess - 1.0) * span
    mL = Point(pL.x - d, pL.y)
    mR = Point(pR.x + d, pR.y)
    r_new = r - offset
    q1, q2 = circle_intersection(mL, r_new, mR, r_new)
    tip = q1 if q1.y < q2.y else q2
    pL_new = Point(pL.x + offset, pL.y)
    pR_new = Point(pR.x - offset, pR.y)
    return Arc(pL_new, mR, tip), Arc(tip, mL, pR_new)


def ellipse_line_intersection(f1: Point, f2: Point, sum_dist: float,
                               ax: float) -> Optional[Point]:
    """Intersect ellipse (foci f1,f2, constant sum sum_dist) with vertical line x=ax."""
    cx = Point((f1.x+f2.x)/2, (f1.y+f2.y)/2)
    c = f1.dist(f2)/2
    a = sum_dist/2
    if a <= c:
        return None
    b = math.sqrt(a*a - c*c)
    theta = math.atan2(f2.y-f1.y, f2.x-f1.x)
    ct, st = math.cos(-theta), math.sin(-theta)

    p1 = Point(ax, cx.y - 1000)
    p2 = Point(ax, cx.y + 1000)
    l1x = (p1.x-cx.x)*ct - (p1.y-cx.y)*st
    l1y = (p1.x-cx.x)*st + (p1.y-cx.y)*ct
    l2x = (p2.x-cx.x)*ct - (p2.y-cx.y)*st
    l2y = (p2.x-cx.x)*st + (p2.y-cx.y)*ct

    dx, dy = l2x-l1x, l2y-l1y
    A = dx*dx/(a*a) + dy*dy/(b*b)
    B = 2*(l1x*dx/(a*a) + l1y*dy/(b*b))
    C = l1x*l1x/(a*a) + l1y*l1y/(b*b) - 1
    disc = B*B - 4*A*C
    if disc < 0:
        return None

    sqrt_disc = math.sqrt(disc)
    best = None
    for t in [(-B+sqrt_disc)/(2*A), (-B-sqrt_disc)/(2*A)]:
        lpx = l1x + t*dx
        lpy = l1y + t*dy
        wx = lpx*ct + lpy*st + cx.x
        wy = -lpx*st + lpy*ct + cx.y
        if best is None or wy < best.y:  # pick highest (lowest y in SVG)
            best = Point(wx, wy)
    return best


def multi_foil_rosette(center: Point, radius: float, n: int,
                       foil_type='round', pointedness=1.15, orientation='standing') -> List[Arc]:
    """
    Generate multi-foil rosette.
    """
    alpha = 2*math.pi/n
    r_foil = math.sin(alpha/2)/(1+math.sin(alpha/2))*radius
    off = -math.pi/2 if orientation == 'standing' else -math.pi/2 + alpha/2
    arcs = []

    for i in range(n):
        ang = i*alpha + off
        fc = Point(center.x + (radius-r_foil)*math.cos(ang),
                   center.y + (radius-r_foil)*math.sin(ang))

        d = center.dist(fc)
        if d <= 0 or d <= r_foil:
            continue

        tangent_len = math.sqrt(d*d - r_foil*r_foil)
        theta = math.atan2(fc.y-center.y, fc.x-center.x)
        phi = math.atan2(r_foil, tangent_len)

        a = Point(center.x + tangent_len*math.cos(theta-phi),
                  center.y + tangent_len*math.sin(theta-phi))
        b = Point(center.x + tangent_len*math.cos(theta+phi),
                  center.y + tangent_len*math.sin(theta+phi))

        if foil_type == 'round':
            arcs.append(Arc(a, fc, b))
        else:
            mp = Point(fc.x + pointedness*(fc.x-a.x), fc.y + pointedness*(fc.y-a.y))
            md = Point(fc.x + pointedness*(fc.x-b.x), fc.y + pointedness*(fc.y-b.y))
            rp, rd = mp.dist(a), md.dist(b)
            t1, t2 = circle_intersection(mp, rp, md, rd)
            tip = t1 if center.dist(t1) < center.dist(t2) else t2
            arcs.append(Arc(a, mp, tip))
            arcs.append(Arc(tip, md, b))
    return arcs
