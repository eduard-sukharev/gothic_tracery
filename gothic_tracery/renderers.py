"""
Renderers — consume window geometry and produce SVG output files.
"""

import math
import xml.etree.ElementTree as ET
from typing import List

from .geometry import Point, Arc
from .types import WindowGeometry, ComposedWindow, WindowPane


# ─── SVG helpers ──────────────────────────────────────────────────────────

def arc_svg(arc: Arc, long_way: bool = False) -> str:
    r = arc.radius()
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
    """Return the apex point of an arch — the shared endpoint of the
    two innermost arcs."""
    return arcs[len(arcs) // 2].start


# ─── SVGRenderer ──────────────────────────────────────────────────────────

class SVGRenderer:
    """Produces SVG output from window geometry."""

    def render(self, win, output_path):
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

        # Outer walls and sill at root level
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
            # Draw outer arch
            p(root, path_svg(node.outer_arch, close=False), 'black', sw=0.025, cls='outer-arch')

            # Draw rosette enclosing circle BEFORE children (drawn behind)
            for inst in node.rosette_instances:
                if inst.radius > 0.01 and not inst.boundary_arcs:
                    cx, cy, r = inst.center.x, inst.center.y, inst.radius
                    d = (f"M {cx-r:.4f} {cy:.4f} "
                         f"A {r:.4f} {r:.4f} 0 1 0 {cx+r:.4f} {cy:.4f} "
                         f"A {r:.4f} {r:.4f} 0 1 0 {cx-r:.4f} {cy:.4f}")
                    p(root, d, 'black', sw=0.025, cls='rosette-circle')

            # Draw rosette foils from this node's rosette instances
            for inst in node.rosette_instances:
                for arc_data in inst.arcs:
                    p(root, f"M {arc_data.start.x:.4f} {arc_data.start.y:.4f} "
                            f"{arc_svg(arc_data, long_way=True)}",
                      '#666', sw=0.015, cls='foil')

            # Draw convex triangle boundary arcs
            for inst in node.rosette_instances:
                if inst.boundary_arcs:
                    p(root, path_svg(inst.boundary_arcs),
                      '#444', sw=0.02, cls='convex-triangle')

            # Recurse into children
            for child in node.children:
                self._draw_node_thin(root, child, win)

                # Mullions between ANY siblings (base_y = arch start y)
                if child != node.children[-1]:
                    right_x = (child.x_right if isinstance(child, WindowPane)
                               else child.x_right)
                    base_y = node.outer_arch[0].start.y
                    l(root, right_x, base_y,
                      right_x, child.sill_y, stroke='#444', sw=0.02)

        elif isinstance(node, WindowPane):
            # Draw arch
            p(root, path_svg(node.arch, close=False), '#444', sw=0.02, cls='sub-arch')

            # Draw cusps
            for cusp_arcs in node.cutouts:
                for a in cusp_arcs:
                    p(root, f"M {a.start.x:.4f} {a.start.y:.4f} {arc_svg(a, a.long_way)}",
                      '#555', sw=0.015, cls='cusp')

    def _render_debug(self, root, win):
        di = win.debug_info
        if di is None:
            return
        p = self._path
        l = self._line

        # ── Construction circles (dotted) ────────────────────────────────
        for circ in di.circles:
            cx, cy, r = circ.cx, circ.cy, circ.r
            d = (f"M {cx-r:.4f} {cy:.4f} "
                 f"A {r:.4f} {r:.4f} 0 1 0 {cx+r:.4f} {cy:.4f} "
                 f"A {r:.4f} {r:.4f} 0 1 0 {cx-r:.4f} {cy:.4f}")
            p(root, d, stroke=circ.color, sw=0.008, dash='0.06,0.08', cls='debug-circle')

        # ── Construction lines (dotted) ──────────────────────────────────
        for line in di.lines:
            l(root, line.x1, line.y1, line.x2, line.y2,
              stroke=line.color, sw=0.008, dash='0.06,0.08', cls='debug-line')

        # ── Construction arcs (dotted) ───────────────────────────────────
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

        # ── Point labels ─────────────────────────────────────────────────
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
