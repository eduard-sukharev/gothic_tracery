"""
Renderers — consume cycles from PlanarGraph + style metadata, produce output files.

Each renderer is a class with a .render(cycles, metadata, params, output_path) method.
"""

import math
import xml.etree.ElementTree as ET
from typing import List, Union

from .geometry import Point, Arc
from .graph import Cycle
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


def _cycle_to_svg(cycle: Cycle) -> str:
    """Convert a Cycle (list of Curve objects) to an SVG path string."""
    if not cycle.edges:
        return ""
    first = cycle.edges[0]
    parts = [f"M {first.p1.x:.4f} {first.p1.y:.4f}"]
    for c in cycle.edges:
        arc = c.to_arc()
        if arc is None:
            parts.append(f"L {c.p2.x:.4f} {c.p2.y:.4f}")
        else:
            parts.append(arc_svg(arc))
    parts.append("Z")
    return " ".join(parts)


def _arch_tip(arcs):
    """Return the apex point of an arch — the shared endpoint of the
    two innermost arcs."""
    return arcs[len(arcs) // 2].start


# ─── SVGRenderer ──────────────────────────────────────────────────────────

class SVGRenderer:
    """Produces SVG output from PlanarGraph cycles + style metadata."""

    def render(self, cycles: List[Cycle], metadata: dict, params: dict, output_path: str) -> None:
        bw = params.get('border_width', 0)
        win = metadata.get('window')
        if win is None:
            raise ValueError("metadata must contain 'window' key")

        if bw > 0:
            self._render_thick(cycles, win, params, output_path)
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

        # Outer walls and sill at root level
        l(root, -hw, 0, -hw, sill_y, stroke='black', sw=0.025)
        l(root, hw, 0, hw, sill_y, stroke='black', sw=0.025)
        l(root, -hw, sill_y, hw, sill_y, stroke='black', sw=0.025)

        ET.ElementTree(root).write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"  -> {output_path}")

    def _draw_node_thin(self, root, node, win):
        p = self._path
        l = self._line

        if isinstance(node, ComposedWindow):
            # Draw outer arch
            p(root, path_svg(node.outer_arch), 'black', sw=0.025, cls='outer-arch')

            # Draw rosette
            for arc_data in win.rosette:
                p(root, f"M {arc_data.start.x:.4f} {arc_data.start.y:.4f} {arc_svg(arc_data, long_way=True)}",
                  '#666', sw=0.015, cls='foil')

            # Recurse into children
            for child in node.children:
                self._draw_node_thin(root, child, win)

                # Mullions between siblings
                if isinstance(child, WindowPane) and child != node.children[-1]:
                    l(root, child.x_right, child.arch[-1].end.y,
                      child.x_right, child.sill_y, stroke='#444', sw=0.02)

        elif isinstance(node, WindowPane):
            # Draw arch
            p(root, path_svg(node.arch), '#444', sw=0.02, cls='sub-arch')

            # Draw cusps
            for cusp_arcs in node.cutouts:
                for a in cusp_arcs:
                    p(root, f"M {a.start.x:.4f} {a.start.y:.4f} {arc_svg(a, a.long_way)}",
                      '#555', sw=0.015, cls='cusp')

    # ── Thick mode — evenodd path from cycles ────────────────────────────

    def _render_thick(self, cycles, win, params, output_path):
        root, hw, sill_y = self._make_root(win)
        bw = params.get('border_width', 0)
        p = self._path
        l = self._line

        # Outer boundary
        oa = win.outer_arch_outer
        pL = oa[0].start
        pR = oa[-1].end
        outer = [f"M {pL.x:.4f} {pL.y:.4f}"]
        for arc in oa:
            outer.append(arc_svg(arc))
        outer.append(f"L {pR.x:.4f} {sill_y:.4f}")
        outer.append(f"L {pL.x:.4f} {sill_y:.4f}")
        outer.append("Z")

        # Glass holes from PlanarGraph cycles
        holes = []
        if cycles:
            for cycle in cycles:
                if cycle.tag == 'glass_hole':
                    holes.append(_cycle_to_svg(cycle))
        else:
            self._collect_holes_svg(win.root, win, holes)

        border_d = " ".join(outer + holes)
        p(root, border_d, fill='#ddd', stroke='black', sw=0.01,
          cls='border-plane', fill_rule='evenodd')

        # Cusp strokes on top of the border plane
        self._draw_cusp_strokes(root, win, bw)

        # Foil strokes
        for arc_data in win.rosette:
            p(root, f"M {arc_data.start.x:.4f} {arc_data.start.y:.4f} {arc_svg(arc_data, long_way=True)}",
              fill='none', stroke='#666', sw=bw * 0.5, cls='foil')

        # Debug ridge lines
        self._draw_debug_ridges(root, win, bw)

        ET.ElementTree(root).write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"  -> {output_path}")

    def _collect_holes_svg(self, node, win, holes):
        if isinstance(node, ComposedWindow):
            for child in node.children:
                self._collect_holes_svg(child, win, holes)
        elif isinstance(node, WindowPane):
            arcs = node.arch_outer
            pL = arcs[0].start
            pR = arcs[-1].end
            parts = [f"M {pL.x:.4f} {pL.y:.4f}"]
            for arc in arcs:
                parts.append(arc_svg(arc))
            parts.append(f"L {pR.x:.4f} {node.sill_y:.4f}")
            parts.append(f"L {pL.x:.4f} {node.sill_y:.4f}")
            parts.append("Z")
            holes.append(" ".join(parts))

    def _draw_cusp_strokes(self, root, win, bw):
        """Draw cusp foil arcs as strokes over the border plane."""
        p = self._path
        sw = bw * 0.5 if bw > 0 else 0.015

        def draw_node(node):
            if isinstance(node, ComposedWindow):
                for child in node.children:
                    draw_node(child)
            elif isinstance(node, WindowPane):
                for cusp_arcs in node.cutouts:
                    for a in cusp_arcs:
                        p(root, f"M {a.start.x:.4f} {a.start.y:.4f} {arc_svg(a, a.long_way)}",
                          fill='none', stroke='#666', sw=sw, cls='cusp')

        draw_node(win.root)

    def _draw_debug_ridges(self, root, win, bw):
        p = self._path
        l = self._line
        hw = win.width / 2
        sill_y = win.height

        p(root, path_svg(win.outer_arch), '#888', sw=0.008, cls='debug-outer-arch', dash='4,3')

        def debug_node(node):
            if isinstance(node, ComposedWindow):
                for child in node.children:
                    debug_node(child)
            elif isinstance(node, WindowPane):
                p(root, path_svg(node.arch), '#888', sw=0.008, cls='debug-sub-arch', dash='4,3')
                l(root, node.x_left, node.arch[0].start.y,
                  node.x_left, node.sill_y, stroke='#888', sw=0.008, dash='4,3')
                l(root, node.x_right, node.arch[-1].end.y,
                  node.x_right, node.sill_y, stroke='#888', sw=0.008, dash='4,3')
                for cusp_arcs in node.cutouts:
                    for a in cusp_arcs:
                        p(root, f"M {a.start.x:.4f} {a.start.y:.4f} {arc_svg(a, a.long_way)}",
                          '#666', sw=0.008, cls='debug-cusp', dash='2,2')

        debug_node(win.root)
        l(root, -hw, sill_y, hw, sill_y, stroke='#888', sw=0.008, dash='4,3')


# ─── DXFRenderer (stub) ───────────────────────────────────────────────────

class DXFRenderer:
    def render(self, cycles: List[Cycle], metadata: dict, params: dict, output_path: str) -> None:
        raise NotImplementedError("DXFRenderer not yet implemented")


class OpenSCADRenderer:
    def render(self, cycles: List[Cycle], metadata: dict, params: dict, output_path: str) -> None:
        raise NotImplementedError("OpenSCADRenderer not yet implemented")
