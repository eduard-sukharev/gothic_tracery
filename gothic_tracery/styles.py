"""
Window styles — each produces a set of ridge curves for the planar graph engine.
"""

from typing import List, Tuple, Optional
from .geometry import Point, Arc
from .graph import Ridge, Curve
from .types import WindowGeometry, SubWindowSpec
from .rosettes import RosetteInstance
from .shapes import ArchShape, PointedArch
from .rosettes import RosetteGenerator, RosetteLayout, MultiFoilRosette, CentralRosetteLayout


def build_window(width=4.0, height=6.0, excess=1.0, sub_offset=0.5,
                 n_subwindows=2, n_foils=3, foil_type='round',
                 pointedness=1.15, orientation='standing',
                 border_width=0.0,
                 arch_shape=None, sub_arch_shape=None,
                 rosette_generator=None, rosette_layout=None):
    """
    Build a Gothic window.

    Coordinate system: y=0 at arch base (top of vertical segments).
    Arch goes upward (negative y). Vertical segments go downward (positive y).

    n_subwindows: number of sub-windows (lancets). Default 2.
    border_width: uniform border width.
    arch_shape: ArchShape strategy for the outer arch (default PointedArch).
    sub_arch_shape: ArchShape strategy for sub-arches (default arch_shape).
    rosette_generator: RosetteGenerator instance (default MultiFoilRosette from n_foils params).
    rosette_layout: RosetteLayout instance (default CentralRosetteLayout).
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

    # Build sub-windows — edge-to-edge, symmetric, walls at edges
    sub_windows: List[SubWindowSpec] = []
    sw_width = width / n_subwindows
    for i in range(n_subwindows):
        x_left = -hw + i * sw_width
        x_right = x_left + sw_width
        outer = sub_arch_shape.compute(
            Point(x_left, sub_base), Point(x_right, sub_base), excess)
        if border_width > 0:
            inner = sub_arch_shape.compute_offset(
                Point(x_left, sub_base), Point(x_right, sub_base), excess, border_width)
        else:
            inner = outer
        sub_windows.append(SubWindowSpec(x_left, x_right, outer, inner))

    # ── Rosette generation ──────────────────────────────────────────────────
    rosette_instances: List[RosetteInstance] = []
    rosette_arcs: List[Arc] = []
    center = Point(0, -width * 0.3)
    r_circle = 0.01

    _rg = rosette_generator
    _rl = rosette_layout
    if _rg is None and _rl is None:
        if n_foils > 0:
            _rg = MultiFoilRosette(n_foils, foil_type, pointedness, orientation)
            _rl = CentralRosetteLayout()

    if _rg is not None and _rl is not None:
        rosette_instances = _rl.place(outer_arch, sub_windows, _rg, {})
        rosette_arcs = [arc for inst in rosette_instances for arc in inst.arcs]
        if rosette_instances:
            center = rosette_instances[0].center
            r_circle = rosette_instances[0].radius

    return WindowGeometry(
        width=width,
        height=height,
        sub_base=sub_base,
        sub_windows=sub_windows,
        outer_arch=outer_arch,
        outer_arch_outer=outer_arch_outer,
        circle_center=center,
        circle_radius=r_circle,
        rosette=rosette_arcs,
        rosette_instances=rosette_instances,
        border_width=border_width,
    )


def _arc_to_curve(arc) -> Curve:
    return Curve(arc.start, arc.end, arc.center)


class GothicStyle:
    """Gothic window style — generates ridge curves for the planar graph."""

    @staticmethod
    def generate_ridges(params: dict) -> Tuple[List[Ridge], dict]:
        """
        Generate ridge curves for a Gothic window.

        Returns:
            ridges: list of Ridge objects for the planar graph engine
            metadata: dict with window geometry for backward-compatible rendering
        """
        win = build_window(**params)
        bw = params.get('border_width', 0)

        ridges: List[Ridge] = []

        if bw > 0:
            hw = params.get('width', 4.0) / 2
            sub_base = win.sub_base
            sill_y = params.get('height', 6.0)

            # Outer arch ridges: first arc offsets left, last offsets right,
            # middle arcs split the difference
            outer_arcs = win.outer_arch
            for idx, arc in enumerate(outer_arcs):
                lo = bw if idx == 0 else (bw / 2 if 0 < idx < len(outer_arcs) - 1 else 0)
                ro = bw if idx == len(outer_arcs) - 1 else (bw / 2 if 0 < idx < len(outer_arcs) - 1 else 0)
                ridges.append(Ridge(_arc_to_curve(arc), lo, ro, 'outer_arch'))

            # Left wall mullion
            ridges.append(Ridge(
                Curve.from_line(Point(-hw, 0), Point(-hw, sill_y)),
                bw, bw, 'mullion'
            ))
            # Right wall mullion
            ridges.append(Ridge(
                Curve.from_line(Point(hw, 0), Point(hw, sill_y)),
                bw, bw, 'mullion'
            ))
            # Internal mullions between sub-windows
            for sw in win.sub_windows[:-1]:
                mx = sw.x_right
                ridges.append(Ridge(
                    Curve.from_line(Point(mx, sub_base), Point(mx, sill_y)),
                    bw, bw, 'mullion'
                ))
            # Sill
            ridges.append(Ridge(
                Curve.from_line(Point(-hw - bw, sill_y), Point(hw + bw, sill_y)),
                0, 0, 'sill'
            ))

            # Sub-arch ridges: first arc offsets left, last arc offsets right
            for sw in win.sub_windows:
                arcs = sw.outer
                for idx, arc in enumerate(arcs):
                    lo = bw if idx == 0 else 0
                    ro = bw if idx == len(arcs) - 1 else 0
                    ridges.append(Ridge(_arc_to_curve(arc), lo, ro, 'sub_arch'))

            # Rosette circles (one per instance)
            for inst in win.rosette_instances:
                c = inst.center
                r = inst.radius
                # Top half
                top = Arc(
                    Point(c.x, c.y - r),
                    c,
                    Point(c.x, c.y + r)
                )
                ridges.append(Ridge(_arc_to_curve(top), 0, bw, 'rosette'))
                # Bottom half
                bot = Arc(
                    Point(c.x, c.y + r),
                    c,
                    Point(c.x, c.y - r)
                )
                ridges.append(Ridge(_arc_to_curve(bot), bw, 0, 'rosette'))

        return ridges, {'window': win}
