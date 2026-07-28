"""
Geometry primitives for Gothic window tracery.
Pure math, no I/O or rendering concerns.
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .debug import DebugRecorder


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
    sweep: Optional[int] = field(default=None, compare=False)  # SVG sweep flag (0=CW, 1=CCW); overrides long_way heuristics
    def radius(self) -> float:
        r = self.center.dist(self.start)
        if r < 1e-10:
            r = self.center.dist(self.end)
        return r
    def angles(self):
        return (math.atan2(self.start.y - self.center.y, self.start.x - self.center.x),
                math.atan2(self.end.y - self.center.y, self.end.x - self.center.x))


def normalize_foil_ratio(user_ratio: float, min_ratio: float, max_ratio: float) -> float:
    """Linearly map user_ratio in [0, 1] to the valid range [min_ratio, max_ratio]."""
    t = max(0.0, min(1.0, user_ratio))
    return min_ratio + t * (max_ratio - min_ratio)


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
                        n_cusps: int = 3,
                        cusp_radius_ratio: float = 0.5,
                        debug: Optional[DebugRecorder] = None,
                        debug_group: str = 'cusps'):
    """
    Generate cusp cutouts under a pointed arch for a window pane.

    Returns (cutouts, cusp_geometry) where:
      cutouts       — List[List[Arc]], the center-line cusp arcs (empty when
                      n_cusps == 0).
      cusp_geometry — CuspGeometry namedtuple when n_cusps == 3, else None.

    Three cusps (trefoil): three equal circles of radius r, each tangent to
    the respective arch arc.  Top circle is centered on the pane centerline
    and tangent to both arch arcs.  Side circles are tangent to their arch
    arc and to the top circle.  All circles have the same radius.
    """
    # Import here to avoid circular import (types → geometry → types).
    from .types import CuspGeometry

    if n_cusps == 0 or len(arch_arcs) < 2:
        return [], None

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
            return [], None
        A = r_arch - r_foil
        dx = cx - mR.x
        dy_sq = A * A - dx * dx
        if dy_sq <= 0:
            return [], None
        cy = mR.y - math.sqrt(dy_sq)
        fc = Point(cx, cy)
        left_t = _tangent(mR, fc)
        right_t = _tangent(mL, fc)
        return [[Arc(left_t, fc, right_t)]], None

    if n_cusps < 3:
        return [], None

    # ── Three-cusp trefoil: circles positioned via convex triangle rosette ──
    pL = left_arc.start
    pR = right_arc.end
    pt = left_arc.end  # arch tip

    # Find tangent (minimum) trefoil radius, then compute target via ratio
    _, _, _, r_tangent = _solve_trefoil_circles(pt, pL, pR, span)
    if r_tangent <= 0:
        return [], None
    _EPS = 1e-12
    min_ratio = r_tangent / span + _EPS
    max_ratio = 0.3
    effective_ratio = normalize_foil_ratio(cusp_radius_ratio, min_ratio, max_ratio)
    r_target = effective_ratio * span
    Ct, Cl, Cr, cusp_r = _solve_trefoil_circles(pt, pL, pR, span, r=r_target)
    if Cl is None:
        return [], None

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

    if debug:
        debug.point('Ct', Ct, debug_group)
        debug.point('Cl', Cl, debug_group)
        debug.point('Cr', Cr, debug_group)
        debug.point('L_arch', L_arch, debug_group)
        debug.point('R_arch', R_arch, debug_group)
        debug.point('T_LC', T_LC, debug_group)
        debug.point('T_tl', T_tl, debug_group)
        debug.point('T_tr', T_tr, debug_group)
        debug.point('T_RC', T_RC, debug_group)

    # ── Build the 5 arcs on cusp circles ──────────────────────────────────
    # The arch sub-segments (mL→L_arch, R_arch→mR) are already drawn by the
    # renderer's existing arch path; we only return the 5 circle arcs.
    cutouts = [
        [Arc(L_arch, Cl, T_LC, long_way=True)],   # left circle
        [Arc(T_LC, Ct, T_tl, long_way=True)],      # top circle
        [Arc(T_tl, Ct, T_tr, long_way=True)],       # top circle
        [Arc(T_tr, Ct, T_RC, long_way=True)],       # top circle
        [Arc(T_RC, Cr, R_arch, long_way=True)],     # right circle
    ]
    geom = CuspGeometry(Cl=Cl, Ct=Ct, Cr=Cr, cusp_r=cusp_r,
                        mR=mR, mL=mL, r_arch=r_arch)
    return cutouts, geom


def _cusp_open_path(Cl: 'Point', Ct: 'Point', Cr: 'Point',
                    r_cusp: float,
                    left_ep: 'Point', right_ep: 'Point',
                    hint_cusp_r: Optional[float] = None) -> List[Arc]:
    """
    Build the 3- or 6-arc open path for one offset level of the pane cusps.

    Mirrors convex_triangle_rosette's cutout-path logic but produces an open
    path from left_ep (on Cl) to right_ep (on Cr) rather than a closed loop.

    3-arc mode  — foil-foil outer intersections lie outside the central circle:
        left_ep → (Cl) → P_ClCt → (Ct) → P_CtCr → (Cr) → right_ep

    6-arc mode  — foil-foil outer intersections fall inside the central circle:
        left_ep → (Cl) → C0_Cl  → (C0) → C0_Ct → (Ct) → C0_Ct
                       → (C0) → C0_Cr → (Cr) → right_ep
    """
    centroid = Point(
        (Cl.x + Ct.x + Cr.x) / 3.0,
        (Cl.y + Ct.y + Cr.y) / 3.0,
    )

    # ── Foil-foil outer intersections (farther from centroid) ────────────
    def _outer_isect(ca, cb, r=None):
        r = r_cusp if r is None else r
        p1, p2 = circle_intersection(ca, r, cb, r)
        if abs(p1.x) < 1e-12 and abs(p1.y) < 1e-12:
            return None, None
        return (p1, p2) if p1.dist(centroid) > p2.dist(centroid) else (p2, p1)

    def _project(hint_p, center):
        """Project a hint intersection point from hint radius to r_cusp."""
        d = center.dist(hint_p)
        if d < 1e-12:
            return hint_p
        return Point(center.x + r_cusp * (hint_p.x - center.x) / d,
                     center.y + r_cusp * (hint_p.y - center.y) / d)

    P_ClCt_out, _ = _outer_isect(Cl, Ct)
    P_CtCr_out, _ = _outer_isect(Ct, Cr)
    P_ClCr_out, _ = _outer_isect(Cl, Cr)

    # When current-level circles don't intersect, fall back to hint radius.
    # Project the hint-level foil-foil intersections onto the current circles.
    if P_ClCt_out is None and hint_cusp_r is not None and hint_cusp_r > r_cusp:
        h_ClCt, _ = _outer_isect(Cl, Ct, hint_cusp_r)
        h_CtCr, _ = _outer_isect(Ct, Cr, hint_cusp_r)
        h_ClCr, _ = _outer_isect(Cl, Cr, hint_cusp_r)
        if h_ClCt is not None and h_CtCr is not None:
            P_ClCt_out = _project(h_ClCt, Cl)
            P_CtCr_out = _project(h_CtCr, Ct)
            P_ClCr_out = _project(h_ClCr, Cl) if h_ClCr is not None else None

    # Try 3-arc mode when foil-foil outer intersections exist and are
    # far enough from centroid that the arc bulges outward.
    if P_ClCt_out is not None and P_CtCr_out is not None:
        use_3arc = (centroid.dist(P_ClCt_out) > r_cusp and
                    centroid.dist(P_CtCr_out) > r_cusp and
                    (P_ClCr_out is None or centroid.dist(P_ClCr_out) > r_cusp))
        if use_3arc:
            # ── 3-arc open path ──────────────────────────────────────────
            # Arc on Cl: left_ep → P_ClCt_out  (long-way, bulging outward)
            # Arc on Ct: P_ClCt_out → P_CtCr_out
            # Arc on Cr: P_CtCr_out → right_ep
            def _arc_through_vertex(fc, start, end, vertex):
                """Arc on circle fc from start→end, long-way if vertex is in CCW span."""
                a_s = math.atan2(start.y - fc.y, start.x - fc.x)
                a_e = math.atan2(end.y - fc.y, end.x - fc.x)
                a_v = math.atan2(vertex.y - fc.y, vertex.x - fc.x)
                ccw = (a_e - a_s) % (2 * math.pi)
                a_v_rel = (a_v - a_s) % (2 * math.pi)
                long_way = a_v_rel > ccw
                sweep = 1 if not long_way else 0
                return Arc(start, fc, end, long_way=long_way, sweep=sweep)

            Cl_out = Point(Cl.x + (Cl.x - centroid.x), Cl.y + (Cl.y - centroid.y))
            Ct_out = Point(Ct.x + (Ct.x - centroid.x), Ct.y + (Ct.y - centroid.y))
            Cr_out = Point(Cr.x + (Cr.x - centroid.x), Cr.y + (Cr.y - centroid.y))

            return [
                Arc(left_ep, Cl, P_ClCt_out, long_way=False),
                _arc_through_vertex(Ct, P_ClCt_out, P_CtCr_out, Ct_out),
                Arc(P_CtCr_out, Cr, right_ep, long_way=False),
            ]

    # ── 6-arc open path via central circle ──────────────────────────
    # Intersections of each cusp circle with the central circle.
    # ci_a = the non-vertex-side point (closer to centroid);
    # ci_b = the vertex-side point (farther from centroid).
    # The foil arcs go ci_b→ci_a long-way (bulging outward toward
    # the vertex); the central arcs go ci_a→ci_b_next short-way.
    foil_centers = [Cl, Ct, Cr]
    ci_a = []
    ci_b = []
    for fc in foil_centers:
        p1, p2 = circle_intersection(centroid, r_cusp, fc, r_cusp)
        if abs(p1.x) < 1e-12 and abs(p1.y) < 1e-12:
            return []  # degenerate
        # vertex direction = away from centroid
        v_dir = Point(fc.x + (fc.x - centroid.x), fc.y + (fc.y - centroid.y))
        a1 = math.atan2(p1.y - fc.y, p1.x - fc.x)
        a2 = math.atan2(p2.y - fc.y, p2.x - fc.x)
        a_v = math.atan2(v_dir.y - fc.y, v_dir.x - fc.x)
        # ci_a is the non-vertex-side point (closer to centroid).
        # The vertex is NOT in the CCW span from ci_a to ci_b, so it
        # IS in the long-way arc from ci_b→ci_a (the foil arc).
        if (a_v - a1) % (2 * math.pi) <= (a2 - a1) % (2 * math.pi):
            ci_a.append(p1); ci_b.append(p2)
        else:
            ci_a.append(p2); ci_b.append(p1)

    # Path: left_ep →(Cl)→ ci_b[Cl] →(C0)→ ci_a[Ct] →(Ct)→ ci_b[Ct]
    #              →(C0)→ ci_a[Cr] →(Cr)→ right_ep
    # Cl/Cr short arcs connect to the vertex-side point (ci_b) on Cl and
    # the centroid-side point (ci_a) on Cr.  Ct arcs go ci_a→ci_b (long-way
    # outward bulge).  Central arcs always go short-way.
    def _foil_arc(fc, start, end, vertex_dir):
        a_s = math.atan2(start.y - fc.y, start.x - fc.x)
        a_e = math.atan2(end.y - fc.y, end.x - fc.x)
        a_v = math.atan2(vertex_dir.y - fc.y, vertex_dir.x - fc.x)
        ccw = (a_e - a_s) % (2 * math.pi)
        a_v_rel = (a_v - a_s) % (2 * math.pi)
        long_way = a_v_rel > ccw
        sweep = 1 if not long_way else 0
        return Arc(start, fc, end, long_way=long_way, sweep=sweep)

    Cl_out = Point(Cl.x + (Cl.x - centroid.x), Cl.y + (Cl.y - centroid.y))
    Ct_out = Point(Ct.x + (Ct.x - centroid.x), Ct.y + (Ct.y - centroid.y))
    Cr_out = Point(Cr.x + (Cr.x - centroid.x), Cr.y + (Cr.y - centroid.y))

    return [
        Arc(left_ep, Cl, ci_b[0], long_way=False),           # Cl: short arc
        Arc(ci_b[0], centroid, ci_a[1], long_way=False),     # C0: short
        _foil_arc(Ct, ci_a[1],  ci_b[1], Ct_out),           # Ct: vertex-direction-based
        Arc(ci_b[1], centroid, ci_a[2], long_way=False),     # C0: short
        Arc(ci_a[2], Cr, right_ep, long_way=False),          # Cr: short arc
    ]


def _solve_trefoil_circles(
    mt: Point,
    pt_left: Point,
    pt_right: Point,
    side_length: float,
    r: Optional[float] = None,
) -> Tuple[Optional[Point], Optional[Point], Optional[Point], float]:
    cx = (pt_left.x + pt_right.x) / 2.0

    def _compute_Ct(r):
        d = side_length - r
        half = side_length / 2.0
        dy_sq = d * d - half * half
        if dy_sq <= 0:
            return None
        return Point(cx, pt_left.y - math.sqrt(dy_sq))

    def _compute_Cl(r, Ct):
        d = side_length - r
        i1, i2 = circle_intersection(pt_right, d, mt, d)
        if abs(i1.x) < 1e-12 and abs(i1.y) < 1e-12:
            return None
        return i1 if i1.dist(pt_left) < i2.dist(pt_left) else i2

    if r is not None:
        Ct = _compute_Ct(r)
        if Ct is None:
            return None, None, None, 0.0
        Cl = _compute_Cl(r, Ct)
        if Cl is None:
            return None, None, None, 0.0
        Cr = Point(2.0 * cx - Cl.x, Cl.y)
        return Ct, Cl, Cr, r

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
            lo = mid
        else:
            hi = mid

    if best_Cl is None:
        return None, None, None, 0.0

    Cr = Point(2.0 * cx - best_Cl.x, best_Cl.y)
    return best_Ct, best_Cl, Cr, best_r


def convex_triangle_rosette(
    mt: Point,
    pt_left: Point,
    pt_right: Point,
    side_length: float,
    foil_radius_ratio: float = 0.5,
    debug: Optional[DebugRecorder] = None,
    debug_group: str = 'convex_triangle',
) -> Tuple[List[Arc], List[Arc], Point, float, float]:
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

    foil_radius_ratio is normalized from [0, 1] into the valid range
    [min_ratio, max_ratio] where min_ratio is the tangency point and
    max_ratio = 0.3.  0.0 = tangent foils, 1.0 = widest foils.

    Returns (boundary_arcs, foil_arcs, centroid, radius, cutout_radius, cutout_path).
    """
    # ── Three boundary arcs: each centered at one vertex, radius = side_length ──
    boundaries = [
        Arc(pt_left, mt, pt_right, long_way=False),   # bottom: center=mt
        Arc(pt_right, pt_left, mt, long_way=False),    # left: center=pt_left
        Arc(mt, pt_right, pt_left, long_way=False),    # right: center=pt_right
    ]

    _EPS = 1e-12
    # Find tangency r (maximal mutually-tangent trefoil) via binary search
    _, _, _, r_tangent = _solve_trefoil_circles(mt, pt_left, pt_right, side_length)
    min_ratio = r_tangent / side_length + _EPS
    max_ratio = 0.3
    effective_ratio = normalize_foil_ratio(foil_radius_ratio, min_ratio, max_ratio)
    r_target = effective_ratio * side_length
    Ct, Cl, Cr, r = _solve_trefoil_circles(mt, pt_left, pt_right, side_length, r=r_target)
    if Cl is None:
        return boundaries, [], Point(0.0, 0.0), 0.01, 0.0, []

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

    # ── Central circle (centroid, radius = r) and cutout path ───────────
    center = Point(0.0, (mt.y + pt_left.y + pt_right.y) / 3.0)
    foil_centers = [Ct, Cl, Cr]
    vertices = [mt, pt_left, pt_right]

    # Compute intersection of each foil circle with the central circle
    ci_a_list = []
    ci_b_list = []
    all_valid = True
    for fc in foil_centers:
        p1, p2 = circle_intersection(center, r, fc, r)
        valid = not (abs(p1.x) < 1e-12 and abs(p1.y) < 1e-12)
        if not valid:
            all_valid = False
            break
        ci_a_list.append(p1)
        ci_b_list.append(p2)

    if all_valid:
        # Assign ci_a/ci_b per foil so the long-way arc passes through the vertex
        for i in range(3):
            fc = foil_centers[i]
            v = vertices[i]
            a1 = math.atan2(ci_a_list[i].y - fc.y, ci_a_list[i].x - fc.x)
            a2 = math.atan2(ci_b_list[i].y - fc.y, ci_b_list[i].x - fc.x)
            a_v = math.atan2(v.y - fc.y, v.x - fc.x)
            if (a_v - a1) % (2 * math.pi) <= (a2 - a1) % (2 * math.pi):
                pass
            else:
                ci_a_list[i], ci_b_list[i] = ci_b_list[i], ci_a_list[i]

        # Check if foil-foil intersection points are outside the central
        # circle.  When true, the cutout is just the 3 foil arcs between
        # those points; otherwise we interleave central-circle arcs.
        ff_pairs = [(Ct, Cl), (Cl, Cr), (Ct, Cr)]
        ff_pts = [circle_intersection(a, r, b, r) for a, b in ff_pairs]
        # Select the outer (farther-from-centroid) intersection per pair,
        # matching the circle rosette's approach (multi_foil_rosette).
        def _outer(pair):
            p1, p2 = pair
            return p1 if p1.dist(center) > p2.dist(center) else p2
        P_AC = _outer(ff_pts[0])  # outer intersection of Ct and Cl
        P_LR = _outer(ff_pts[1])  # outer intersection of Cl and Cr
        P_CR = _outer(ff_pts[2])  # outer intersection of Ct and Cr
        use_short_path = all(center.dist(p) > r for p in (P_AC, P_LR, P_CR))

        if use_short_path:
            # 3-arc path: each foil arc between its two outer foil-foil
            # intersection points, ordered so the vertex lies in the CCW arc.
            # Uses sweep=1 + long_way=(ccw_span>π), mirroring the circle
            # rosette's proven approach (multi_foil_rosette lines 686-696).
            # Order arcs so each end matches the next start:
            # P_AC → P_CR (Ct) → P_LR (Cr) → P_AC (Cl) — closed path.
            foil_defs = [
                (Ct, [P_AC, P_CR], mt),       # top foil
                (Cr, [P_CR, P_LR], pt_right), # right foil
                (Cl, [P_LR, P_AC], pt_left),  # left foil
            ]
            cutout_path = []
            for fc, (p_a, p_b), v in foil_defs:
                a_pa = math.atan2(p_a.y - fc.y, p_a.x - fc.x)
                a_pb = math.atan2(p_b.y - fc.y, p_b.x - fc.x)
                a_v = math.atan2(v.y - fc.y, v.x - fc.x)
                if (a_v - a_pa) % (2 * math.pi) <= (a_pb - a_pa) % (2 * math.pi):
                    start, end = p_a, p_b
                else:
                    start, end = p_b, p_a
                ccw = (math.atan2(end.y - fc.y, end.x - fc.x) -
                       math.atan2(start.y - fc.y, start.x - fc.x)) % (2 * math.pi)
                cutout_path.append(
                    Arc(start, fc, end, long_way=ccw > math.pi, sweep=1)
                )
        else:
            # 6-arc path: foil arcs (ci_b→ci_a, long way toward vertex)
            # alternating with central short arcs (ci_a→ci_b_next), visiting
            # foils in order 1 (left), 2 (right), 0 (top).
            # Sweep is computed explicitly so the arc passes through the vertex.
            order = [1, 2, 0]
            cutout_path = []
            for idx in range(3):
                i = order[idx]
                nxt = order[(idx + 1) % 3]
                fc = foil_centers[i]
                v = vertices[i]
                a_start = math.atan2(ci_b_list[i].y - fc.y, ci_b_list[i].x - fc.x)
                a_end = math.atan2(ci_a_list[i].y - fc.y, ci_a_list[i].x - fc.x)
                a_v = math.atan2(v.y - fc.y, v.x - fc.x)
                span_ccw = (a_end - a_start) % (2 * math.pi)
                a_v_rel = (a_v - a_start) % (2 * math.pi)
                if span_ccw > math.pi:
                    sweep = 1 if a_v_rel <= span_ccw else 0
                else:
                    sweep = 0 if a_v_rel > span_ccw else 1
                cutout_path.append(
                    Arc(ci_b_list[i], fc, ci_a_list[i], long_way=True, sweep=sweep)
                )
                cutout_path.append(
                    Arc(ci_a_list[i], center, ci_b_list[nxt], long_way=False)
                )
    else:
        cutout_path = list(foils)

    if debug:
        debug.point('mt', mt, debug_group)
        debug.point('pt_left', pt_left, debug_group)
        debug.point('pt_right', pt_right, debug_group)
        debug.point('Ct', Ct, debug_group)
        debug.point('Cl', Cl, debug_group)
        debug.point('Cr', Cr, debug_group)
        debug.point('T_LC', T_LC, debug_group)
        debug.point('T_TR', T_TR, debug_group)
        debug.point('T_LR', T_LR, debug_group)
        debug.point('P0', T_LC, debug_group)
        debug.point('P1', T_TR, debug_group)
        debug.point('P2', T_LR, debug_group)
        debug.circle(Ct, r, debug_group)
        debug.circle(Cl, r, debug_group)
        debug.circle(Cr, r, debug_group)
        debug.circle(center, r, debug_group)
        # Foil-foil circle intersection points (both for each pair)
        for pair, name in [((Ct, Cl), 'Ct_Cl'), ((Cl, Cr), 'Cl_Cr'), ((Ct, Cr), 'Ct_Cr')]:
            p1, p2 = circle_intersection(pair[0], r, pair[1], r)
            if not (abs(p1.x) < 1e-12 and abs(p1.y) < 1e-12):
                debug.point(f'{name}_0', p1, debug_group)
                debug.point(f'{name}_1', p2, debug_group)
        if all_valid:
            for i in range(3):
                debug.point(f'ci{i}_a', ci_a_list[i], debug_group)
                debug.point(f'ci{i}_b', ci_b_list[i], debug_group)

    radius = max(0.01, r * 1.5)

    return boundaries, foils, center, radius, r, cutout_path


def offset_point(p: Point, center: Point, delta: float) -> Point:
    """Move p radially outward from center by delta."""
    d = center.dist(p)
    if d < 1e-12:
        return Point(p.x + delta, p.y)
    return Point(p.x + delta * (p.x - center.x) / d,
                 p.y + delta * (p.y - center.y) / d)


def offset_arc(arc: Arc, delta: float) -> Arc:
    """Return a parallel arc offset radially by delta (positive = outward)."""
    r = arc.radius()
    new_r = max(0.001, r + delta)
    # Scale start/end points radially from center
    new_start = offset_point(arc.start, arc.center, delta)
    new_end = offset_point(arc.end, arc.center, delta)
    return Arc(new_start, arc.center, new_end, arc.long_way)


def offset_arch_arcs(arcs: List[Arc], delta: float) -> List[Arc]:
    """Offset every arc in an arch (list of arcs) by delta."""
    return [offset_arc(a, delta) for a in arcs]


def multi_foil_rosette(center: Point, radius: float, n: int,
                       foil_radius_ratio: float = 0.5,
                       orientation: str = 'standing',
                       debug: Optional[DebugRecorder] = None,
                       debug_group: str = 'rosette',
                       skip_normalize: bool = False) -> Tuple[List[Arc], float, List[Arc]]:
    """
    Generate multi-foil rosette using inscribed-polygon construction.

    Each foil circle is tangent to the rosette circle: its center lies on the
    line from the rosette center to a polygon vertex, at distance
    (R - r_foil) from the rosette center, where r_foil = foil_radius_ratio * R.
    The outer (long) arc of each foil circle between its two neighboring
    intersection points forms one foil lobe.

    foil_radius_ratio is normalized from [0, 1] into the valid range
    [min_ratio, max_ratio] where min_ratio is the tangency point and
    max_ratio = 0.7.  0.0 = tangent foils, 1.0 = widest foils.
    When skip_normalize=True, foil_radius_ratio is used directly (clamped
    to [min_ratio, max_ratio]) — for re-generating offset rings.

    Returns (foil arcs, cutout_radius, cutout_path) where cutout_path is a
    list of arcs forming a trefoil-shaped closed path (empty when no cutout).
    """
    if n < 3:
        return [], 0.0, []

    alpha = 2 * math.pi / n
    off = -math.pi / 2 if orientation == 'standing' else -math.pi / 2 + alpha / 2

    # Cap foil_radius_ratio so adjacent foil circles at least touch.
    # Minimum ratio for tangency between adjacent circles:
    #   2 * (R - r_foil) * sin(pi/n) = 2 * r_foil  →  r_foil/R = sin(pi/n) / (1 + sin(pi/n))
    # Small epsilon ensures robust circle intersection at the minimum.
    _EPS = 1e-12
    min_ratio = math.sin(math.pi / n) / (1 + math.sin(math.pi / n)) + _EPS
    max_ratio = 0.7
    if skip_normalize:
        effective_ratio = max(min_ratio, min(foil_radius_ratio, max_ratio))
    else:
        effective_ratio = normalize_foil_ratio(foil_radius_ratio, min_ratio, max_ratio)

    r_foil = effective_ratio * radius
    d_center = max(0.0, radius - r_foil)  # distance from C to foil center

    if debug:
        debug.point('center', center, debug_group)
        debug.circle(center, radius, debug_group)

    # 1. Polygon vertices on the rosette circle
    vertices = []
    for i in range(n):
        ang = i * alpha + off
        v = Point(center.x + radius * math.cos(ang),
                  center.y + radius * math.sin(ang))
        vertices.append(v)
        if debug:
            debug.line(center, v, debug_group)
            debug.point(f'v{i}', v, debug_group)

    # 2. Foil circle centers — on the C→vertex line at distance (R - r_foil)
    #    from C, so each foil circle is internally tangent to the rosette.
    foil_centers = []
    for i, v in enumerate(vertices):
        dx = v.x - center.x
        dy = v.y - center.y
        nv = math.hypot(dx, dy)
        if nv < 1e-12:
            fc = Point(center.x, center.y)
        else:
            fc = Point(center.x + d_center * dx / nv,
                       center.y + d_center * dy / nv)
        foil_centers.append(fc)
        if debug:
            debug.point(f'fc{i}', fc, debug_group)
            debug.circle(fc, r_foil, debug_group)

    # 3. Intersection points between adjacent foil circles.
    #    P_i = intersection of circles i and (i+1), other than center.
    intersection_points = []
    for i in range(n):
        j = (i + 1) % n
        p1, p2 = circle_intersection(foil_centers[i], r_foil,
                                      foil_centers[j], r_foil)
        p = p1 if p1.dist(center) > p2.dist(center) else p2
        intersection_points.append(p)
        if debug:
            debug.point(f'P{i}', p, debug_group)

    if not intersection_points:
        return [], 0.0, []

    # 4. Foil arcs: outer arc of each circle between its two neighbors.
    #    Compute the SVG sweep flag directly: choose the direction that passes
    #    through the vertex (away from the rosette center).
    arcs = []
    for i in range(n):
        prev_i = (i - 1) % n
        fc = foil_centers[i]
        start = intersection_points[prev_i]
        end = intersection_points[i]
        vertex = vertices[i]
        a_start = math.atan2(start.y - fc.y, start.x - fc.x)
        a_end = math.atan2(end.y - fc.y, end.x - fc.x)
        a_v = math.atan2(vertex.y - fc.y, vertex.x - fc.x)
        span_ccw = (a_end - a_start) % (2 * math.pi)
        a_v_rel = (a_v - a_start) % (2 * math.pi)
        # If the vertex lies in the CCW (increasing-math-angle) range,
        # use SVG sweep=1 (CCW on screen), otherwise sweep=0 (CW on screen).
        sweep = 1 if a_v_rel <= span_ccw else 0
        arcs.append(Arc(start, fc, end, long_way=True, sweep=sweep))

    # 5. Trefoil cutout path — active when foil circles and rosette center
    #    circle intersect (always true for ratio < 1.0).
    cutout_radius = 0.0
    cutout_path = []
    if d_center > 1e-12:
        cutout_radius = r_foil
        # Compute ci*_a (start) and ci*_b (end) for each foil circle.
        # ci_a is the intersection point where the CCW arc toward the
        # outward vertex begins; ci_b is where that arc ends.
        ci_a_list, ci_b_list = [], []
        for i in range(n):
            ip1, ip2 = circle_intersection(center, r_foil, foil_centers[i], r_foil)
            fc = foil_centers[i]
            a1 = math.atan2(ip1.y - fc.y, ip1.x - fc.x)
            a2 = math.atan2(ip2.y - fc.y, ip2.x - fc.x)
            a_v = math.atan2(vertices[i].y - fc.y, vertices[i].x - fc.x)
            if (a_v - a1) % (2 * math.pi) <= (a2 - a1) % (2 * math.pi):
                ci_a_list.append(ip1)
                ci_b_list.append(ip2)
            else:
                ci_a_list.append(ip2)
                ci_b_list.append(ip1)
            if debug:
                debug.point(f'ci{i}_a', ci_a_list[-1], debug_group)
                debug.point(f'ci{i}_b', ci_b_list[-1], debug_group)

        # Check if foil outer arcs self-cross: for ratio > 0.5 both P points
        # fall inside the foil outer arc, causing adjacent arcs to overlap.
        # Detect by checking whether ci_a falls in the P_prev->P_next CW arc.
        use_short_path = False
        for i in range(n):
            fc = foil_centers[i]
            a_pp = math.atan2(intersection_points[(i - 1) % n].y - fc.y,
                              intersection_points[(i - 1) % n].x - fc.x)
            a_ca = math.atan2(ci_a_list[i].y - fc.y, ci_a_list[i].x - fc.x)
            a_pn = math.atan2(intersection_points[i].y - fc.y,
                              intersection_points[i].x - fc.x)
            if (a_pp - a_ca) % (2 * math.pi) <= (a_pp - a_pn) % (2 * math.pi):
                use_short_path = True
                break

        if use_short_path:
            # 3-arc path: each arc goes from P_prev to P_next on foil i's
            # circle, the outer CCW arc passing through the vertex.
            for i in range(n):
                fc = foil_centers[i]
                p_prev = intersection_points[(i - 1) % n]
                p_next = intersection_points[i]
                a_pp = math.atan2(p_prev.y - fc.y, p_prev.x - fc.x)
                a_pn = math.atan2(p_next.y - fc.y, p_next.x - fc.x)
                ccw_span = (a_pn - a_pp) % (2 * math.pi)
                long_way = ccw_span > math.pi
                cutout_path.append(
                    Arc(p_prev, fc, p_next, long_way=long_way, sweep=1)
                )
        else:
            # 6-arc path: foil outer arcs alternating with center-circle
            # short arcs, visiting foils in sequential order.
            for k in range(n):
                i = k
                nxt = (k + 1) % n
                cutout_path.append(
                    Arc(ci_a_list[i], foil_centers[i], ci_b_list[i],
                        long_way=True, sweep=1)
                )
                cutout_path.append(
                    Arc(ci_b_list[i], center, ci_a_list[nxt], long_way=False)
                )

        if debug:
            debug.circle(center, cutout_radius, debug_group)

    return arcs, cutout_radius, cutout_path
