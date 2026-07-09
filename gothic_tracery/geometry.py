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
    long_way: bool = True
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


def _arc_point(arc: Arc, t: float) -> Point:
    """Point on an arch arc at parameter t ∈ [0, 1] (0=start, 1=end)."""
    r = arc.radius()
    a1 = math.atan2(arc.start.y - arc.center.y, arc.start.x - arc.center.x)
    a2 = math.atan2(arc.end.y - arc.center.y, arc.end.x - arc.center.x)
    cw = (a2 - a1) % (2 * math.pi)
    if cw > math.pi:
        a2 = a1 - (2 * math.pi - cw)
    a = a1 + t * ((a2 - a1) % (2 * math.pi))
    return Point(arc.center.x + r * math.cos(a),
                 arc.center.y + r * math.sin(a))


def generate_pane_cusps(arch_arcs: List[Arc], left_x: float, right_x: float,
                        n_cusps: int = 3) -> List[List[Arc]]:
    """
    Generate cusp cutouts under a pointed arch for a window pane.

    Each cusp is a single circular arc that protrudes from the arch into the
    glass below.  Returns an empty list when n_cusps == 0.

    Three cusps (trefoil): three equal circles of radius r, each tangent to
    the respective arch arc.  Top circle is centered on the pane centerline
    and tangent to both arch arcs.  Side circles are tangent to their arch
    arc and to the top circle.  All circles have the same radius.
    """
    if n_cusps == 0 or len(arch_arcs) < 2:
        return []

    left_arc = arch_arcs[0]
    right_arc = arch_arcs[-1]
    mR = left_arc.center
    mL = right_arc.center
    r_arch = left_arc.radius()
    span = abs(right_x - left_x)
    hw = span / 2.0
    cx = (left_x + right_x) / 2.0

    # -- internal-tangency: point on the arch circle along line ca→fc --
    def _tangent(ca: Point, fc: Point) -> Point:
        d = ca.dist(fc)
        if d < 1e-12:
            return Point(ca.x + r_arch, ca.y)
        return Point(ca.x + r_arch * (fc.x - ca.x) / d,
                     ca.y + r_arch * (fc.y - ca.y) / d)

    if n_cusps == 1:
        r_foil = span * 0.12
        if r_arch <= r_foil:
            return []
        A = r_arch - r_foil
        dx = cx - mR.x
        dy_sq = A * A - dx * dx
        if dy_sq <= 0:
            return []
        cy = mR.y - math.sqrt(dy_sq)
        fc = Point(cx, cy)
        left_t = _tangent(mR, fc)
        right_t = _tangent(mL, fc)
        return [[Arc(left_t, fc, right_t)]]

    if n_cusps < 3:
        return []

    # ── Three-cusp trefoil: three equal circles, all tangent to arch arcs ─
    margin = 1e-10

    def _clamp(v, lo, hi):
        return max(lo, min(hi, v))

    # Choose cusp radius as a fraction of half-width.
    cusp_r = hw * 0.4

    # Distance from arch-arc center (mR/mL) to any cusp circle center.
    d = r_arch - cusp_r

    # Guard: d must be >= hw (so sqrt(d² - hw²) is real) and <= r_arch.
    if d < hw + margin:
        d = hw + margin
        cusp_r = r_arch - d
    if d > r_arch:
        d = r_arch
        cusp_r = 0

    # 1. Top circle center — on centerline, distance d from mR.
    ct_y = -math.sqrt(max(margin, d * d - hw * hw))
    Ct = Point(cx, ct_y)

    # 2. Left circle center — intersection of (mR, d) and (Ct, 2*cusp_r).
    i1, i2 = circle_intersection(mR, d, Ct, 2.0 * cusp_r)
    # Pick the intersection with x < cx (left side).
    if i1.x < cx:
        Cl = i1
    else:
        Cl = i2

    # 3. Right circle center — mirror of Cl about centerline.
    Cr = Point(2.0 * cx - Cl.x, Cl.y)

    # ── Tangent / contact points ──────────────────────────────────────────
    def _arch_tangent(cusp_center: Point, arch_center: Point) -> Point:
        v = Point(cusp_center.x - arch_center.x, cusp_center.y - arch_center.y)
        nd = math.hypot(v.x, v.y)
        return Point(cusp_center.x + cusp_r * v.x / nd,
                     cusp_center.y + cusp_r * v.y / nd)

    def _circle_tangent(c1: Point, c2: Point) -> Point:
        v = Point(c2.x - c1.x, c2.y - c1.y)
        nd = math.hypot(v.x, v.y)
        return Point(c1.x + cusp_r * v.x / nd,
                     c1.y + cusp_r * v.y / nd)

    # -- tangent-to-arch points --
    L_arch = _arch_tangent(Cl, mR)   # left circle ↔ left arch
    R_arch = _arch_tangent(Cr, mL)   # right circle ↔ right arch
    T_tl = _arch_tangent(Ct, mR)     # top circle ↔ left arch
    T_tr = _arch_tangent(Ct, mL)     # top circle ↔ right arch

    # -- circle-circle contact points --
    T_LC = _circle_tangent(Ct, Cl)   # top circle ↔ left circle
    T_RC = _circle_tangent(Ct, Cr)   # top circle ↔ right circle

    # Arch base points
    pL = left_arc.start
    pR = right_arc.end

    # ── Build the 5 arcs on cusp circles ──────────────────────────────────
    # The arch sub-segments (mL→L_arch, R_arch→mR) are already drawn by the
    # renderer's existing arch path; we only return the 5 circle arcs.
    return [
        [Arc(L_arch, Cl, T_LC, long_way=False)],   # left circle
        [Arc(T_LC, Ct, T_tl, long_way=False)],      # top circle
        [Arc(T_tl, Ct, T_tr, long_way=False)],       # top circle
        [Arc(T_tr, Ct, T_RC, long_way=False)],       # top circle
        [Arc(T_RC, Cr, R_arch, long_way=False)],     # right circle
    ]


def convex_triangle_rosette(
    mt: Point,
    pt_left: Point,
    pt_right: Point,
    side_length: float,
) -> Tuple[List[Arc], List[Arc], Point, float]:
    """
    Convex triangle rosette for the core equilateral triangle.

    Three vertices (mt, pt_left, pt_right) form an equilateral triangle
    with the given side_length.  Three boundary arcs, each centered at one
    vertex with radius = side_length (short way), form a curved triangle
    that bulges outward.

    Inside, three equal circles (trefoil) are inscribed at each corner —
    each tangent to the two boundary arcs meeting there and to the other
    two circles.  The visible foil arcs (long way around each circle) form
    a scalloped trefoil boundary.

    Returns (boundary_arcs, foil_arcs, centroid, radius).
    """
    cx = (pt_left.x + pt_right.x) / 2.0

    # ── Three boundary arcs: each centered at one vertex, radius = side_length ──
    # Arc start→end, center, short way (long_way=False).
    boundaries = [
        Arc(pt_left, mt, pt_right, long_way=False),   # bottom: center=mt
        Arc(pt_right, pt_left, mt, long_way=False),    # left: center=pt_left
        Arc(mt, pt_right, pt_left, long_way=False),    # right: center=pt_right
    ]

    # ── Three equal foil circles (binary search) ──────────────────────────
    # Each foil centre is at distance (side_length - r) from two vertices.
    # Top circle Ct on centreline; left/right Cl/Cr symmetric.
    # Solve r via binary search on f(r) = dist(Ct(r), Cl(r)) - 2r.

    def _compute_Ct(r):
        d = side_length - r
        dy_sq = d * d - pt_left.x * pt_left.x
        if dy_sq <= 0:
            return None
        return Point(cx, pt_left.y - math.sqrt(dy_sq))

    def _compute_Cl(r, Ct):
        d = side_length - r
        i1, i2 = circle_intersection(pt_right, d, mt, d)
        if abs(i1.x) < 1e-12 and abs(i1.y) < 1e-12:
            return None
        if i1.x < cx:
            return i1
        elif i2.x < cx:
            return i2
        return i1

    epsilon = 1e-12
    lo, hi = epsilon, side_length * 0.49

    best_r = epsilon
    best_d = None
    best_Ct = None
    best_Cl = None

    for _ in range(60):
        mid = (lo + hi) / 2.0
        Ct = _compute_Ct(mid)
        if Ct is None:
            hi = mid
            continue
        Cl = _compute_Cl(mid, Ct)
        if Cl is None:
            hi = mid
            continue
        d_actual = Ct.dist(Cl)
        target = 2.0 * mid
        if best_Ct is None or abs(d_actual - target) < abs(best_d):
            best_r = mid
            best_d = d_actual - target
            best_Ct = Ct
            best_Cl = Cl
        if d_actual > target:
            lo = mid  # circles too far apart, grow them
        else:
            hi = mid  # circles too close, shrink them

    r = best_r
    Ct = best_Ct
    Cl = best_Cl
    if Cl is None:
        return boundaries, [], Point(0.0, 0.0), 0.01

    Cr = Point(2.0 * cx - Cl.x, Cl.y)

    # ── Tangent / contact points ────────────────────────────────────────
    def _tpt(c1, c2):
        d = c1.dist(c2)
        if d < 1e-12:
            return Point(c1.x + r, c1.y)
        return Point(c1.x + r * (c2.x - c1.x) / d,
                     c1.y + r * (c2.y - c1.y) / d)

    T_LC = _tpt(Ct, Cl)
    T_TR = _tpt(Ct, Cr)
    T_LR = _tpt(Cl, Cr)

    # ── Foil arcs (long way = outward bulge toward triangle corners) ────
    foils = [
        Arc(T_LC, Ct, T_TR, long_way=True),
        Arc(T_TR, Cr, T_LR, long_way=True),
        Arc(T_LR, Cl, T_LC, long_way=True),
    ]

    center = Point(0.0, (mt.y + pt_left.y + pt_right.y) / 3.0)
    radius = max(0.01, r * 1.5)

    return boundaries, foils, center, radius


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
