"""
Window style generation — builds a recursive WindowSpec tree from
high-level parameters.
"""

from typing import List, Tuple, Optional
from .geometry import Point, Arc, generate_pane_cusps
from .graph import Ridge, Curve
from .types import WindowGeometry, ComposedWindow, WindowPane
from .rosettes import RosetteInstance
from .shapes import ArchShape, PointedArch
from .rosettes import RosetteGenerator, RosetteLayout, MultiFoilRosette, CentralRosetteLayout


def build_window(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
                 n_subwindows=2, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing',
                 border_width=0.0,
                 arch_shape=None, sub_arch_shape=None,
                 rosette_generator=None, rosette_layout=None,
                 n_cusps=3):
    """
    Build a Gothic window as a recursive composition tree.

    Coordinate system: y=0 at arch base (top of vertical segments).
    Arch goes upward (negative y). Vertical segments go downward (positive y).

    n_subwindows: number of sub-windows (lancets). 0 produces a single
        WindowPane with cusps (thesis first subtype).
    n_cusps: number of cusps per WindowPane leaf (0 = none).
    border_width: uniform border width.
    """
    if arch_shape is None:
        arch_shape = PointedArch()
    if sub_arch_shape is None:
        sub_arch_shape = arch_shape

    hw = width / 2
    sub_base = sub_offset

    pL = Point(-hw, 0)
    pR = Point(hw, 0)
    outer_arch = arch_shape.compute(pL, pR, excess)

    if border_width > 0:
        outer_arch_outer = arch_shape.compute_offset(pL, pR, excess, -border_width)
    else:
        outer_arch_outer = outer_arch

    # ── Build child panes or windows ──────────────────────────────────────
    if n_subwindows == 0:
        # Single leaf pane with cusps
        if border_width > 0:
            pane_arch_outer = arch_shape.compute_offset(pL, pR, excess, border_width)
        else:
            pane_arch_outer = outer_arch
        pane = WindowPane(
            x_left=-hw, x_right=hw,
            arch=outer_arch,
            arch_outer=pane_arch_outer,
            cutouts=generate_pane_cusps(outer_arch, -hw, hw, n_cusps),
            sill_y=height,
        )
        children = [pane]
    else:
        # Multiple sub-windows, each a leaf pane
        sw_width = width / n_subwindows
        children = []
        for i in range(n_subwindows):
            x_left = -hw + i * sw_width
            x_right = x_left + sw_width
            sw_arch = sub_arch_shape.compute(
                Point(x_left, sub_base), Point(x_right, sub_base), excess)
            if border_width > 0:
                sw_arch_outer = sub_arch_shape.compute_offset(
                    Point(x_left, sub_base), Point(x_right, sub_base),
                    excess, border_width)
            else:
                sw_arch_outer = sw_arch
            children.append(WindowPane(
                x_left=x_left, x_right=x_right,
                arch=sw_arch,
                arch_outer=sw_arch_outer,
                cutouts=generate_pane_cusps(sw_arch, x_left, x_right, n_cusps),
                sill_y=height,
            ))

    # ── Rosette generation ──────────────────────────────────────────────────
    rosette_instances: List[RosetteInstance] = []
    rosette_arcs: List[Arc] = []
    center = Point(0, -width * 0.3)
    r_circle = 0.01

    _rg = rosette_generator
    _rl = rosette_layout
    if _rg is None and _rl is None:
        if n_foils > 0 and n_subwindows > 0:
            _rg = MultiFoilRosette(n_foils, foil_type, pointedness, orientation)
            _rl = CentralRosetteLayout()

    if _rg is not None and _rl is not None:
        rosette_instances = _rl.place(outer_arch, children, _rg, {})
        rosette_arcs = [arc for inst in rosette_instances for arc in inst.arcs]
        if rosette_instances:
            center = rosette_instances[0].center
            r_circle = rosette_instances[0].radius

    root = ComposedWindow(
        x_left=-hw, x_right=hw,
        outer_arch=outer_arch,
        outer_arch_outer=outer_arch_outer,
        children=children,
        rosette_instances=rosette_instances,
        sub_base=sub_base,
    )

    return WindowGeometry(
        width=width,
        height=height,
        border_width=border_width,
        root=root,
        sub_base=sub_base,
        outer_arch=outer_arch,
        outer_arch_outer=outer_arch_outer,
        circle_center=center,
        circle_radius=r_circle,
        rosette=rosette_arcs,
        rosette_instances=rosette_instances,
    )


def _arc_to_curve(arc) -> Curve:
    return Curve(arc.start, arc.end, arc.center)


class GothicStyle:
    """Gothic window style — generates ridge curves for the planar graph."""

    @staticmethod
    def generate_ridges(params: dict) -> Tuple[List[Ridge], dict]:
        win = build_window(**params)
        bw = params.get('border_width', 0)
        ridges: List[Ridge] = []

        def walk_composed(cw: ComposedWindow):
            hw = cw.x_right
            sill_y = win.height
            sub_base = cw.sub_base

            if bw > 0:
                # Outer arch ridges
                arcs = cw.outer_arch
                for idx, arc in enumerate(arcs):
                    lo = bw if idx == 0 else (bw / 2 if 0 < idx < len(arcs) - 1 else 0)
                    ro = bw if idx == len(arcs) - 1 else (bw / 2 if 0 < idx < len(arcs) - 1 else 0)
                    ridges.append(Ridge(_arc_to_curve(arc), lo, ro, 'outer_arch'))

                # Rosette circles
                for inst in cw.rosette_instances:
                    c = inst.center
                    r = inst.radius
                    top = Arc(Point(c.x, c.y - r), c, Point(c.x, c.y + r))
                    ridges.append(Ridge(_arc_to_curve(top), 0, bw, 'rosette'))
                    bot = Arc(Point(c.x, c.y + r), c, Point(c.x, c.y - r))
                    ridges.append(Ridge(_arc_to_curve(bot), bw, 0, 'rosette'))

            # Recurse into children
            for idx, child in enumerate(cw.children):
                if isinstance(child, ComposedWindow):
                    walk_composed(child)
                elif isinstance(child, WindowPane):
                    walk_pane(child, idx, cw)

        def walk_pane(pane: WindowPane, idx: int, parent: ComposedWindow):
            if bw <= 0:
                return

            # Arch ridges
            arcs = pane.arch
            for aidx, arc in enumerate(arcs):
                lo = bw if aidx == 0 else 0
                ro = bw if aidx == len(arcs) - 1 else 0
                ridges.append(Ridge(_arc_to_curve(arc), lo, ro, 'sub_arch'))

            # Side walls — only at extreme edges of the parent
            if pane.x_left == parent.x_left:
                ridges.append(Ridge(
                    Curve.from_line(Point(pane.x_left, pane.arch[0].start.y),
                                    Point(pane.x_left, pane.sill_y)),
                    bw, bw, 'mullion'
                ))
            if pane.x_right == parent.x_right:
                ridges.append(Ridge(
                    Curve.from_line(Point(pane.x_right, pane.arch[-1].end.y),
                                    Point(pane.x_right, pane.sill_y)),
                    bw, bw, 'mullion'
                ))
            # Internal mullions (between sibling panes)
            if idx < len(parent.children) - 1 and pane.x_right != parent.x_right:
                ridges.append(Ridge(
                    Curve.from_line(Point(pane.x_right, pane.arch[-1].end.y),
                                    Point(pane.x_right, pane.sill_y)),
                    bw, bw, 'mullion'
                ))

        # Process the root
        root = win.root
        hw = root.x_right
        sill_y = win.height

        if bw > 0:
            # Left and right outer walls
            ridges.append(Ridge(
                Curve.from_line(Point(-hw, 0), Point(-hw, sill_y)),
                bw, bw, 'mullion'
            ))
            ridges.append(Ridge(
                Curve.from_line(Point(hw, 0), Point(hw, sill_y)),
                bw, bw, 'mullion'
            ))
            # Sill
            ridges.append(Ridge(
                Curve.from_line(Point(-hw - bw, sill_y), Point(hw + bw, sill_y)),
                0, 0, 'sill'
            ))

        walk_composed(root)

        return ridges, {'window': win}
