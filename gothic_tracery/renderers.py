"""
Renderers — consume window geometry and produce SVG output files.
"""

import math
import xml.etree.ElementTree as ET
from typing import List

from .geometry import Point, Arc, pointed_arch, circle_intersection, offset_point
from .types import WindowGeometry, ComposedWindow, WindowPane, RosetteInstance


# ─── SVG helpers ──────────────────────────────────────────────────────────

def arc_svg(arc: Arc, long_way: bool = False) -> str:
    r = arc.radius()
    # If the arc carries an explicit sweep flag, use it directly and compute
    # large_arc_flag from the angular span in that direction.
    if arc.sweep is not None:
        a1, a2 = arc.angles()
        if arc.sweep == 0:
            span = (a1 - a2) % (2 * math.pi)
        else:
            span = (a2 - a1) % (2 * math.pi)
        large = 1 if span > math.pi else 0
        return f"A {r:.4f} {r:.4f} 0 {large} {arc.sweep} {arc.end.x:.4f} {arc.end.y:.4f}"
    a1, a2 = arc.angles()
    cw_span = (a2 - a1) % (2 * math.pi)
    if long_way:
        if cw_span <= math.pi:
            return f"A {r:.4f} {r:.4f} 0 1 0 {arc.end.x:.4f} {arc.end.y:.4f}"
        else:
            return f"A {r:.4f} {r:.4f} 0 1 1 {arc.end.x:.4f} {arc.end.y:.4f}"
    else:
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


def _arch_tip(arcs):
    return arcs[len(arcs) // 2].start


def _circle_arc_svg(cx, cy, r, from_angle, to_angle, ccw=False):
    """Return SVG arc string for a circular arc from from_angle to to_angle."""
    sx = cx + r * math.cos(from_angle)
    sy = cy + r * math.sin(from_angle)
    ex = cx + r * math.cos(to_angle)
    ey = cy + r * math.sin(to_angle)
    sweep = 1 if ccw else 0
    large = 0
    return (f"A {r:.4f} {r:.4f} 0 {large} {sweep} {ex:.4f} {ey:.4f}")


def _offset_triangle_boundary(boundaries, delta):
    """Offset a closed triangle of 3 boundary arcs by delta (true perpendicular).

    Keeps the original arc centers, adjusts radii by delta, and recomputes
    each vertex as the intersection of the two offset circles meeting there
    — same technique as _offset_arch_continuous but for 3 arcs.
    """
    r = boundaries[0].radius()
    r_new = r + delta
    c0 = boundaries[0].center  # top vertex (mT)
    c1 = boundaries[1].center  # left vertex (pL)
    c2 = boundaries[2].center  # right vertex (pR)

    def _pick(q1, q2, ref):
        return q1 if q1.dist(ref) < q2.dist(ref) else q2

    v0, tmp0 = circle_intersection(c1, r_new, c2, r_new)
    v1, tmp1 = circle_intersection(c2, r_new, c0, r_new)
    v2, tmp2 = circle_intersection(c0, r_new, c1, r_new)

    v0 = _pick(v0, tmp0, c0)
    v1 = _pick(v1, tmp1, c1)
    v2 = _pick(v2, tmp2, c2)

    return [
        Arc(v1, c0, v2, boundaries[0].long_way),
        Arc(v2, c1, v0, boundaries[1].long_way),
        Arc(v0, c2, v1, boundaries[2].long_way),
    ]


def _offset_cutout_path(cutout_path, delta):
    """Offset a closed cutout path by delta (positive = outward).

    Each arc's radius changes by delta, start/end points move radially,
    and joint points are recomputed as circle-circle intersections to
    keep the path closed.
    """
    n = len(cutout_path)
    if n == 0:
        return []

    new_arcs = []
    for a in cutout_path:
        r_new = max(0.001, a.radius() + delta)
        new_start = offset_point(a.start, a.center, delta)
        new_end = offset_point(a.end, a.center, delta)
        new_arcs.append(Arc(new_start, a.center, new_end, a.long_way, a.sweep))

    for i in range(n):
        j = (i + 1) % n
        c1 = new_arcs[i].center
        c2 = new_arcs[j].center
        r1 = new_arcs[i].radius()
        r2 = new_arcs[j].radius()
        q1, q2 = circle_intersection(c1, r1, c2, r2)
        if abs(q1.x) < 1e-12 and abs(q1.y) < 1e-12:
            continue
        joint = cutout_path[i].end
        new_joint = q1 if q1.dist(joint) < q2.dist(joint) else q2
        new_arcs[i] = Arc(new_arcs[i].start, new_arcs[i].center, new_joint,
                          new_arcs[i].long_way, new_arcs[i].sweep)
        new_arcs[j] = Arc(new_joint, new_arcs[j].center, new_arcs[j].end,
                          new_arcs[j].long_way, new_arcs[j].sweep)

    return new_arcs


def _offset_arch_continuous(arcs, delta):
    """Offset a pointed arch by delta, producing a continuous offset arch.

    Keeps the original arc centers, adjusts radii by delta, and recomputes
    the tip as the intersection of the two offset circles.  This gives
    true perpendicular offsets without creating a gap at the tip.
    """
    left, right = arcs
    mL = right.center
    mR = left.center
    r_new = left.radius() + delta
    q1, q2 = circle_intersection(mL, r_new, mR, r_new)
    tip = q1 if q1.y < q2.y else q2
    new_pL = offset_point(left.start, mR, delta)
    new_pR = offset_point(right.end, mL, delta)
    return [Arc(new_pL, mR, tip, left.long_way),
            Arc(tip, mL, new_pR, right.long_way)]


def _build_frame_path(x_left, x_right, base_y, sill_y, excess,
                       outer_delta, inner_delta):
    """Build an evenodd-filled SVG path for a structural frame band.

    The band is bounded by an outer offset arch (offset outward by outer_delta)
    and an inner offset arch (offset inward by inner_delta), connected by
    vertical side walls at x_left and x_right, and a sill at sill_y.
    Offsets are true perpendicular via _offset_arch_continuous.
    """
    center_arch = pointed_arch(Point(x_left, base_y), Point(x_right, base_y), excess)
    outer = _offset_arch_continuous(center_arch, outer_delta)
    inner = _offset_arch_continuous(center_arch, inner_delta)

    parts = [f"M {outer[0].start.x:.4f} {outer[0].start.y:.4f}"]
    for a in outer:
        parts.append(arc_svg(a))
    parts.append(f"L {outer[-1].end.x:.4f} {sill_y:.4f}")
    parts.append(f"L {outer[0].start.x:.4f} {sill_y:.4f}")
    parts.append(f"L {outer[0].start.x:.4f} {outer[0].start.y:.4f}")

    parts.append(f"L {inner[0].start.x:.4f} {inner[0].start.y:.4f}")
    parts.append(f"L {inner[0].start.x:.4f} {sill_y:.4f}")
    parts.append(f"L {inner[-1].end.x:.4f} {sill_y:.4f}")
    parts.append(f"L {inner[-1].end.x:.4f} {inner[-1].end.y:.4f}")
    rev = list(reversed(inner))
    for a in rev:
        rev_arc = Arc(a.end, a.center, a.start, a.long_way)
        parts.append(arc_svg(rev_arc))
    parts.append("Z")

    return " ".join(parts)


# ─── SVGRenderer ──────────────────────────────────────────────────────────

class SVGRenderer:
    """Produces SVG output from window geometry."""

    def render(self, win, output_path):
        if win.thickness > 0:
            self._render_thick(win, output_path)
        else:
            self._render_thin(win, output_path)

    def _make_root(self, win):
        margin = 0.5
        w, h = win.width, win.height
        hw = w / 2
        tip_y = _arch_tip(win.outer_arch).y
        min_x = -hw - margin
        min_y = tip_y - margin
        max_x = hw + margin
        max_y = h + margin
        vb_w = max_x - min_x
        vb_h = max_y - min_y
        root = ET.Element('svg', {
            'xmlns': 'http://www.w3.org/2000/svg',
            'width': f'{vb_w * 100:.0f}', 'height': f'{vb_h * 100:.0f}',
            'viewBox': f'{min_x} {min_y} {vb_w} {vb_h}',
        })
        return root, hw, h

    def _path(self, root, d, stroke='black', fill='none', sw=0.02, cls='', fill_rule=None, dash=None):
        attrs = {'d': d, 'stroke': stroke, 'fill': fill, 'stroke-width': f'{sw:.4f}'}
        if cls: attrs['class'] = cls
        if fill_rule: attrs['fill-rule'] = fill_rule
        if dash: attrs['stroke-dasharray'] = dash
        ET.SubElement(root, 'path', attrs)

    def _line(self, root, x1, y1, x2, y2, **kw):
        self._path(root, f"M {x1:.4f} {y1:.4f} L {x2:.4f} {y2:.4f}", **kw)

    # ── Thin mode — walk the tree to draw strokes ────────────────────────

    def _render_thin(self, win, output_path):
        root, hw, sill_y = self._make_root(win)
        p = self._path
        l = self._line

        self._draw_node_thin(root, win.root, win)

        l(root, -hw, 0, -hw, sill_y, stroke='black', sw=0.025)
        l(root, hw, 0, hw, sill_y, stroke='black', sw=0.025)
        l(root, -hw, sill_y, hw, sill_y, stroke='black', sw=0.025)

        self._render_debug(root, win)

        ET.ElementTree(root).write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"  -> {output_path}")

    def _draw_node_thin(self, root, node, win):
        p = self._path
        l = self._line

        if isinstance(node, ComposedWindow):
            p(root, path_svg(node.outer_arch, close=False), 'black', sw=0.025, cls='outer-arch')

            for inst in node.rosette_instances:
                if inst.radius > 0.01 and not inst.boundary_arcs:
                    cx, cy, r = inst.center.x, inst.center.y, inst.radius
                    d = (f"M {cx-r:.4f} {cy:.4f} "
                         f"A {r:.4f} {r:.4f} 0 1 0 {cx+r:.4f} {cy:.4f} "
                         f"A {r:.4f} {r:.4f} 0 1 0 {cx-r:.4f} {cy:.4f}")
                    p(root, d, 'black', sw=0.025, cls='rosette-circle')

                if inst.cutout_path:
                    cut_d = path_svg(inst.cutout_path, close=True)
                    if cut_d:
                        p(root, cut_d, '#888', sw=0.01, cls='cutout-path')

                if inst.boundary_arcs:
                    p(root, path_svg(inst.boundary_arcs),
                      '#444', sw=0.02, cls='convex-triangle')

            for child in node.children:
                self._draw_node_thin(root, child, win)

                if child != node.children[-1]:
                    right_x = child.x_right
                    base_y = node.outer_arch[0].start.y
                    l(root, right_x, base_y,
                      right_x, child.sill_y, stroke='#444', sw=0.02)

        elif isinstance(node, WindowPane):
            p(root, path_svg(node.arch, close=False), '#444', sw=0.02, cls='sub-arch')

            for cusp_arcs in node.cutouts:
                for a in cusp_arcs:
                    p(root, f"M {a.start.x:.4f} {a.start.y:.4f} {arc_svg(a, a.long_way)}",
                      '#555', sw=0.015, cls='cusp')

    # ── Thick mode — filled stone frames with offset paths ───────────────

    def _render_thick(self, win, output_path):
        root, hw, sill_y = self._make_root(win)
        p = self._path

        self._draw_node_thick(root, win.root, win, level=0)

        self._render_debug(root, win)

        ET.ElementTree(root).write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"  -> {output_path}")

    def _draw_node_thick(self, root, node, win, level=0):
        p = self._path
        t = win.thickness

        if isinstance(node, ComposedWindow):
            base_y = node.outer_arch[0].start.y

            # Root level uses asymmetric offset (full t outward, t/2 inward)
            if level == 0:
                outer_delta = t
                inner_delta = -t * 0.5
            else:
                outer_delta = t * 0.5
                inner_delta = -t * 0.5

            frame_d = _build_frame_path(
                node.x_left, node.x_right, base_y, node.sill_y,
                win.excess, outer_delta, inner_delta
            )
            p(root, frame_d, stroke='none', fill='#333', fill_rule='evenodd',
              cls=f'composed-frame-l{level}')

            # Draw rosette elements inside the inner opening
            for inst in node.rosette_instances:
                if inst.radius > 0.01 and not inst.boundary_arcs:
                    cx, cy, r = inst.center.x, inst.center.y, inst.radius
                    t_ros = t * 0.5

                    # Main rosette ring: outer circle + inner circle, evenodd fill
                    outer_r = r + t_ros
                    inner_r = r - t_ros
                    outer_c = (f"M {cx-outer_r:.4f} {cy:.4f} "
                               f"A {outer_r:.4f} {outer_r:.4f} 0 1 0 {cx+outer_r:.4f} {cy:.4f} "
                               f"A {outer_r:.4f} {outer_r:.4f} 0 1 0 {cx-outer_r:.4f} {cy:.4f}")
                    inner_c = (f"M {cx-inner_r:.4f} {cy:.4f} "
                               f"A {inner_r:.4f} {inner_r:.4f} 0 1 1 {cx+inner_r:.4f} {cy:.4f} "
                               f"A {inner_r:.4f} {inner_r:.4f} 0 1 1 {cx-inner_r:.4f} {cy:.4f}")
                    p(root, outer_c + " " + inner_c,
                      stroke='none', fill='#333', fill_rule='evenodd',
                      cls='rosette-ring')

                    if inst.cutout_path and inst.cutout_radius > 0:
                        r_foil = inst.cutout_radius
                        n_foils = len(inst.arcs)
                        if n_foils >= 3:
                            R_outer = r + t_ros
                            ratio_outer = (r_foil + t_ros) / R_outer
                            R_inner = r - t_ros
                            ratio_inner = (r_foil - t_ros) / R_inner
                            min_ratio = math.sin(math.pi / n_foils) / (1 + math.sin(math.pi / n_foils)) + 1e-12

                        if n_foils >= 3 and ratio_outer >= min_ratio and ratio_inner >= min_ratio:
                            from .geometry import multi_foil_rosette
                            _, _, outer_cp = multi_foil_rosette(inst.center, R_outer, n_foils, ratio_outer)
                            _, _, inner_cp = multi_foil_rosette(inst.center, R_inner, n_foils, ratio_inner)
                            if not outer_cp or not inner_cp:
                                outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)
                                inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)
                        else:
                            outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)
                            inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)

                        outer_d = path_svg(outer_cp, close=True)
                        inner_parts = [f"M {inner_cp[0].start.x:.4f} {inner_cp[0].start.y:.4f}"]
                        for a in reversed(inner_cp):
                            rev = Arc(a.end, a.center, a.start, a.long_way,
                                      1 - a.sweep if a.sweep is not None else None)
                            inner_parts.append(arc_svg(rev))
                        inner_parts.append("Z")
                        p(root, outer_d + " " + " ".join(inner_parts),
                          stroke='none', fill='#333', fill_rule='evenodd',
                          cls='cutout-frame')

                if inst.boundary_arcs:
                    t_ros = t * 0.5
                    outer = _offset_triangle_boundary(inst.boundary_arcs, t_ros)
                    inner = _offset_triangle_boundary(inst.boundary_arcs, -t_ros)
                    outer_parts = [f"M {outer[0].start.x:.4f} {outer[0].start.y:.4f}"]
                    for a in outer:
                        outer_parts.append(arc_svg(a))
                    inner_parts = [f"M {inner[0].start.x:.4f} {inner[0].start.y:.4f}"]
                    for a in reversed(inner):
                        rev = Arc(a.end, a.center, a.start, a.long_way)
                        inner_parts.append(arc_svg(rev))
                    p(root, " ".join(outer_parts + inner_parts + ["Z"]),
                      stroke='none', fill='#333', fill_rule='evenodd',
                      cls='convex-triangle-ring')

            # Recurse into children
            for child in node.children:
                self._draw_node_thick(root, child, win, level + 1)

                # Mullions between siblings at this level
                if child != node.children[-1]:
                    right_x = child.x_right
                    t_mull = t * 0.5
                    p(root, f"M {right_x:.4f} {base_y:.4f} "
                            f"L {right_x:.4f} {child.sill_y:.4f}",
                      stroke='#333', fill='none', sw=t_mull, cls='mullion')

        elif isinstance(node, WindowPane):
            base_y = node.arch[0].start.y
            sill_y = node.sill_y

            half = t * 0.5
            frame_d = _build_frame_path(
                node.x_left, node.x_right, base_y, sill_y,
                win.excess, half, -half
            )

            # Cusps from inner offset arch (continuous perpendicular offset)
            from .geometry import generate_pane_cusps
            pane_center = pointed_arch(Point(node.x_left, base_y), Point(node.x_right, base_y), win.excess)
            inner_arch = _offset_arch_continuous(pane_center, -half)
            inner_cusps = generate_pane_cusps(inner_arch, node.x_left, node.x_right,
                                               len(node.cutouts) if node.cutouts else 0)

            parts = [frame_d]
            for cusp_group in inner_cusps:
                if not cusp_group:
                    continue
                cusp_parts = [f"M {cusp_group[0].start.x:.4f} {cusp_group[0].start.y:.4f}"]
                for a in cusp_group:
                    cusp_parts.append(arc_svg(a, a.long_way))
                cusp_parts.append("Z")
                parts.append(" ".join(cusp_parts))

            d = " ".join(parts)
            p(root, d, stroke='none', fill='#333', fill_rule='evenodd',
              cls=f'pane-frame-l{level}')

    def _render_debug(self, root, win):
        di = win.debug_info
        if di is None:
            return
        p = self._path
        l = self._line

        for circ in di.circles:
            cx, cy, r = circ.cx, circ.cy, circ.r
            d = (f"M {cx-r:.4f} {cy:.4f} "
                 f"A {r:.4f} {r:.4f} 0 1 0 {cx+r:.4f} {cy:.4f} "
                 f"A {r:.4f} {r:.4f} 0 1 0 {cx-r:.4f} {cy:.4f}")
            p(root, d, stroke=circ.color, sw=0.008, dash='0.06,0.08', cls='debug-circle')

        for line in di.lines:
            l(root, line.x1, line.y1, line.x2, line.y2,
              stroke=line.color, sw=0.008, dash='0.06,0.08', cls='debug-line')

        for arc in di.arcs:
            dx = arc.sx - arc.cx
            dy = arc.sy - arc.cy
            r = math.hypot(dx, dy)
            a1 = math.atan2(arc.sy - arc.cy, arc.sx - arc.cx)
            a2 = math.atan2(arc.ey - arc.cy, arc.ex - arc.cx)
            cw_span = (a2 - a1) % (2 * math.pi)
            if cw_span <= math.pi:
                d = f"M {arc.sx:.4f} {arc.sy:.4f} A {r:.4f} {r:.4f} 0 0 1 {arc.ex:.4f} {arc.ey:.4f}"
            else:
                d = f"M {arc.sx:.4f} {arc.sy:.4f} A {r:.4f} {r:.4f} 0 0 0 {arc.ex:.4f} {arc.ey:.4f}"
            p(root, d, stroke=arc.color, sw=0.008, dash='0.06,0.08', cls='debug-arc')

        for pt in di.points:
            s = 0.02
            x, y = pt.x, pt.y
            p(root, f"M {x-s:.4f} {y-s:.4f} L {x+s:.4f} {y+s:.4f}",
              stroke=pt.color, sw=0.008, cls='debug-point')
            p(root, f"M {x-s:.4f} {y+s:.4f} L {x+s:.4f} {y-s:.4f}",
              stroke=pt.color, sw=0.008, cls='debug-point')
            label = pt.name
            tx = x + 0.04
            ty = y - 0.04
            ET.SubElement(root, 'rect', {
                'x': f'{tx:.4f}', 'y': f'{ty-0.07:.4f}',
                'width': f'{len(label)*0.065:.4f}', 'height': '0.10',
                'fill': 'white', 'fill-opacity': '0.85',
                'rx': '0.015', 'ry': '0.015',
            })
            ET.SubElement(root, 'text', {
                'x': f'{tx:.4f}', 'y': f'{ty:.4f}',
                'fill': pt.color, 'font-size': '0.10',
                'font-family': 'monospace', 'font-weight': 'bold',
            }).text = label


# ─── DXFRenderer (stub) ───────────────────────────────────────────────────

class DXFRenderer:
    def render(self, win, output_path):
        raise NotImplementedError("DXFRenderer not yet implemented")


class OpenSCADRenderer:
    def render(self, win, output_path):
        raise NotImplementedError("OpenSCADRenderer not yet implemented")
