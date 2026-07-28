"""
Renderers — consume window geometry and produce SVG output files.
"""

import math
import xml.etree.ElementTree as ET
from typing import List

from .debug import DebugRecorder, DebugRole, ROLE_COLORS
from .geometry import Point, Arc, pointed_arch, circle_intersection, offset_point, _cusp_open_path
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

    Each arc's radius changes by delta, start/end points move radially.
    Joints between adjacent offset circles are found via circle-circle
    intersection where they exist.  When offset circles don't intersect
    (delta negative enough to push adjacent circles apart), each arc
    keeps its independently-offset end/start positions and a connecting
    arc centered at the centroid bridges the gap — mirroring the 2n-arc
    structure used by multi_foil_rosette for 3-foil layouts.
    """
    n = len(cutout_path)
    if n == 0:
        return []

    cx = sum(a.center.x for a in cutout_path) / n
    cy = sum(a.center.y for a in cutout_path) / n
    centroid = Point(cx, cy)

    # Determine joint disposition for each adjacent pair (i, i+1)
    # 'end' = arc i's endpoint, 'start' = arc i+1's startpoint.
    # Non-gap: both use the same merged point (circle intersection).
    # Gap: independent offsets + a connecting arc between them.
    pair_ends = []
    for i in range(n):
        j = (i + 1) % n
        c1 = cutout_path[i].center
        c2 = cutout_path[j].center
        r1 = max(0.001, cutout_path[i].radius() + delta)
        r2 = max(0.001, cutout_path[j].radius() + delta)
        q1, q2 = circle_intersection(c1, r1, c2, r2)
        joint = cutout_path[i].end
        if abs(q1.x) < 1e-12 and abs(q1.y) < 1e-12:
            point_i = offset_point(joint, c1, delta)
            point_j = offset_point(joint, c2, delta)
            pair_ends.append((point_i, point_j, True))
        else:
            merged = q1 if q1.dist(joint) < q2.dist(joint) else q2
            pair_ends.append((merged, merged, False))

    result = []
    for i in range(n):
        a = cutout_path[i]
        r_new = max(0.001, a.radius() + delta)
        prev_end, prev_start, prev_gap = pair_ends[(i - 1) % n]
        curr_end, curr_start, curr_gap = pair_ends[i]

        # Arc i's start comes from the previous pair, its end from the current
        start_i = prev_start if prev_gap else prev_end
        end_i = curr_end

        result.append(Arc(start_i, a.center, end_i, a.long_way, a.sweep))

        if curr_gap:
            # Connecting arc centered at the centroid bridges the gap
            result.append(Arc(curr_end, centroid, curr_start, long_way=False))

    return result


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


def _walk_rosettes(node):
    """Recursively yield all (ComposedWindow, RosetteInstance) pairs."""
    from .types import ComposedWindow
    if isinstance(node, ComposedWindow):
        for inst in node.rosette_instances:
            yield node, inst
        for child in node.children:
            yield from _walk_rosettes(child)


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

                if inst.boundary_arcs and inst.cutout_radius > 0.01:
                    if inst.cutout_path:
                        cut_d = path_svg(inst.cutout_path, close=True)
                        if cut_d:
                            p(root, cut_d, '#888', sw=0.01, cls='cutout-path')
                    if not inst.cutout_path:
                        cx, cy, cr = inst.center.x, inst.center.y, inst.cutout_radius
                        d = (f"M {cx-cr:.4f} {cy:.4f} "
                             f"A {cr:.4f} {cr:.4f} 0 1 0 {cx+cr:.4f} {cy:.4f} "
                             f"A {cr:.4f} {cr:.4f} 0 1 0 {cx-cr:.4f} {cy:.4f}")
                        p(root, d, 'black', sw=0.025, cls='rosette-circle')

                if inst.cutout_path and not inst.boundary_arcs:
                    cut_d = path_svg(inst.cutout_path, close=True)
                    if cut_d:
                        p(root, cut_d, '#888', sw=0.01, cls='cutout-path')

                if inst.boundary_arcs:
                    p(root, path_svg(inst.boundary_arcs),
                      '#444', sw=0.02, cls='convex-triangle')
                    if not inst.cutout_path and inst.arcs:
                        foil_parts = [f"M {inst.arcs[0].start.x:.4f} {inst.arcs[0].start.y:.4f}"]
                        for a in inst.arcs:
                            foil_parts.append(arc_svg(a, a.long_way))
                        foil_parts.append("Z")
                        p(root, " ".join(foil_parts), '#888', sw=0.01, cls='foil-path')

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
                if not cusp_arcs:
                    continue
                cusp_parts = [f"M {cusp_arcs[0].start.x:.4f} {cusp_arcs[0].start.y:.4f}"]
                for a in cusp_arcs:
                    cusp_parts.append(arc_svg(a, a.long_way))
                p(root, " ".join(cusp_parts), '#555', sw=0.015, cls='cusp')

    # ── Thick mode — filled stone frames with offset paths ───────────────

    def _render_thick(self, win, output_path):
        root, hw, sill_y = self._make_root(win)
        p = self._path

        # Expand viewBox on the right for debug legend
        if win.debug_info is not None:
            extra_right = 1.8
            margin = 0.5
            tip_y = _arch_tip(win.outer_arch).y
            min_x = -hw - margin
            min_y = tip_y - margin
            vb_w = (hw + margin + extra_right) - min_x
            vb_h = (win.height + margin) - min_y
            root.set('viewBox', f'{min_x} {min_y} {vb_w} {vb_h}')

        thick_debug = DebugRecorder(active=win.debug_info is not None)
        self._draw_node_thick(root, win.root, win, level=0, thick_debug=thick_debug)

        if thick_debug.active and win.debug_info is not None:
            di = thick_debug.to_debug_info()
            win.debug_info.points.extend(di.points)
            win.debug_info.circles.extend(di.circles)
            win.debug_info.lines.extend(di.lines)
            win.debug_info.arcs.extend(di.arcs)

        self._render_debug(root, win)

        if win.debug_info is not None:
            self._render_thick_rosette_debug(root, win)

        ET.ElementTree(root).write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"  -> {output_path}")

    def _draw_node_thick(self, root, node, win, level=0, thick_debug=None):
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
                            max_ratio = 0.7

                        from .geometry import multi_foil_rosette
                        if n_foils >= 3 and min_ratio <= ratio_outer <= max_ratio:
                            _, _, outer_cp = multi_foil_rosette(inst.center, R_outer, n_foils, ratio_outer, skip_normalize=True)
                            if not outer_cp:
                                outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)
                        else:
                            outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)

                        if n_foils >= 3 and min_ratio <= ratio_inner <= max_ratio:
                            _, _, inner_cp = multi_foil_rosette(inst.center, R_inner, n_foils, ratio_inner, skip_normalize=True)
                            if not inner_cp:
                                inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)
                        else:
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

                    if inst.cutout_path and inst.cutout_radius > 0:
                        outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)
                        inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)
                        outer_parts = [f"M {outer_cp[0].start.x:.4f} {outer_cp[0].start.y:.4f}"]
                        for a in outer_cp:
                            outer_parts.append(arc_svg(a, a.long_way))
                        outer_parts.append("Z")
                        inner_parts = [f"M {inner_cp[0].start.x:.4f} {inner_cp[0].start.y:.4f}"]
                        for a in reversed(inner_cp):
                            rev = Arc(a.end, a.center, a.start, a.long_way,
                                      1 - a.sweep if a.sweep is not None else None)
                            inner_parts.append(arc_svg(rev, rev.long_way))
                        inner_parts.append("Z")
                        p(root, " ".join(outer_parts + inner_parts),
                          stroke='none', fill='#333', fill_rule='evenodd',
                          cls='cutout-frame')

            # Recurse into children
            for child in node.children:
                self._draw_node_thick(root, child, win, level + 1, thick_debug=thick_debug)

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

            # Build offset cusp paths using the 3/6-arc central-circle construction
            cg = node.cusp_geometry  # CuspGeometry or None
            if cg is not None:
                cusp_r  = cg.cusp_r
                r_outer = cusp_r + half
                r_inner = max(0.001, cusp_r - half)
                r_arch_outer = cg.r_arch + half
                r_arch_inner = max(0.001, cg.r_arch - half)

                def _arch_cusp_ep(arch_center, r_arch_off, cusp_center, r_cusp_off):
                    """Intersection of offset arch circle × offset cusp circle.
                    Returns the point closer to the cusp center (inside the arch)."""
                    p1, p2 = circle_intersection(arch_center, r_arch_off,
                                                 cusp_center, r_cusp_off)
                    if abs(p1.x) < 1e-12 and abs(p1.y) < 1e-12:
                        # Circles may be internally tangent (cusp sits inside
                        # arch).  Compute the point on the arch circle in the
                        # direction of the cusp center.
                        v = Point(cusp_center.x - arch_center.x,
                                  cusp_center.y - arch_center.y)
                        nd = math.hypot(v.x, v.y)
                        if nd < 1e-12:
                            return None
                        return Point(arch_center.x + r_arch_off * v.x / nd,
                                     arch_center.y + r_arch_off * v.y / nd)
                    return p1 if p1.dist(cusp_center) < p2.dist(cusp_center) else p2

                left_ep_outer  = _arch_cusp_ep(cg.mR, r_arch_outer, cg.Cl, r_outer)
                right_ep_outer = _arch_cusp_ep(cg.mL, r_arch_outer, cg.Cr, r_outer)
                left_ep_inner  = _arch_cusp_ep(cg.mR, r_arch_inner, cg.Cl, r_inner)
                right_ep_inner = _arch_cusp_ep(cg.mL, r_arch_inner, cg.Cr, r_inner)

                outer_arcs = (
                    _cusp_open_path(cg.Cl, cg.Ct, cg.Cr, r_outer,
                                    left_ep_outer, right_ep_outer)
                    if left_ep_outer and right_ep_outer else []
                )
                inner_arcs = (
                    _cusp_open_path(cg.Cl, cg.Ct, cg.Cr, r_inner,
                                    left_ep_inner, right_ep_inner)
                    if left_ep_inner and right_ep_inner else []
                )

                if outer_arcs and inner_arcs:
                    # Single continuous path: outer arcs → L to inner → reversed inner → L to outer
                    parts = [f"M {outer_arcs[0].start.x:.4f} {outer_arcs[0].start.y:.4f}"]
                    for a in outer_arcs:
                        parts.append(arc_svg(a, a.long_way))
                    # Vertical closing: outer right → inner right
                    parts.append(f"L {inner_arcs[-1].end.x:.4f} {inner_arcs[-1].end.y:.4f}")
                    # Reversed inner arcs (right to left)
                    for a in reversed(inner_arcs):
                        rev = Arc(a.end, a.center, a.start, a.long_way,
                                  1 - a.sweep if a.sweep is not None else None)
                        parts.append(arc_svg(rev, rev.long_way))
                    # Vertical closing: inner left → outer left
                    parts.append(f"L {outer_arcs[0].start.x:.4f} {outer_arcs[0].start.y:.4f}")
                    parts.append("Z")
                    parts = [frame_d, " ".join(parts)]
                else:
                    parts = [frame_d]

                if thick_debug and thick_debug.active:
                    cnames = ['Cl', 'Ct', 'Cr']
                    cusp_centers = [cg.Cl, cg.Ct, cg.Cr]
                    centroid = Point(
                        (cg.Cl.x + cg.Ct.x + cg.Cr.x) / 3.0,
                        (cg.Cl.y + cg.Ct.y + cg.Cr.y) / 3.0,
                    )
                    # Cusp circles at all three levels
                    for cc in cusp_centers:
                        thick_debug.circle(cc, cusp_r,  'center_line')
                        thick_debug.circle(cc, r_outer, 'outer_offset')
                        thick_debug.circle(cc, r_inner, 'inner_offset')
                    # Central circle at all three levels
                    thick_debug.circle(centroid, cusp_r,  'center_line')
                    thick_debug.circle(centroid, r_outer, 'outer_offset')
                    thick_debug.circle(centroid, r_inner, 'inner_offset')
                    thick_debug.point('C0', centroid, 'center_line')
                    # Arch × cusp endpoints
                    for r_cusp_off, r_arch_off, sfx, grp in [
                            (r_outer, r_arch_outer, '_o', 'outer_offset'),
                            (r_inner, r_arch_inner, '_i', 'inner_offset')]:
                        for arch_c, side, cc, cn in [
                                (cg.mR, 'L', cg.Cl, 'Cl'),
                                (cg.mL, 'R', cg.Cr, 'Cr')]:
                            ep = _arch_cusp_ep(arch_c, r_arch_off, cc, r_cusp_off)
                            if ep:
                                thick_debug.point(f'{side}arc_{cn}{sfx}', ep, grp)
                    # Central circle × cusp circle intersections at all three levels
                    for cc, cn in zip(cusp_centers, cnames):
                        for r_level, sfx, grp in [
                                (cusp_r, '', 'center_line'),
                                (r_outer, '_o', 'outer_offset'),
                                (r_inner, '_i', 'inner_offset')]:
                            p1, p2 = circle_intersection(centroid, r_level, cc, r_level)
                            if abs(p1.x) > 1e-12 or abs(p1.y) > 1e-12:
                                thick_debug.point(f'C0_{cn}{sfx}_a', p1, grp)
                                thick_debug.point(f'C0_{cn}{sfx}_b', p2, grp)
            else:
                parts = [frame_d]

            if thick_debug and thick_debug.active:
                # Side arch arcs: center lines + inner/outer offset lines
                left_arch = node.arch[0]
                right_arch = node.arch[-1]
                r_arch = left_arch.radius()
                mR = left_arch.center
                mL = right_arch.center
                # Center lines
                thick_debug.arc(left_arch.start, left_arch.end, mR, 'center_line')
                thick_debug.arc(right_arch.start, right_arch.end, mL, 'center_line')
                thick_debug.point('mR', mR, 'center_line')
                thick_debug.point('mL', mL, 'center_line')
                # Inner/outer offset lines
                def _arch_radial(pt, c, r):
                    v = Point(pt.x - c.x, pt.y - c.y)
                    nd = math.hypot(v.x, v.y)
                    if nd < 1e-12:
                        return Point(c.x + r, c.y)
                    return Point(c.x + r * v.x / nd, c.y + r * v.y / nd)
                for arch, center in [(left_arch, mR), (right_arch, mL)]:
                    r_off_outer = r_arch + half
                    r_off_inner = max(0.001, r_arch - half)
                    s_outer = _arch_radial(arch.start, center, r_off_outer)
                    e_outer = _arch_radial(arch.end, center, r_off_outer)
                    s_inner = _arch_radial(arch.start, center, r_off_inner)
                    e_inner = _arch_radial(arch.end, center, r_off_inner)
                    thick_debug.arc(s_outer, e_outer, center, 'outer_offset')
                    thick_debug.arc(s_inner, e_inner, center, 'inner_offset')

            d = " ".join(parts)
            p(root, d, stroke='none', fill='#333', fill_rule='evenodd',
              cls=f'pane-frame-l{level}')

    def _render_thick_rosette_debug(self, root, win):
        hw = win.width / 2
        t = win.thickness
        p = self._path
        l = self._line

        OUTER_COLOR = ROLE_COLORS[DebugRole.OUTER_OFFSET]
        CENTER_COLOR = ROLE_COLORS[DebugRole.CENTER_LINE]
        INNER_COLOR = ROLE_COLORS[DebugRole.INNER_OFFSET]

        outer_mid = None
        center_mid = None
        inner_mid = None

        for composed_win, inst in _walk_rosettes(win.root):
            if inst.radius <= 0.01:
                continue
            if not inst.cutout_path or inst.cutout_radius <= 0:
                continue

            cx, cy = inst.center.x, inst.center.y
            r = inst.cutout_radius if inst.boundary_arcs else inst.radius
            t_ros = t * 0.5
            r_foil = inst.cutout_radius
            n_foils = len(inst.arcs)
            R_inner = r - t_ros
            if R_inner <= 0.001:
                continue

            R_outer = r + t_ros
            ratio_outer = 0.0
            ratio_inner = 0.0
            min_ratio = 0.0

            if n_foils >= 3 and not inst.boundary_arcs:
                ratio_outer = (r_foil + t_ros) / R_outer
                ratio_inner = (r_foil - t_ros) / R_inner
                min_ratio = math.sin(math.pi / n_foils) / (1 + math.sin(math.pi / n_foils)) + 1e-12
                max_ratio = 0.7

            from .geometry import multi_foil_rosette
            if n_foils >= 3 and not inst.boundary_arcs and min_ratio <= ratio_outer <= max_ratio:
                _, _, outer_cp = multi_foil_rosette(inst.center, R_outer, n_foils, ratio_outer, skip_normalize=True)
                if not outer_cp:
                    outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)
            else:
                outer_cp = _offset_cutout_path(inst.cutout_path, t_ros)

            if n_foils >= 3 and not inst.boundary_arcs and min_ratio <= ratio_inner <= max_ratio:
                _, _, inner_cp = multi_foil_rosette(inst.center, R_inner, n_foils, ratio_inner, skip_normalize=True)
                if not inner_cp:
                    inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)
            else:
                inner_cp = _offset_cutout_path(inst.cutout_path, -t_ros)

            # Center cutout (green)
            center_d = path_svg(inst.cutout_path, close=True)
            if center_d:
                p(root, center_d, stroke=CENTER_COLOR, sw=0.012, fill='none',
                  dash='0.06,0.04', cls='debug-cutout-center')
                if center_mid is None and inst.cutout_path:
                    a = inst.cutout_path[0]
                    center_mid = Point((a.start.x + a.end.x) / 2,
                                       (a.start.y + a.end.y) / 2)

            # Outer offset (red)
            outer_d = path_svg(outer_cp, close=True)
            if outer_d:
                p(root, outer_d, stroke=OUTER_COLOR, sw=0.012, fill='none',
                  dash='0.06,0.04', cls='debug-cutout-outer')
                if outer_mid is None and outer_cp:
                    a = outer_cp[0]
                    outer_mid = Point((a.start.x + a.end.x) / 2,
                                      (a.start.y + a.end.y) / 2)

            # Inner offset (blue)
            inner_d = path_svg(inner_cp, close=True)
            if inner_d:
                p(root, inner_d, stroke=INNER_COLOR, sw=0.012, fill='none',
                  dash='0.06,0.04', cls='debug-cutout-inner')
                if inner_mid is None and inner_cp:
                    a = inner_cp[0]
                    inner_mid = Point((a.start.x + a.end.x) / 2,
                                      (a.start.y + a.end.y) / 2)

        # ── Legend ──
        legend_x = hw + 0.3
        legend_y_start = -0.3

        items = [
            ('Outer Offset', outer_mid, OUTER_COLOR),
            ('Center Cutout', center_mid, CENTER_COLOR),
            ('Inner Offset', inner_mid, INNER_COLOR),
        ]

        swatch_w = 0.25
        spacing = 0.22
        font_size = 0.10

        for i, (label, pt, color) in enumerate(items):
            if pt is None:
                continue
            y = legend_y_start + i * spacing

            l(root, legend_x, y, legend_x + swatch_w, y,
              stroke=color, sw=0.018, cls='debug-legend-swatch')

            tx = legend_x + swatch_w + 0.05
            label_w = len(label) * 0.065
            ET.SubElement(root, 'rect', {
                'x': f'{tx:.4f}', 'y': f'{y - 0.05:.4f}',
                'width': f'{label_w + 0.04:.4f}', 'height': '0.10',
                'fill': 'white', 'fill-opacity': '0.90',
                'rx': '0.012', 'ry': '0.012',
            })
            ET.SubElement(root, 'text', {
                'x': f'{tx + 0.02:.4f}', 'y': f'{y + font_size * 0.35:.4f}',
                'fill': color, 'font-size': f'{font_size:.4f}',
                'font-family': 'monospace', 'font-weight': 'bold',
            }).text = label

            l(root, legend_x + swatch_w * 0.3, y,
              pt.x, pt.y, stroke='#999', sw=0.004, dash='0.03,0.05',
              cls='debug-connect-line')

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
                'x': f'{tx:.4f}', 'y': f'{ty-0.025:.4f}',
                'width': f'{len(label)*0.028:.4f}', 'height': '0.035',
                'fill': 'white', 'fill-opacity': '0.85',
                'rx': '0.006', 'ry': '0.006',
            })
            ET.SubElement(root, 'text', {
                'x': f'{tx:.4f}', 'y': f'{ty:.4f}',
                'fill': pt.color, 'font-size': '0.035',
                'font-family': 'monospace', 'font-weight': 'bold',
            }).text = label


# ─── DXFRenderer (stub) ───────────────────────────────────────────────────

class DXFRenderer:
    def render(self, win, output_path):
        raise NotImplementedError("DXFRenderer not yet implemented")


class OpenSCADRenderer:
    def render(self, win, output_path):
        raise NotImplementedError("OpenSCADRenderer not yet implemented")
