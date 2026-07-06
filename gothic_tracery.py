#!/usr/bin/env python3
"""
Gothic Window Tracery SVG Generator
Based on: Havemann & Fellner (2004)

Coordinate system: SVG-native, y increases downward.
Window layout (top to bottom):
  1. Arch tip (lowest y)
  2. Arch arcs descend to pL, pR (arch base, y=0)
  3. Vertical mullions descend from pL, pR to sill (y > 0)
  4. Sub-arches sit lower, their base is offset downward
  5. Rosette in the couronnement (space between outer arch and sub-arches)
"""

import math
import xml.etree.ElementTree as ET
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

    # Transform vertical line x=ax to ellipse-local space
    dx, dy = ax - cx.x, 0  # vertical line: x=ax, any y
    # We need two points on the line to parameterize it
    # Use y = cx.y - 100 and y = cx.y + 100
    for y0 in [cx.y - 1000, cx.y + 1000]:
        lx = dx*ct - (y0-cx.y)*st
        ly = dx*st + (y0-cx.y)*ct
        # Solve for intersection with ellipse x^2/a^2 + y^2/b^2 = 1
        # The line in local space: (lx, ly) + t*(0, 1) direction
        # Actually we need the line direction in local space
        # Let's use two points on the vertical line
        pass

    # Better approach: use two points on the vertical line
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
    
    Each foil is a circle of radius r_foil, centered at distance (radius - r_foil)
    from the rosette center. The foil circle is tangent to the main circle.
    The visible arc of each foil is the part that bulges outward.
    
    Tangent points a, b are where the line from the rosette center c
    is tangent to the foil circle. These points are on the foil circle.
    """
    alpha = 2*math.pi/n
    r_foil = math.sin(alpha/2)/(1+math.sin(alpha/2))*radius
    off = -math.pi/2 if orientation == 'standing' else -math.pi/2 + alpha/2
    arcs = []
    
    for i in range(n):
        ang = i*alpha + off
        # Foil center: distance (radius - r_foil) from rosette center
        fc = Point(center.x + (radius-r_foil)*math.cos(ang),
                   center.y + (radius-r_foil)*math.sin(ang))
        
        # Distance from rosette center to foil center
        d = center.dist(fc)
        if d <= 0 or d <= r_foil:
            continue
        
        # Tangent length from rosette center to foil circle
        tangent_len = math.sqrt(d*d - r_foil*r_foil)
        
        # Angle of foil center from rosette center
        theta = math.atan2(fc.y-center.y, fc.x-center.x)
        
        # Angle between center-to-foil line and tangent line
        phi = math.atan2(r_foil, tangent_len)
        
        # Tangent points a, b (on the foil circle, where tangent touches)
        a = Point(center.x + tangent_len*math.cos(theta-phi),
                  center.y + tangent_len*math.sin(theta-phi))
        b = Point(center.x + tangent_len*math.cos(theta+phi),
                  center.y + tangent_len*math.sin(theta+phi))
        
        if foil_type == 'round':
            # Arc from a to b around fc, taking the long way (outward bulge)
            arcs.append(Arc(a, fc, b))
        else:
            # Pointed foils: displace midpoints along lines a->fc and b->fc
            mp = Point(fc.x + pointedness*(fc.x-a.x), fc.y + pointedness*(fc.y-a.y))
            md = Point(fc.x + pointedness*(fc.x-b.x), fc.y + pointedness*(fc.y-b.y))
            rp, rd = mp.dist(a), md.dist(b)
            t1, t2 = circle_intersection(mp, rp, md, rd)
            tip = t1 if center.dist(t1) < center.dist(t2) else t2
            arcs.append(Arc(a, mp, tip))
            arcs.append(Arc(tip, md, b))
    return arcs


# ─── SVG ────────────────────────────────────────────────────────────────────

def arc_svg(arc: Arc, long_way: bool = False) -> str:
    r = arc.radius()
    a1, a2 = arc.angles()
    cw_span = (a2 - a1) % (2*math.pi)
    if long_way:
        # Take the long way around (for foil cusps that bulge outward)
        # Long way = opposite direction from short way
        if cw_span <= math.pi:
            return f"A {r:.4f} {r:.4f} 0 1 0 {arc.end.x:.4f} {arc.end.y:.4f}"
        else:
            return f"A {r:.4f} {r:.4f} 0 1 1 {arc.end.x:.4f} {arc.end.y:.4f}"
    else:
        # Short way around
        if cw_span <= math.pi:
            return f"A {r:.4f} {r:.4f} 0 0 1 {arc.end.x:.4f} {arc.end.y:.4f}"
        else:
            return f"A {r:.4f} {r:.4f} 0 0 0 {arc.end.x:.4f} {arc.end.y:.4f}"


def path_svg(arcs: List[Arc], close=True) -> str:
    if not arcs:
        return ""
    parts = [f"M {arcs[0].start.x:.4f} {arcs[0].start.y:.4f}"]
    for a in arcs:
        parts.append(arc_svg(a))
    if close:
        parts.append("Z")
    return " ".join(parts)


def arch_hole_path(arch, sill_y):
    """Closed SVG path for a sub-arch hole (opening in the border plane)."""
    left_arc, right_arc = arch
    pL = left_arc.start
    pR = right_arc.end
    parts = [f"M {pL.x:.4f} {pL.y:.4f}"]
    parts.append(arc_svg(left_arc))
    parts.append(arc_svg(right_arc))
    parts.append(f"L {pR.x:.4f} {sill_y:.4f}")
    parts.append(f"L {pL.x:.4f} {sill_y:.4f}")
    parts.append("Z")
    return " ".join(parts)


def render(window, filename):
    margin = 0.5
    w, h = window['width'], window['height']
    hw = w / 2
    sill_y = h
    sub_base = window['sub_base']
    ob = window['outer_border']
    ib = window['inner_border']

    # Compute bounding box from actual geometry
    tip_y = window['outer_arch'][0].end.y
    min_x = -hw - margin
    min_y = tip_y - margin
    max_x = hw + margin
    max_y = h + margin
    vb_w = max_x - min_x
    vb_h = max_y - min_y

    root = ET.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': f'{vb_w*100:.0f}', 'height': f'{vb_h*100:.0f}',
        'viewBox': f'{min_x} {min_y} {vb_w} {vb_h}',
    })

    def path(d, stroke='black', fill='none', sw=0.02, cls='', fill_rule=None, dash=None):
        attrs = {'d': d, 'stroke': stroke, 'fill': fill, 'stroke-width': f'{sw:.4f}'}
        if cls: attrs['class'] = cls
        if fill_rule: attrs['fill-rule'] = fill_rule
        if dash: attrs['stroke-dasharray'] = dash
        ET.SubElement(root, 'path', attrs)

    def line(x1, y1, x2, y2, **kw):
        path(f"M {x1:.4f} {y1:.4f} L {x2:.4f} {y2:.4f}", **kw)

    if ob > 0 or ib > 0:
        # ── Filled-region rendering with thickness ──
        # Single contiguous border plane: outer boundary with holes.
        # Holes = offset sub-arches + offset rosette.

        oa = window['outer_arch']
        o_left, o_right = oa
        pL = o_left.start
        pR = o_right.end

        # Outer boundary: original outer arch + walls + sill
        outer = [f"M {pL.x:.4f} {pL.y:.4f}"]
        outer.append(arc_svg(o_left))
        outer.append(arc_svg(o_right))
        outer.append(f"L {pR.x:.4f} {sill_y:.4f}")
        outer.append(f"L {pL.x:.4f} {sill_y:.4f}")
        outer.append("Z")

        # Inner holes: offset sub-arches
        ls_inner = window['left_sub_inner']
        rs_inner = window['right_sub_inner']
        holes = [arch_hole_path(ls_inner, sill_y),
                 arch_hole_path(rs_inner, sill_y)]

        # Inner hole: offset rosette circle
        if window['rosette']:
            c = window['circle_center']
            r = window['circle_radius']
            r_inner = max(0.01, r - ib)
            holes.append(
                f"M {c.x:.4f} {c.y-r_inner:.4f}"
                f" A {r_inner:.4f} {r_inner:.4f} 0 1 0 {c.x:.4f} {c.y+r_inner:.4f}"
                f" A {r_inner:.4f} {r_inner:.4f} 0 1 0 {c.x:.4f} {c.y-r_inner:.4f} Z"
            )

        border_d = " ".join(outer + holes)
        path(border_d, fill='#ddd', stroke='black', sw=0.01,
             cls='border-plane', fill_rule='evenodd')

        # Foils with proportional stroke
        for arc in window['rosette']:
            path(f"M {arc.start.x:.4f} {arc.start.y:.4f} {arc_svg(arc, long_way=True)}",
                 fill='none', stroke='#666', sw=ib * 0.5 if ib > 0 else 0.015, cls='foil')

        # ── Debug: original prototype construction lines (dash-dot) ──
        oa = window['outer_arch']
        path(path_svg([oa[0], oa[1]]),
             '#888', sw=0.008, cls='debug-outer-arch', dash='4,3')
        for key in ['left_sub', 'right_sub']:
            sa = window[key]
            path(path_svg([sa[0], sa[1]]),
                 '#888', sw=0.008, cls='debug-sub-arch', dash='4,3')
        sw = window['sub_width']
        line(-hw, 0, -hw, sill_y, stroke='#888', sw=0.008, dash='4,3')
        line(hw, 0, hw, sill_y, stroke='#888', sw=0.008, dash='4,3')
        line(-sw, sub_base, -sw, sill_y, stroke='#888', sw=0.008, dash='4,3')
        line(sw, sub_base, sw, sill_y, stroke='#888', sw=0.008, dash='4,3')
        line(0, sub_base, 0, sill_y, stroke='#888', sw=0.008, dash='4,3')
        line(-hw, sill_y, hw, sill_y, stroke='#888', sw=0.008, dash='4,3')
        if window['rosette']:
            c = window['circle_center']
            r = window['circle_radius']
            path(f"M {c.x:.4f} {c.y-r:.4f} A {r:.4f} {r:.4f} 0 1 1 {c.x:.4f} {c.y+r:.4f} A {r:.4f} {r:.4f} 0 1 1 {c.x:.4f} {c.y-r:.4f}",
                 '#888', sw=0.008, cls='debug-rosette', dash='4,3')

    else:
        # ── Original line-based rendering (no thickness) ──

        # Outer arch
        oa = window['outer_arch']
        path(path_svg([oa[0], oa[1]]),
             'black', sw=0.025, cls='outer-arch')

        # Sub-arches
        for key in ['left_sub', 'right_sub']:
            sa = window[key]
            path(path_svg([sa[0], sa[1]]),
                 '#444', sw=0.02, cls='sub-arch')

        # Vertical segments
        sw = window['sub_width']
        arch_y = 0

        line(-hw, arch_y, -hw, sill_y, stroke='black', sw=0.025)
        line(hw, arch_y, hw, sill_y, stroke='black', sw=0.025)
        line(-sw, sub_base, -sw, sill_y, stroke='#444', sw=0.02)
        line(sw, sub_base, sw, sill_y, stroke='#444', sw=0.02)
        line(0, sub_base, 0, sill_y, stroke='#444', sw=0.02)
        line(-hw, sill_y, hw, sill_y, stroke='black', sw=0.025)

        # Rosette circle
        if window['rosette']:
            c = window['circle_center']
            r = window['circle_radius']
            path(f"M {c.x:.4f} {c.y-r:.4f} A {r:.4f} {r:.4f} 0 1 1 {c.x:.4f} {c.y+r:.4f} A {r:.4f} {r:.4f} 0 1 1 {c.x:.4f} {c.y-r:.4f}",
                 '#666', sw=0.02, cls='rosette-circle')

        # Foils
        for arc in window['rosette']:
            path(f"M {arc.start.x:.4f} {arc.start.y:.4f} {arc_svg(arc, long_way=True)}",
                 '#666', sw=0.015, cls='foil')

    tree = ET.ElementTree(root)
    tree.write(filename, encoding='utf-8', xml_declaration=True)
    print(f"  -> {filename}")


# ─── Builder ────────────────────────────────────────────────────────────────

def build_window(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
                 n_foils=3, foil_type='round', pointedness=1.15,
                 orientation='standing',
                 outer_border=0.0, inner_border=0.0):
    """
    Build a Gothic window.
    
    Coordinate system: y=0 at arch base (top of vertical segments).
    Arch goes upward (negative y). Vertical segments go downward (positive y).
    
    outer_border: border width between outer arch and interior (shrinks outer arch inward).
    inner_border: border width between interior regions (shrinks sub-arches and rosette inward).
    """
    hw = width / 2
    sw = hw  # sub-arch half-width (each sub-window is half the main window width)
    sub_base = sub_offset  # sub-arch base is below the main arch base

    # Outer arch: base at y=0
    pL = Point(-hw, 0)
    pR = Point(hw, 0)
    outer_arch = pointed_arch(pL, pR, excess)

    # Offset outer arch (inner boundary of outer frame)
    if outer_border > 0:
        outer_arch_inner = offset_pointed_arch(pL, pR, excess, outer_border)
    else:
        outer_arch_inner = outer_arch

    # Sub-arches: base at y=sub_base
    left_sub = pointed_arch(Point(-sw, sub_base), Point(0, sub_base), excess)
    right_sub = pointed_arch(Point(0, sub_base), Point(sw, sub_base), excess)

    # Offset sub-arches inward (inner boundary of sub-arch frames)
    if inner_border > 0:
        left_sub_inner = offset_pointed_arch(Point(-sw, sub_base), Point(0, sub_base), excess, inner_border)
        right_sub_inner = offset_pointed_arch(Point(0, sub_base), Point(sw, sub_base), excess, inner_border)
    else:
        left_sub_inner = left_sub
        right_sub_inner = right_sub

    # Rosette center via ellipse intersection
    # Use the arcs that face the center: outer arch right arc (center=mL)
    # and right sub-arch left arc (center=mR) — symmetric around x=0
    _, ro = outer_arch
    ls, _ = right_sub
    center = ellipse_line_intersection(ro.center, ls.center,
                                        ro.radius() + ls.radius(), 0)
    if center is None:
        center = Point(0, -width*0.3)

    # Rosette radius: distance from center to outer arch circle
    r_circle = ro.radius() - center.dist(ro.center)
    r_circle = max(0.01, r_circle)

    if n_foils > 0:
        rosette = multi_foil_rosette(center, r_circle, n_foils,
                                      foil_type, pointedness, orientation)
    else:
        rosette = []

    return {
        'width': width,
        'height': height,
        'sub_base': sub_base,
        'sub_width': sw,
        'outer_arch': outer_arch,
        'outer_arch_inner': outer_arch_inner,
        'left_sub': left_sub,
        'left_sub_inner': left_sub_inner,
        'right_sub': right_sub,
        'right_sub_inner': right_sub_inner,
        'circle_center': center,
        'circle_radius': r_circle,
        'rosette': rosette,
        'outer_border': outer_border,
        'inner_border': inner_border,
    }


def main():
    configs = [
        ("gothic_window_simple.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=0)),
        ("gothic_window_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=3, foil_type='round', orientation='standing')),
        ("gothic_window_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=4, foil_type='round', orientation='standing')),
        ("gothic_window_lying_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.0,
              n_foils=4, foil_type='round', orientation='lying')),
        # With thickness (offset curves)
        ("gothic_window_thick_simple.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=0, outer_border=0.15, inner_border=0.08)),
        ("gothic_window_thick_trefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=3, foil_type='round', orientation='standing',
              outer_border=0.15, inner_border=0.08)),
        ("gothic_window_thick_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=4, foil_type='round', orientation='standing',
              outer_border=0.15, inner_border=0.08)),
        ("gothic_window_thick_lying_quadrefoil.svg",
         dict(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
              n_foils=4, foil_type='round', orientation='lying',
              outer_border=0.15, inner_border=0.08)),
    ]

    for fname, kw in configs:
        print(f"Generating {fname} ...")
        w = build_window(**kw)
        render(w, fname)

    print("\nDone.")


if __name__ == '__main__':
    main()
